# M10 Network

Exit test: `sh -c 'ctest --test-dir build -L "netsync|net|master" --output-on-failure && sh tools/check/ci_green.sh shareware.yml'`

Up to 8 players over LAN or internet through a relay server that never simulates, found through a
master server. A game of four clients stays in step while a seeded proxy drops, delays, reorders
and duplicates packets: all four traces are equal, and equal to the DOS EXE playing a `.DMO` of the
same inputs.

The simulation, the input record and ring, prediction, the sync byte and its message are untouched
(`docs/DIRECTION.md`, Networking). Everything that moves bytes is new code under `Net/`, written to
the design in `docs/evidence/chocdoom-net.md`. Chocolate Doom's code is not copied.

Every packet comes from the internet: each field is checked before use, every table has a fixed
size, and the tests feed garbage.

## M10-01 The DOS EXE plays a multiplayer demo we make

- Kind: non-simulation
- Depends: M3-02
- Traces: unchanged
- Acceptance: `sh tools/oracle/regen.sh --check --only own/dm`
- Runs on: data

`mkdemo.py` writes demos of 2 to 8 players (2003: `GAME.C`, `opendemowrite`: `ud.multimode`, one
input record per player per tic). Scripts `tests/demos/dm2.txt`, `dm4.txt`, `dm8.txt`, `coop2.txt`,
E1L1, 2000 tics each, every player moving and firing. Corpus lines `own/dm2` and so on; the trace
already hashes every player in order. Two DOS runs identical. If the EXE refuses such a demo,
report what it does and stop: the exit test of this milestone then needs another reference.

## M10-02 The port plays multiplayer demos

- Kind: fix
- Depends: M10-01, M3-19
- Traces: may change: code for more than one player ran in no corpus line before
- Acceptance: `sh -c 'python3 tools/trace/status.py --improved origin/master && ctest --test-dir build -L "retail|own" --output-on-failure'`
- Runs on: data

Record the status of the four lines, then fix one divergence per pull request until they are equal
(file again as needed). Expected sources: xDuke changes on multiplayer paths that convergence left
on the allowlist by mistake, and compiler-dependent order.

## M10-03 Packet format and codec

- Kind: non-simulation
- Depends: M2-01, M6-11
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build-san -S . -DDN3D_SANITIZE=ON && cmake --build build-san -j && ctest --test-dir build-san -L net --output-on-failure'`
- Runs on: any

`docs/net-protocol.md` and `Net/src/net_packet.c`: every packet type with a fixed maximum size;
one encoder and one decoder per type; a decoder takes a buffer and a length, never reads past it,
and returns a result with an `ok` field. The tic packet carries the game's input record unchanged.
Unit tests, CTest label `net`, built with the address and undefined-behaviour sanitizers
(`DN3D_SANITIZE`, the CMake option of M6-11): round trip of every type; every truncation of every valid
packet is refused; one million seeded random buffers are refused or decoded without a fault.

## M10-04 Loopback and UDP links

- Kind: non-simulation
- Depends: M10-03
- Traces: unchanged
- Acceptance: `ctest --test-dir build-san -L net --output-on-failure`
- Runs on: any

`Net/src/net_link.h`: send a packet to an address, receive one or nothing. Two implementations:
loopback (two fixed rings in memory) and UDP (`Platform/src/plat_udp.c`, the only file with
sockets; IPv4; non-blocking). Tests: a loopback pair, a UDP pair on 127.0.0.1, a full ring drops
the newest packet and reports it.

## M10-05 Relay server core

- Kind: non-simulation
- Depends: M10-04
- Traces: unchanged
- Acceptance: `ctest --test-dir build-san -L net --output-on-failure`
- Runs on: any

`Net/src/net_server.c`: connection states, a handshake that carries the protocol version, the game
version and the sha1 of the GRP and of the compiled CON, and refuses a mismatch; a receive window
per player; for each tic, when every player's input is in, one packet to all. It holds no game
state and calls no game code. Fixed tables: 8 players. Tests drive it with scripted clients over
loopback and a fake clock: join, refuse, full, a late client stalls the tic, a silent client is
dropped after the timeout, a duplicate or old input is ignored.

## M10-06 Client in the game loop

- Kind: non-simulation
- Depends: M10-02, M10-05
- Traces: unchanged
- Acceptance: `ctest --test-dir build -L "netloop|retail|own" --output-on-failure`
- Runs on: data

`Net/src/net_client.c` feeds the vanilla input ring from the server's tic packets and sends the
local input; the vanilla `getpackets()` and what only it used go. New switches, since vanilla
started network games from `SETUP.EXE`: `-server`, `-connect HOST[:PORT]`, `-port N`. The host runs
the server in its own process loop over loopback. Test `netloop`: four headless clients and an
in-process server on loopback, inputs from `tests/demos/dm4.txt` (`DN3D_INPUT`); all four traces
equal `tests/traces/own/dm4.trace`. The sync byte still travels and its message still shows: a test
that corrupts one client's state on purpose sees the message. A scripted hostile server (tic
numbers outside the window, wrong player counts, replayed packets) makes a client leave with a
message; it never faults and never waits for ever.

Known since M3-19 was brought to standard (2026-12-27): against `RECON: GAME.C`, `getpackets` has 12
hunks and `faketimerhandler` 6 on `3ce7cdc`, and both are off the list of
`tools/check/game-sim.txt`. This issue replaces the first and says what becomes of the second, which
builds the local input.

## M10-07 Loss, resend and clock sync

- Kind: non-simulation
- Depends: M10-06
- Traces: unchanged
- Acceptance: `ctest --test-dir build -L netsync --output-on-failure`
- Runs on: data

Resend windows on both sides and the client clock following the server's
(`docs/evidence/chocdoom-net.md`, sections 5 and 6). `tools/net/lossproxy.py`: a UDP proxy with a
seed that drops, delays, reorders and duplicates. Test `netsync`: four clients and a server on
127.0.0.1 through the proxy, three seeds, 10 % loss, up to 200 ms delay, 5 % duplicates, 2000
tics, untimed. All four traces equal `tests/traces/own/dm4.trace`. With the shareware data the same
test runs in `shareware.yml` against the shareware reference of the same script.

## M10-08 Reliable channel

- Kind: non-simulation
- Depends: M10-07
- Traces: unchanged
- Acceptance: `ctest --test-dir build -L "net|netsync" --output-on-failure`
- Runs on: data

Chat, RTS sounds, new game, level change and quit travel on an ordered, acknowledged channel. Test
under the loss proxy: each message arrives once and in order; a level change in the middle of
`netsync` keeps the traces equal.

## M10-09 Netgames record demos the EXE plays

- Kind: fix
- Depends: M10-07
- Traces: unchanged: file format only
- Acceptance: `sh tools/oracle/roundtrip.sh 1.5 own/dm4 --net`
- Runs on: data

Vanilla records network games. A client of the `netloop` test records; the DOS EXE plays that file;
its trace equals the clients'.

## M10-10 Standalone server

- Kind: non-simulation
- Depends: M10-07
- Traces: unchanged
- Acceptance: `ctest --test-dir build -L netsync --output-on-failure`
- Runs on: data

`duke3d-server`: the core of M10-05 with the UDP link and no video, sound or game code. `netsync`
gains a variant that uses it.

## M10-11 LAN discovery

- Kind: non-simulation
- Depends: M10-05
- Traces: unchanged
- Acceptance: `ctest --test-dir build-san -L net --output-on-failure`
- Runs on: any

A broadcast query and a server's answer (name, players, version, data checksums). A server answers
only with a packet no larger than the query. `-search` lists what answered within one second.
Tests on the codec and the handlers over loopback.

## M10-12 Master server

- Kind: non-simulation
- Depends: M10-04
- Traces: unchanged
- Acceptance: `ctest --test-dir build-san -L master --output-on-failure`
- Runs on: any

`Master/src`, C, one process, sharing `Net/src/net_packet.c` and the UDP link: a server registers
every 30 seconds; the master queries it back before listing it; a client asks for the list. Facing
the internet: a fixed table of servers, a per-address rate limit, and no reply larger than the
request until the asker has echoed a token. Tests with a fake clock, label `master`, under the
sanitizers: registration, expiry, a full table, the rate limit, a forged source address gets no
reply larger than its request, one million random packets.

## M10-13 Hole punching

- Kind: non-simulation
- Depends: M10-12, M10-07
- Traces: unchanged
- Acceptance: `ctest --test-dir build -L "netsync|master" --output-on-failure`
- Runs on: data

A client that cannot reach a listed server asks the master, which tells the server to send to the
client's address. `lossproxy.py` gains a NAT mode: packets from outside are dropped until the inside
has sent to that address. `netsync` passes through it.

## M10-14 Master address, packages

- Kind: non-simulation
- Depends: M10-10, M10-12, M7-04
- Traces: unchanged
- Acceptance: `sh -c 'sh tools/check/ci_green.sh package.yml && ctest --test-dir build -L "unit|master" --output-on-failure'`
- Runs on: any

The default master is `master.vibe-nukem-3d.org`; `-master HOST[:PORT]` names another; `-nomaster`
registers nowhere. Packages gain `duke3d-server` and `duke3d-master`, and `README.txt` says how to
run each. `check_package.py` expects them.
