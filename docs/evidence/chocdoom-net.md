# Chocolate Doom networking: design digest (commit a2dfd51)

Source root: `refs/chocolate-doom/src/`. File names below are relative to it.
Read in full: net_*.c, net_*.h, d_loop.c, d_loop.h (9,099 lines). Three small files outside that set were read only to resolve the seam (items 8 and 10): `d_ticcmd.h`, `doom/d_net.c`, and `doom/g_game.c` lines 330-350 and 955-1060. Citations to them are marked "(outside set)".
Citation form: `file:line`. "Not found" means the code has no answer.

---

## 1. Module map and layering

Layers, bottom to top:

| Layer | File | Role |
|---|---|---|
| Transport module | `net_sdl.c` (UDP via SDL_net), `net_loop.c` (in-process queues) | Implement `net_module_t` |
| I/O multiplexer | `net_io.c` | `net_context_t` holds up to 16 modules; address refcounting |
| Packets | `net_packet.c` | Growable byte buffer; big-endian read/write with bounds checks |
| Struct serialisation | `net_structrw.c` | Connect data, settings, ticcmd diffs, full ticcmds, wait data, query data, protocol list |
| Connection layer | `net_common.c` | `net_connection_t`: state machine, keepalive, reliable stop-and-wait, disconnect handshake; `NET_ExpandTicNum`; `NET_ValidGameSettings`; log |
| Client | `net_client.c` | Handshake, send queue, receive window, resend, clock sync, feeds `D_ReceiveTic` |
| Server | `net_server.c` | Client slots, controller, game start, receive window, per-client send queue, resend, master registration |
| Query | `net_query.c` | LAN broadcast and master-server queries; NAT hole-punch requests; (dead) secure-demo signing |
| Wait screen | `net_gui.c` | Textscreen waiting room; WAD/DEH checksum warning |
| Dedicated | `net_dedicated.c` | Standalone server loop |
| Names | `net_petname.c` | Random default player name |
| Game seam | `d_loop.c/.h` | Tic pipeline; `loop_interface_t` callbacks to the game |

`net_module_t` (`net_defs.h:60-91`) has 7 function pointers: `InitClient`, `InitServer`, `SendPacket(addr, packet)`, `RecvPacket(&addr, &packet)`, `AddrToString`, `FreeAddress`, `ResolveAddress`.
`net_addr_t` is `{module, refcount, handle}` (`net_defs.h:95-100`).

net_io details:
- `MAX_MODULES 16` (`net_io.c:26`).
- `NET_SendPacket` dispatches on `addr->module` (`net_io.c:76-79`).
- `NET_SendBroadcast` sends on every module with the global `net_broadcast_addr` (`net_io.c:81-89`).
- `NET_RecvPacket` polls modules in order and returns the first packet, adding a reference to the address (`net_io.c:91-109`).
- Address lifetime is refcounted: `NET_ReferenceAddress` / `NET_ReleaseAddress` (`net_io.c:123-146`).

**Who calls whom** (all single-threaded, polling):
- `d_loop.c` calls `NET_CL_Run()` then `NET_SV_Run()` from `NetUpdate` (`d_loop.c:218-219`). The same pair is called from every blocking wait loop: `NET_CL_Connect` (`net_client.c:1124-1127`), `NET_CL_Disconnect` (`1198-1199`), `NET_SV_Shutdown` (`net_server.c:2090-2091`), `NET_WaitForLaunch` (`net_gui.c:422-423`), `BlockUntilStart` (`d_loop.c:316-317`).
- `net_client.c` and `net_server.c` each own a private `net_context_t` (`net_client.c:106`, `net_server.c:150`). The query code owns another (`net_query.c:81`).
- The client calls `NET_Conn_*` (`net_common.c`), `NET_Write*/Read*` (`net_structrw.c`), and `D_ReceiveTic` (`d_loop.c`).
- The server calls `NET_Conn_*` and `net_structrw` only. It does not call `d_loop` and has no game-rule knowledge beyond `D_ValidGameMode`, `D_ValidGameVersion`, `D_ValidEpisodeMap`, `D_GameMissionString` (`net_server.c:706,770`; `net_common.c:448-451`).
- `net_server.c` calls `net_query.c` for master registration (`net_server.c:1519,1934,1945,1961`). `net_client.c` calls `NET_RequestHolePunch` (`net_client.c:1119`).
- `net_query.c` reuses `net_sdl_module` through its own context (`net_query.c:586-589`).
- Game code reaches the net code only through `d_loop.h` (`D_InitNetGame`, `D_StartNetGame`, `NetUpdate`, `TryRunTics`, `D_QuitNetGame`) plus `NET_Init` / `NET_BindVariables` (`net_client.c:1220-1229`).
- `NET_Init` calls `NET_OpenLog()` and `NET_CL_Init()`. `NET_CL_Init` only sets `net_player_name` to a random petname if unset (`net_client.c:1209-1224`).

net_petname.c: `NET_GetRandomPetName()` returns "<Adjective> <Noun>" from fixed lists (`net_petname.c:41-136`). It reseeds libc `srand(time)` on every call (`net_petname.c:122-125`).

---

## 2. Client/server model

**A server exists only if asked for.** Single player does not create one.
- `D_InitNetGame` creates the in-process server only when `-server` or `-privateserver` is given (`d_loop.c:446-457`). Otherwise `addr` stays NULL unless `-autojoin` (`d_loop.c:467-477`) or `-connect <addr>` (`d_loop.c:487-499`) resolves one.
- With no address, `NET_CL_Connect` is never called. `net_client_connected` stays false (`net_client.c:117`). `D_StartNetGame` skips the network branch (`d_loop.c:384-395`) and keeps the defaults `consoleplayer=0`, `num_players=1` (`d_loop.c:342-344`).
- Single-player behaviour in the loop:
  - `GetLowTic` returns `maketic` (`d_loop.c:540-555`).
  - `BuildNewTic` refuses to buffer more than 2 tics ahead (`d_loop.c:166-167`).
  - `SinglePlayerClear` clears `ingame[]` for every player but the local one (`d_loop.c:656-670,772-775`).
- `-solo-net` makes the game layer set `netgame=true` without connecting (`doom/d_net.c:236-239`, outside set).

**In-process server + loopback** (`-server`):
- `NET_SV_Init()`, then `NET_SV_AddModule(&net_loop_server_module)` and `NET_SV_AddModule(&net_sdl_module)`, then `NET_SV_RegisterWithMaster()`. The client then uses `net_loop_client_module` and the address from `ResolveAddress(NULL)` (`d_loop.c:449-456`).
- `NET_SV_AddModule` calls `module->InitServer()` and adds it to the server context (`net_server.c:1891-1895`). The SDL module therefore binds UDP port 2342 (or `-port`) (`net_sdl.c:199-227`).
- The loopback module is two static queues of `net_packet_t*`:
  - `MAX_QUEUE_SIZE 16`, ring buffer, so capacity is 15 (`net_loop.c:28,46-61`).
  - A full queue silently drops the packet (`net_loop.c:52-57`).
  - `SendPacket` duplicates the packet (`NET_PacketDup`) into the peer's queue (`net_loop.c:99-102,175-178`).
  - `ResolveAddress(NULL)` returns the static address; any non-NULL string returns NULL (`net_loop.c:131-143,207-218`).
  - Address strings are "local server" and "local client" (`net_loop.c:124,200`).
- The loopback client runs the full protocol (SYN, reliable layer, keepalives, ticcmd round-trip) like a remote client. `NET_CL_Connect` explicitly calls `NET_SV_Run()` "just in case we are doing a loopback connect" (`net_client.c:1126-1127`).

**Dedicated server**:
- `-dedicated` calls `D_DedicatedServer` (`doom/d_main.c:1344-1348`, outside set; `d_dedicated.c:36-45`: "we don't have a client").
- `NET_DedicatedServer` (`net_dedicated.c:64-79`) does: `CheckForClientOptions`, `NET_OpenLog`, `NET_SV_Init`, `NET_SV_AddModule(&net_sdl_module)`, `NET_SV_RegisterWithMaster`, then `while(true){NET_SV_Run(); I_Sleep(1);}`.
- It errors out if game options (`-deh -iwad -warp -skill -dup -extratics ...`) are given: "Game parameters should be specified to the first player to join a server" (`net_dedicated.c:39-62`).
- The server never simulates the game. It only relays ticcmds and holds settings. Game options come from the controller (item 3).

**Controller** (`net_server.c:357-384`): the connected, non-drone client with the lowest `connect_time` (ms timestamp set at `NET_SV_InitNewClient`, `net_server.c:611`); on ties, the lowest slot index. The controller:
- is told `is_controller` in WAITING_DATA (`net_server.c:425`);
- is the only client allowed to send LAUNCH (`net_server.c:849-854`);
- is the only client whose GAMESTART settings are read and adopted (`net_server.c:1018-1036`);
- supplies the WAD/DEH SHA1 and freedoom flag that the server broadcasts to all clients in wait data (`net_server.c:428-441`).

Note: the controller is recomputed on every call, so it changes if the controller disconnects before launch.

---

## 3. Connection life cycle

### 3.1 States and timers

`net_connstate_t` (`net_common.h:24-45`): `CONNECTING`, `CONNECTED`, `DISCONNECTING`, `DISCONNECTED`, `DISCONNECTED_SLEEP`.
Disconnect reasons: `LOCAL`, `REMOTE`, `TIMEOUT` (`net_common.h:49-63`).

Client game states (`net_client.c:47-61`): `CLIENT_STATE_WAITING_LAUNCH`, `WAITING_START`, `IN_GAME`.
Server states (`net_server.c:48-63`): `SERVER_WAITING_LAUNCH`, `SERVER_WAITING_START`, `SERVER_IN_GAME`.

| Timer | Value | Where |
|---|---|---|
| Connection timeout (no packet received) | 30 s, `CONNECTION_TIMEOUT_LEN 30` | `net_common.c:36,289-296` |
| Keepalive: send if nothing sent for | 1 s, `KEEPALIVE_PERIOD 1` | `net_common.c:40,298-307` |
| Reliable resend | fixed 1000 ms, head of list only | `net_common.c:314-322` |
| Disconnect retry | 1000 ms, up to `MAX_RETRIES 5` | `net_common.h:65`, `net_common.c:328-354` |
| `DISCONNECTED_SLEEP` linger | 5000 ms | `net_common.c:361` |
| Client connect: SYN resend | every 1 s | `net_client.c:1103` |
| Client connect: overall timeout | 5 s | `net_client.c:1110` |
| Client connect: hole-punch request | at 2 s | `net_client.c:1116` |
| Client disconnect wait | 5 s | `net_client.c:1186` |
| Server shutdown wait | 5 s | `net_server.c:2082` |
| Server WAITING_DATA send | 1 s per client | `net_server.c:1874-1879` |

Notes on the state machine:
- `NET_Conn_Run` only does keepalive, timeout and reliable resend while `CONNECTED` (`net_common.c:285`). During `CONNECTING` nothing is sent by it; the SYN loop in `NET_CL_Connect` does that.
- A server-side connection starts in `CONNECTED` (`net_common.c:78-83`). A client-side one starts in `CONNECTING` (`net_common.c:69-74`).
- Any packet received refreshes `keepalive_recv_time` (`net_common.c:222`). Any packet sent through `NET_Conn_SendPacket` refreshes `keepalive_send_time` (`net_common.c:89-93`). Hence "all packets should be sent through this interface".
- Timeout sets `DISCONNECTED` with reason `TIMEOUT` (`net_common.c:289-296`).

### 3.2 Handshake packets

Packet header: 16-bit type, big-endian (`net_packet.c:97`). The top bit `NET_RELIABLE_PACKET (1<<15)` marks a reliable packet (`net_defs.h:110`). Reliable packets carry an 8-bit sequence number right after the type (`net_common.c:381-385`).

Packet types (`net_defs.h:135-154`), in order:
`SYN, ACK(deprecated), REJECTED, KEEPALIVE, WAITING_DATA, GAMESTART, GAMEDATA, GAMEDATA_ACK, DISCONNECT, DISCONNECT_ACK, RELIABLE_ACK, GAMEDATA_RESEND, CONSOLE_MESSAGE, QUERY, QUERY_RESPONSE, LAUNCH, NAT_HOLE_PUNCH`.

Sequence:
1. **C→S SYN** (unreliable, resent every 1 s) (`net_client.c:1044-1059`): `int16 SYN`, `int32 NET_MAGIC_NUMBER`, `string PACKAGE_STRING`, protocol list, connect data (3.4), `string net_player_name`.
2. Server validation, in order (`net_server.c:633-834`):
   - Magic must equal `NET_MAGIC_NUMBER = 1454104972U` (`net_defs.h:103`).
   - `NET_OLD_MAGIC_NUMBER = 3436803284U` (`net_defs.h:106`) gets a REJECTED "old client version" (`net_server.c:659-664`).
   - Any other magic is silently ignored (`net_server.c:666-668`).
   - The version string is read; it is used only for the reject message (`net_server.c:671-679`).
   - The protocol list is parsed; no common protocol gets REJECTED "Version mismatch ..." (`net_server.c:684-696`).
   - Connect data is parsed (3.4).
   - `D_ValidGameMode(mission, mode)` must hold and `max_players <= NET_MAXPLAYERS`; otherwise silent drop (`net_server.c:706-713`).
   - The player name string is read (`net_server.c:716-721`).
   - If `server_state != SERVER_WAITING_LAUNCH`, REJECTED "Server is not currently accepting connections" (`net_server.c:726-733`).
   - Slot check: `(!drone && num_players >= NET_SV_MaxPlayers()) || NET_SV_NumClients() >= MAXNETNODES` gets REJECTED "Server is full!" (`net_server.c:735-746`). Drones are limited only by `MAXNETNODES`.
   - If this is the first non-drone player (`num_players == 0 && !drone`), the server adopts that client's `gamemode` and `gamemission` (`net_server.c:753-759`). Later clients must match, else REJECTED "Game mismatch: server is X (Y), client is ..." (`net_server.c:763-777`).
   - A slot is found, or an existing `DISCONNECTED` client is re-activated for immediate reconnect (`net_server.c:779-807`). A duplicate SYN from an already-active client is ignored (`net_server.c:810-814`).
3. **S→C SYN reply** is a reliable packet (`net_server.c:831-833`): `string PACKAGE_STRING`, `string protocol name`.
4. Client `NET_CL_ParseSYN` (`net_client.c:430-466`): reads the version, `NET_ReadProtocol`, sets `CONNECTED`, stores the protocol. A version-string mismatch only prints a warning "may cause the game to desync" (`net_client.c:460-465`).
5. **REJECTED** (S→C, unreliable): `string msg`. The client honours it only in state `CONNECTING` (`net_client.c:481-497`). The message text goes to `net_client_reject_reason` (`net_client.c:468-479`).
6. After connect, the server sends **WAITING_DATA** every 1 s to each connected client while `WAITING_LAUNCH` (`net_server.c:1868-1880`).
7. The controller sends **LAUNCH** (reliable, empty body) (`net_client.c:303-306`). The server forwards a reliable **LAUNCH** `{int8 num_players}` to every connected client and enters `WAITING_START` (`net_server.c:865-882`). A client in `WAITING_LAUNCH` moves to `WAITING_START` (`net_client.c:533-559`).
8. Every client (the controller with its settings) sends reliable **GAMESTART** (`net_client.c:308-322`, called from `d_loop.c:389`). The server marks `ready=true`. When all connected clients (drones included, `net_server.c:956-969`) are ready, `StartGame` sends each client a reliable **GAMESTART** with `sv_settings` and a per-client `consoleplayer` (`net_server.c:889-952`). The server enters `SERVER_IN_GAME` and clears its receive window.
9. Client `NET_CL_ParseGameStart` (`net_client.c:561-609`) validates:
   - `num_players <= NET_MAXPLAYERS` and `consoleplayer < num_players`;
   - drone implies `consoleplayer < 0`; non-drone implies `consoleplayer >= 0`.
   It then sets `IN_GAME` and clears the receive window, `recvwindow_cmd_base` and `send_queue`.

### 3.3 Protocol negotiation

- `net_protocol_t`: `NET_PROTOCOL_CHOCOLATE_DOOM_0` only (`net_defs.h:119-131`). "Higher-numbered enum values will be preferred ... the order matters" (`net_defs.h:114-116`).
- The wire form is a string name: `"CHOCOLATE_DOOM_0"` (`net_structrw.c:29-35`). "The values in this enum do not have any special value outside of the program ... What matters is the string representation" (`net_defs.h:117-118`).
- The list is `int8 count` followed by `count` NUL-terminated strings (`net_structrw.c:665-675`).
- `NET_ReadProtocolList` returns the last recognised entry in the list, not an explicit maximum. It relies on the writer's enum order (`net_structrw.c:626-658`).
- The negotiated protocol is stored in `conn->protocol` (`net_common.c:60`, `net_client.c:454`). Nothing else in the code branches on it. Not found: any behaviour difference by protocol.
- The same protocol list is appended to QUERY_RESPONSE (`net_structrw.c:171`). The reader tolerates its absence for old servers (`net_structrw.c:151-154`).

### 3.4 What is validated on connect, and what is not

`net_connect_data_t` (`net_defs.h:174-185`), wire order (`net_structrw.c:37-48`): `int8 gamemode, gamemission, lowres_turn, drone, max_players, is_freedoom`, `sha1[20] wad`, `sha1[20] deh`, `int8 player_class`.

| Field | Server-side check |
|---|---|
| gamemode / gamemission | `D_ValidGameMode`; must match the first player's (`net_server.c:706,753-777`) |
| max_players | `<= NET_MAXPLAYERS` only. The first connected slot's value becomes the server limit (`net_server.c:302-315,739`) |
| drone | Accepted. Drones bypass the player-count limit (`net_server.c:739`) |
| lowres_turn | Stored as `recording_lowres`; ORed into `sv_settings.lowres_turn` at start (`net_server.c:825,899-909`) |
| wad_sha1sum / deh_sha1sum / is_freedoom | **Not checked by the server.** Stored (`net_server.c:820-822`). The controller's are echoed to all clients in WAITING_DATA (`net_server.c:437-441`). Each client compares locally and shows a warning dialog that can be dismissed with Continue (`net_gui.c:260-357`, text "this may cause your game to desync", `net_gui.c:353-354`) |
| player_class | Stored (`net_server.c:827`). Copied into `sv_settings.player_classes[]` at start (`net_server.c:913-925`). No range check found |
| player name | `NET_ReadString` (not the "safe" variant) (`net_server.c:716`). Truncated to `MAXPLAYERNAME 30` when placed in wait data (`net_server.c:452-454`). `NET_ReadWaitData` rejects strings of length >= `MAXPLAYERNAME` (`net_structrw.c:501,510`) |

W_Checksum, DEH_Checksum and the freedoom flag are produced by game code (`doom/d_net.c:211-218`, outside set).

### 3.5 Disconnect handshake (`net_common.c`)

- `NET_Conn_Disconnect` sets `DISCONNECTING`, `reason=LOCAL`, `num_retries=0` (`net_common.c:265-276`).
- `NET_Conn_Run` in `DISCONNECTING` sends `DISCONNECT` every 1 s, up to 5 times, then forces `DISCONNECTED` (`net_common.c:324-355`).
- Receiving `DISCONNECT`: reply `DISCONNECT_ACK` and enter `DISCONNECTED_SLEEP` (reason `REMOTE`) (`net_common.c:95-111`).
- Receiving `DISCONNECT_ACK` while `DISCONNECTING`: go to `DISCONNECTED` (`net_common.c:115-128`).
- `DISCONNECTED_SLEEP` becomes `DISCONNECTED` after 5 s so a lost ACK can be re-sent (`net_common.c:356-368`).
- The client treats `DISCONNECTED` and `DISCONNECTED_SLEEP` as gone: `NET_CL_Disconnected` calls `D_ReceiveTic(NULL, NULL)`, then `NET_CL_Shutdown` (`net_client.c:1020-1026,176-179`). `D_Disconnected` is fatal for drones and prints "Disconnected from server." otherwise (`d_loop.c:249-261,274-278`).

---

## 4. The tic pipeline, end to end

### 4.1 Data structures

- `ticcmd_t` (outside set, `d_ticcmd.h:32-52`): `signed char forwardmove, sidemove; short angleturn; byte chatchar, buttons, consistancy, buttons2; int inventory; byte lookfly, arti`.
- `net_ticdiff_t = {unsigned diff; ticcmd_t cmd}` (`net_defs.h:229-233`).
- `net_full_ticcmd_t` (`net_defs.h:237-243`):
```c
signed int latency;
unsigned int seq;
boolean playeringame[NET_MAXPLAYERS];
net_ticdiff_t cmds[NET_MAXPLAYERS];
```
- `d_loop.c` keeps `ticcmd_set_t { ticcmd_t cmds[NET_MAXPLAYERS]; boolean ingame[NET_MAXPLAYERS]; }` and `static ticcmd_set_t ticdata[BACKUPTICS]` (`d_loop.c:43-47,64`). Three counters:
  - `maketic`: next tic to be built locally (`d_loop.c:68`).
  - `recvtic`: number of complete tics received from the server (`d_loop.c:72`).
  - `gametic`: tics run (`d_loop.c:76`).
- Comment: "a gametic cannot be run until ticcmds are received for it from all players" (`d_loop.c:60-61`).

### 4.2 Step by step

1. **Local input.** `TryRunTics` calls `NetUpdate` (`d_loop.c:700`). `NetUpdate` runs `NET_CL_Run`/`NET_SV_Run` (`d_loop.c:218-219`). It converts the adjusted clock into `newtics` (`nowtime = GetAdjustedTime()/ticdup`, `d_loop.c:222-225`) and calls `BuildNewTic` for each (`d_loop.c:240-246`).
2. **BuildNewTic** (`d_loop.c:140-195`):
   - Calls `I_StartTic`, `ProcessEvents`, and `RunMenu` ("Always run the menu", `d_loop.c:147-152`).
   - Drones return without making a tic (`d_loop.c:154-159`).
   - Throttles (4.5 below).
   - `memset(&cmd,0)`, `BuildTiccmd(&cmd, maketic)` (`d_loop.c:181-182`).
   - If connected, `NET_CL_SendTiccmd(&cmd, maketic)` (`d_loop.c:184-187`).
   - Stores `cmd` into `ticdata[maketic % BACKUPTICS].cmds[localplayer]` and sets `ingame[localplayer]=true` (`d_loop.c:189-190`).
   - `++maketic`.
3. **Client send queue** (`net_client.c:395-426`):
   - `NET_TiccmdDiff(&last_ticcmd, ticcmd, &diff)` makes a delta against the previous local cmd.
   - It is stored in `send_queue[maketic % BACKUPTICS]` with `active`, `seq=maketic`, `time=I_GetTimeMS()` (`net_client.c:83-100,407-411`).
   - `last_ticcmd = *ticcmd`.
   - The client sends tics `[maketic - extratics .. maketic]`, clamped at 0 (`net_client.c:417-425`).
   - GAMEDATA layout (`net_client.c:340-391`): `int16 GAMEDATA`, `int8 recvwindow_start&0xff` (the ack), `int8 start&0xff`, `int8 count`, then per tic `int16 last_latency` and the ticcmd diff.
   - The ack field clears `need_to_acknowledge` (`net_client.c:388-390`).
4. **Server receive** (`net_server.c:1161-1296`), requires `SERVER_IN_GAME` and not a drone:
   - Expands the 8-bit `ackseq` and `seq` against the server's `recvwindow_start` (`net_server.c:1205-1206`).
   - For each tic, reads `latency` and the diff, and stores into `recvwindow[seq+i-recvwindow_start][player]` if within `[0, BACKUPTICS)`, else silently skips (`net_server.c:1221-1233`).
   - Raises `client->acknowledged` if `ackseq` is higher (`net_server.c:1241-1245`).
   - Gap detection and resend: item 5.
   - The server stores the sender's diff as received. It does **not** modify, validate or re-encode cmds. Each diff is relative to that player's previous cmd, so receivers must apply every tic of a player in order.
5. **Server decides when to send tic N to client C** (`NET_SV_PumpSendQueue`, `net_server.c:1606-1727`), called per client every `NET_SV_Run` while `IN_GAME` (`net_server.c:1882-1886`):
   - Back-pressure: if `client->sendseq - NET_SV_LatestAcknowledged() > 40`, wait (`net_server.c:1617-1620`).
   - It needs `recvwindow[sendseq - recvwindow_start]` to be in range (`net_server.c:1624-1629`).
   - It needs an **active entry for every other connected, non-NULL player** at that tic. The client does not depend on itself (`net_server.c:1636-1659`). If any is missing, it returns and sends nothing.
   - If there are no other players (`num_players == 0`; for example a lone player or a drone) it will not run more than 10 tics ahead of the window start (`net_server.c:1661-1670`).
   - Builds `net_full_ticcmd_t cmd` (`net_server.c:1674-1706`):
     - `seq = sendseq`.
     - `playeringame[i]` is true for each other player whose entry is active (the receiving client's own slot is always false).
     - `cmds[i]` is the stored diff.
     - `latency` is the **maximum** of the per-player latency values.
   - Stores it in `client->sendqueue[sendseq % BACKUPTICS]` (`net_server.c:1712`).
   - Sends tics `[sendseq - extratics .. sendseq]` clamped at 0 (`net_server.c:1716-1724`), then `++sendseq`.
   - Wire (`net_server.c:1332-1370`): `int16 GAMEDATA`, `int8 start&0xff`, `int8 count`, then per tic `NET_WriteFullTiccmd` = `int16 latency`, `int8 bitfield` of `playeringame` bits 0..7, then one ticcmd diff per set bit (`net_structrw.c:425-458`).
   - `net_full_ticcmd_t.seq` is not on the wire; it only validates the circular buffer (`net_server.c:1355-1358`, which `I_Error`s on mismatch).
   - Each client's send queue is built independently, so clients receive the same per-player diffs but may be at different tics.
6. **Server window advance** (`NET_SV_AdvanceWindow`, `net_server.c:517-571`): shift the receive window by one while `recvwindow_start < min(acknowledged over ALL connected clients, drones included)` and every connected player has an active entry at index 0. It does nothing if no players are connected.
7. **Client receive** (`NET_CL_ParseGameData`, `net_client.c:733-853`):
   - Reads `seq` (8 bits, expanded relative to `recvwindow_start`) and `num_tics`. Sets `need_to_acknowledge` and `gamedata_recv_time` if not already set (`net_client.c:757-761`).
   - Each full ticcmd is parsed and stored in `recvwindow[seq - recvwindow_start + i]` if in `[0,128)`, else dropped (`net_client.c:771-792`).
   - Only the **last** tic in the packet triggers `UpdateClockSync` (`net_client.c:794-802`).
8. **Client window advance** (`NET_CL_AdvanceWindow`, `net_client.c:265-287`): while `recvwindow[0].active`:
   - `NET_CL_ExpandFullTiccmd` (`net_client.c:231-261`) patches each in-game player's cmd against `recvwindow_cmd_base[i]` using `NET_TiccmdPatch`, skipping the local player unless a drone. It saves the result as the new base.
   - `D_ReceiveTic(ticcmds, playeringame)` (`d_loop.c:268-294`) copies other players' cmds and `ingame` into `ticdata[recvtic % BACKUPTICS]` and does `++recvtic`. The local slot is left alone.
   - The window shifts and `recvwindow_start++`. This is the in-order, contiguous gate that guarantees patches are applied in sequence.
   - The ack the client sends back (`recvwindow_start`) therefore means "all tics below this are consumed".
9. **TryRunTics** (`d_loop.c:676-794`):
   - `lowtic = GetLowTic()`, i.e. `min(maketic, recvtic)`, or `recvtic` for drones, when connected (`d_loop.c:540-555`).
   - `availabletics = lowtic - gametic/ticdup`.
   - With `new_sync`, `counts = availabletics`, minimum 1 (`d_loop.c:709-712,732-733`).
   - It loops `NetUpdate` and `I_Sleep(1)` until `lowtic >= gametic/ticdup + counts`. It gives up and returns after `MAX_NETGAME_STALL_TICS 5` tics (`d_loop.c:53,736-758`) so the menu and rendering still run.
   - `I_Error("TryRunTics: lowtic < gametic")` if the invariant breaks (`d_loop.c:742-743`).
   - For each of `counts` groups: `set = &ticdata[(gametic/ticdup) % BACKUPTICS]`. In single player, `SinglePlayerClear` first. Then `ticdup` times: `memcpy(local_playeringame, set->ingame)`, `RunTic(set->cmds, set->ingame)`, `gametic++`, `TicdupSquash(set)` (`d_loop.c:761-793`).
   - `I_Error("gametic>lowtic")` is a second guard (`d_loop.c:779-780`).
10. **RunTic** for Doom (outside set, `doom/d_net.c:69-92`): detects `playeringame[i] && !ingame[i]` and calls `PlayerQuitGame`; sets `netcmds = cmds`; runs `G_Ticker`.

### 4.3 What keeps peers in lockstep, and what is authoritative

- **The ticcmd stream is authoritative; there is no authoritative game state.**
  - The server holds no simulation. It relays each player's ticcmd diffs verbatim, and tic N of the game is only runnable on a client once its `recvwindow` has every other player's tic N (item 4.2 step 5, enforced server-side by "wait until all others' tic is present", and client-side by `GetLowTic`).
  - Every client runs the identical deterministic `RunTic(cmds, ingame)` on identical input per tic. Nothing in the net layer transmits game state.
- **The settings are authoritative from the controller.** Every client adopts `sv_settings` from the server's GAMESTART (`net_client.c:565`, `net_server.c:1035`).
- **`ingame` masks travel with each tic**, so all peers see the same participation per tic.
- **Local player echo.** A client never receives its own cmd. The server leaves `playeringame[self]` false (`net_server.c:1684-1689`), and the client skips its own slot (`net_client.c:240-243`). The client uses its own `ticdata` entry. A client can still not run tic N before building it (`lowtic` includes `maketic`).
- **A missing tic blocks the game.** There is no prediction, substitution or skip. Run is blocked in `TryRunTics`, which polls and returns to the caller after 5 tics so menus work, and then re-enters on the next frame. Recovery is by resend (item 5) or by the 30 s timeout disconnect.
- Players that vanish: item 7.

---

## 5. Wire efficiency and loss handling

**Integer encoding**: big-endian 8/16/32 (`net_packet.c:88-119,270-303`). Signed reads emulate two's complement by hand (`net_packet.c:123-172`). Strings are NUL-terminated (`net_packet.c:177-204`).

**Ticcmd delta encoding** (`net_structrw.c:174-379`). Header `int8 diff` bit flags (`net_defs.h:220-227`):

| Bit | Flag | Payload when set |
|---|---|---|
| 0 | `FORWARD` | `int8 forwardmove` |
| 1 | `SIDE` | `int8 sidemove` |
| 2 | `TURN` | `int8 angleturn/256` if `lowres_turn`, else `int16 angleturn` |
| 3 | `BUTTONS` | `int8 buttons` |
| 4 | `CONSISTANCY` | `int8 consistancy` |
| 5 | `CHATCHAR` | `int8 chatchar` |
| 6 | `RAVEN` | `int8 lookfly`, `int8 arti` |
| 7 | `STRIFE` | `int8 buttons2`, `int16 inventory` |

How the diff is computed (`NET_TiccmdDiff`, `net_structrw.c:305-332`) and applied (`NET_TiccmdPatch`, `net_structrw.c:334-379`):
- A field is flagged when it differs from the previous cmd.
- `chatchar != 0` is always flagged. On patch, a missing `CHATCHAR` yields `chatchar = 0`.
- `RAVEN` is flagged when `lookfly` changed or `arti != 0`. On patch, a missing `RAVEN` zeroes `arti` but keeps `lookfly`.
- `STRIFE` is flagged when `buttons2` changed or `inventory != 0`. On patch, a missing `STRIFE` zeroes `inventory` but keeps `buttons2`.
- Reference ("previous") cmd: sender uses `last_ticcmd`, initial all zeros (`net_client.c:314,403,413`). Receiver uses `recvwindow_cmd_base[i]`, zeroed at game start (`net_client.c:604`).
- `lowres_turn` turns `angleturn` into 8 bits (low byte dropped). It is on whenever any player records a demo without `-longtics` (`net_server.c:899-909`, `doom/d_net.c:152-154,207-209` outside set).

**Redundancy ("extratics")**: each outgoing GAMEDATA, in both directions, re-sends the previous `extratics` tics along with the new one. Default `extratics=1` (`d_loop.c:362-367`), so 2 tics per packet. The value is the controller's and is shared via settings (`net_client.c:417`, `net_server.c:1716`). Neither side re-sends the same tics unless asked.

**Windows**:
- Client send queue and receive window, server receive window and per-client send queue: all `BACKUPTICS = 128` (`net_defs.h:45`; `net_client.c:143,149`; `net_server.c:96,164`).
- Server receive window is 2-D: `[BACKUPTICS][NET_MAXPLAYERS]` (`net_server.c:164`).
- `d_loop.c` `ticdata[BACKUPTICS]`.

**Ack scheme (tic data)**: cumulative, 8-bit. The client's ack is its `recvwindow_start & 0xff`, piggybacked in the GAMEDATA header (`net_client.c:363`). If it has data to ack and has not sent GAMEDATA for 200 ms (this is how drones ack), it sends a standalone `GAMEDATA_ACK {int8}` (`net_client.c:721-726,324-338`). The server keeps `client->acknowledged` as a monotonic maximum (`net_server.c:1241,1325`). The server never acks client tics explicitly: a client learns the server has its tics only because the server keeps sending (and the client-side send queue is never trimmed).

**Gap-triggered resend request** (`GAMEDATA_RESEND`, `int32 start`, `int8 count`, `net_client.c:611-641`, `net_server.c:1051-1090`): when a GAMEDATA arrives whose first tic is beyond the window start, the receiver scans backward over inactive tics that have no outstanding request (`resend_time == 0`) and requests that run (`net_client.c:811-852`, `net_server.c:1253-1295`). The request time is stored per tic in the window.

**Resend timeout**: a still-missing tic with `resend_time != 0` is re-requested after **300 ms** (`net_client.c:668-670`, `net_server.c:1117-1119`), checked every `Run`: client in `NET_CL_CheckResends` (`net_client.c:645-727`), server per player in `NET_SV_CheckResends` (`net_server.c:1094-1157`).

**Deadlock breakers**:
- Client: no game data for more than 1000 ms (`gamedata_recv_time`) and `recvwindow[0]` inactive with no previous request: forces a request for it (`net_client.c:653,677-681`). The comment describes the deadlock: "tics from the server have been lost, so we've stopped generating any more, so the server isn't sending us any".
- Server: no game data from a non-drone client for more than 1000 ms: sends a resend request for the first missing tic through +5, and also re-sends its own queued tics `[acknowledged .. sendseq-1]` to that client (`net_server.c:1736-1791`). The comment says this fixes deadlock with older clients.

**Answering a resend request**:
- Client (`net_client.c:857-911`): refuses if a drone. Trims the range to tics still present in `send_queue` with matching `seq`, then calls `NET_CL_SendTics`.
- Server (`net_server.c:1374-1418`): if any requested tic is no longer in `sendqueue` it logs "pretty fatal" and **ignores** the whole request ("could be a spoofed packet").

**Reliable vs unreliable packet types**:

| Reliable (stop-and-wait) | Unreliable, repeated by design | Unreliable, one-shot |
|---|---|---|
| SYN reply, LAUNCH, GAMESTART, CONSOLE_MESSAGE (all via `NET_Conn_NewReliable`: `net_client.c:305,318`, `net_server.c:198,831,875,938`) | SYN (client resends every 1 s), WAITING_DATA (1 s), KEEPALIVE, GAMEDATA, GAMEDATA_RESEND, GAMEDATA_ACK | REJECTED, QUERY, QUERY_RESPONSE, NAT_HOLE_PUNCH, DISCONNECT/DISCONNECT_ACK (retried at connection level), RELIABLE_ACK |

**Reliable layer** (`net_common.c`):
- The sender keeps a linked list of unacked packets, 8-bit seq (`net_common.c:371-408`).
- Only the head is (re)sent: first send is when `last_send_time < 0`, then every 1000 ms until acked (`net_common.c:314-322`). So effectively one reliable packet in flight.
- The receiver accepts only `seq == reliable_recv_seq`, otherwise discards; it always answers `RELIABLE_ACK {int8 reliable_recv_seq}` (the next expected) (`net_common.c:165-213`). The comments call this "braindead" and "I'm lazy" (`net_common.c:183-184,199-200,312`).
- The sender frees the head only when the ack equals `head.seq + 1 (mod 256)` (`net_common.c:146-158`).
- The list is unbounded (malloc'd).

**Sequence widths and wraparound**:
- Reliable seq: 8-bit, wraps `& 0xff` (`net_common.c:179,192,403`).
- Tic numbers: `unsigned int` internally. GAMEDATA carries only the low 8 bits for the ack and the start tic. `GAMEDATA_RESEND` carries a full 32-bit start.
- `NET_ExpandTicNum(relative, b)` (`net_common.c:413-429`): `result = (relative & ~0xff) | b`; if `l < 0x40 && b > 0xb0` then `-= 0x100`; if `l > 0xb0 && b < 0x40` then `+= 0x100`. Unambiguous only while the true value is within roughly +/-0x40 of `relative`. The expansion base is the receiver's window start (`net_client.c:172`, `net_server.c:166`).
- The code itself bounds the spread: server send throttle of 40 tics (`net_server.c:1617`), local make-ahead of 8 (`d_loop.c:171`).

---

## 6. Timing

**Clock**: game time is `I_GetTimeMS() * TICRATE / 1000` (35 Hz, "35 fps clock", `d_loop.c:121-138`). With `new_sync` the ms value is first offset by `offsetms / FRACUNIT` (`d_loop.c:129-135`). `offsetms` is a global `fixed_t` (`d_loop.c:98`), reset to 0 at `D_StartNetGame` (`d_loop.c:339`).

**ticdup** (`d_loop.c:91-94`): "Reduce the bandwidth needed by sampling game input less and transmitting less. If ticdup is 2, sample half normal". Network tic number is one per group of `ticdup` game tics:
- `entertic = I_GetTime()/ticdup` and `nowtime = GetAdjustedTime()/ticdup` (`d_loop.c:222,687`).
- `RunTic` is called `ticdup` times on the same set (`d_loop.c:777-790`).
- `TicdupSquash` clears `chatchar` and any `BT_SPECIAL` buttons for the duplicates (`d_loop.c:642-654`).
- Source: `-dup n` on the controller (default 1) (`d_loop.c:377-382`). It must be >= 1 (`net_common.c:436`, `d_loop.c:416-419`).

**Latency measurement and PID** (`UpdateClockSync`, `net_client.c:184-224`):
- Called once per GAMEDATA, with the last tic's `seq` and `cmd.latency` (the server's max of other players' reported latencies) (`net_client.c:799-802`).
- Local `latency = now - send_queue[seq % 128].time` if the slot's `seq` equals the tic. If the server tic is ahead of anything sent, `latency = 0`. If the slot holds a newer `seq`, return without update (`net_client.c:190-204`).
- The constants:
```c
#define KP 0.1
#define KI 0.01
#define KD 0.02
error = latency - remote_latency;
cumul_error += error;
offsetms = KP * (FRACUNIT * error)
         - KI * (FRACUNIT * cumul_error)
         + (KD * FRACUNIT) * (last_error - error);
```
(`net_client.c:207-217`; comment "manually trained parameters").
- `last_latency = latency` is what the client reports to the server in every sent tic (`net_client.c:161,220,375`).
- `last_error` and `cumul_error` are function-statics, never reset or clamped (`net_client.c:187`).
- Meaning: each client compares its own send-to-receive latency against the worst latency among the others and shifts its clock so the slower one runs earlier. The comment on `error` says "How does our latency compare to the worst other player?" (`net_client.c:211`).

**new_sync vs old sync**:
- `settings->new_sync = !M_ParmExists("-oldsync")` on every client (`d_loop.c:352`). The controller's value is the one broadcast. All clients then read `new_sync = settings->new_sync` (`d_loop.c:414`).
- **new_sync = true** (default):
  - The clock includes `offsetms` (`d_loop.c:129-135`).
  - `BuildNewTic` allows up to 8 tics of make-ahead ("Never go more than ~200ms ahead", `d_loop.c:169-172`).
  - `TryRunTics` runs all available tics: `counts = availabletics` (`d_loop.c:709-712`).
  - `OldNetSync` is not used.
- **old sync** (`-oldsync`, "original network client sync code", `d_loop.c:346-352`):
  - No offset.
  - `BuildNewTic` stops at `maketic - gameticdiv >= 5` (`d_loop.c:174-178`).
  - `TryRunTics` limits `counts` by `realtics` (`d_loop.c:715-730`).
  - `OldNetSync` (`d_loop.c:561-608`): the "key player" is the first set bit of `local_playeringame`. Non-key players decrement `lasttime` when `maketic <= recvtic` (speed up) and set `skiptics = 1` if `oldnettics > recvtic` held for 4 consecutive frames (slow down). The key player does not adapt.
  - `skiptics` is applied in `NetUpdate` (`d_loop.c:227-236`).
- The code has a TODO "Message disabled until we fix new_sync" (`d_loop.c:421-425`).

**Slow peer effect**:
- The server never advances without all players' input, because it will not emit tic N to anyone until every other player's tic N has arrived (`net_server.c:1650-1656`). Therefore every client is capped to the slowest sender, plus the 5-tic stall limit before it yields to rendering (`d_loop.c:751-754`).
- A client that stops acknowledging (including a drone) stalls all senders: the server's back-pressure uses the lowest ack across all connected clients (`net_server.c:494-511,1617`). Tic generation is also stopped at the window start, because the receive window cannot advance (`net_server.c:531-561`). This lasts until the 30 s timeout disconnects it.
- The PID loop shifts the faster client's clock, as above.
- There is no server clock and no server-side tic rate: the server is purely reactive to arrivals.

---

## 7. Join, leave, drones, end of game

- **Joining** is only possible while the server is `SERVER_WAITING_LAUNCH`; later SYNs get "Server is not currently accepting connections" (`net_server.c:726-733`). There is no mid-game join.
- **Drones/observers**:
  - A drone is a client with `connect_data.drone` (set by `-drone` at `d_loop.c:504-507`, or `-left`/`-right` in `doom/d_net.c:170-186`, outside set).
  - It does not count as a player (`player_number = -1`, `net_server.c:250`) and is not eligible to be controller.
  - It does not send GAMEDATA (`net_server.c:1180-1185`, `net_client.c:865-869`) and cannot answer resends. `BuildNewTic` returns early for drones (`d_loop.c:154-159`).
  - It receives every player's cmds, with no player excluded, because `sv_players[i] == client` is never true (`net_server.c:1684`), and the client expands all slots when `drone` (`net_client.c:240`).
  - `GetLowTic` uses `recvtic` only (`d_loop.c:548-551`). A drone's `consoleplayer` on the wire is negative (the client rejects a mismatch, `net_client.c:520-527,587-595`), and `D_StartNetGame` then sets it to 0 (`d_loop.c:397-400`).
  - Drones must ack and so are included in `LatestAcknowledged` and `AllNodesReady`.
  - Disconnecting from the server in drone mode is fatal (`d_loop.c:253-256`).
- **Player disconnect mid-game**:
  - The server marks the slot inactive (`net_server.c:1831-1833`). `sv_players[]` entries stay as stale pointers, because `NET_SV_AssignPlayers` is not re-run in-game.
  - `ClientConnected()` is now false, so `PumpSendQueue` stops waiting for that player (`net_server.c:1645-1648`). Tics already received for it are still forwarded until its window entries run out; afterwards `playeringame[i]` is false (`net_server.c:1692-1696`).
  - The receiving clients see `ingame[i]` go false, and the game calls `PlayerQuitGame` ("Player N left the game", `doom/d_net.c:43-67,73-81`, outside set).
  - A timeout broadcasts "Client '%s' timed out and disconnected" to all clients as a reliable CONSOLE_MESSAGE (`net_server.c:1820-1827,207-226`).
  - A non-drone disconnect during `WAITING_START` aborts startup for all (`net_server.c:1835-1844`).
- **End of game** (net-level):
  - The net layer has no "level end", "game over" or "exit" message.
  - When no connected players remain (`NET_SV_NumPlayers() <= 0`), `NET_SV_GameEnded` returns the server to `WAITING_LAUNCH`, resets `sv_gamemode = indetermined`, and disconnects every remaining client (drones) (`net_server.c:1796-1810,1854-1858`).
  - Normal quit: `D_QuitNetGame` = `NET_SV_Shutdown()` then `NET_CL_Disconnect()` (`d_loop.c:534-538`). It is registered with `I_AtExit` (`d_loop.c:436`). `NET_SV_Shutdown` disconnects all clients and waits up to 5 s, running `NET_CL_Run` in case the client is the loopback one (`net_server.c:2038-2097`).
  - The comment on `D_QuitNetGame` is "leave a net game without hanging the other players" (`d_loop.c:530-533`).
- **Pause/save in netgames** travel as `BT_SPECIAL` button bits in ticcmds (`doom/g_game.c:1018-1045`, outside set), not as net packets.

---

## 8. Desync detection

What exists:
- **Per-tic consistency byte in `ticcmd_t.consistancy`.** The net layer only transports it:
  - It is diffed and sent as flag `NET_TICDIFF_CONSISTANCY` (`net_structrw.c:200-201,266-271,318-319`).
  - It has no other special handling in any file I read. `d_ticcmd.h:41` calls it "checks for net game" and notes "[STRIFE] ... consistancy is a short, not a byte" (outside set).
- **The check itself lives in the game layer** (outside set, `doom/g_game.c:1001-1013`):
  - For each player and each non-duplicate tic, in a netgame and not a demo: `if (gametic > BACKUPTICS && consistancy[i][buf] != cmd->consistancy) I_Error("consistency failure (%i should be %i)", ...)`.
  - Then it stores `consistancy[i][buf] = players[i].mo->x` (or `rndindex` if no mobj). The array is `byte`, so only the low 8 bits are kept (`doom/g_game.c:153`).
  - `G_BuildTiccmd` fills `cmd->consistancy` from `consistancy[consoleplayer][maketic%BACKUPTICS]` (`doom/g_game.c:343-344`).
- **Startup-time warnings only** (not desync detection): WAD/DEH SHA1 and freedoom mismatch dialog (`net_gui.c:260-357`); client/server version string mismatch warning (`net_client.c:460-465`). Neither blocks play.

What does not exist (searched all assigned files):
- No state hash exchanged through the net layer.
- No server-side comparison between clients.
- No periodic checksum packet.
- No resync or rejoin mechanism.
- On a mismatch the client aborts via `I_Error`; the server is not told and learns only through disconnect.

---

## 9. Game settings exchange

`net_gamesettings_t` (`net_defs.h:190-218`): `ticdup, extratics, deathmatch, episode, nomonsters, fast_monsters, respawn_monsters, map, skill, gameversion, lowres_turn, new_sync, timelimit, loadgame, random [Strife only]`; server-only: `num_players, consoleplayer`; `player_classes[NET_MAXPLAYERS]` (Hexen classes).

Wire (`NET_WriteSettings`, `net_structrw.c:63-89`): `int8` ticdup, extratics, deathmatch, nomonsters, fast_monsters, respawn_monsters, episode, map, skill, gameversion, lowres_turn, new_sync; `int32 timelimit`; `int8` loadgame, random, num_players, consoleplayer; then `num_players` x `int8 player_class`. Note that the write order differs from the struct order. `skill`, `loadgame` and `consoleplayer` are read as signed 8-bit (`net_structrw.c:104,109,112`). The reader caps the class loop at `NET_MAXPLAYERS` (`net_structrw.c:119`).

Flow:
1. **Game code fills the struct** from its globals (`SaveGameSettings`, `doom/d_net.c:136-155`, outside set); `D_StartNetGame` adds `new_sync`, `extratics` (default 1), `ticdup` (default 1) from `-oldsync`, `-extratics`, `-dup` (`d_loop.c:352-382`), and defaults `consoleplayer=0, num_players=1, player_classes[0]=player_class` (`d_loop.c:342-344`).
2. **Every client** sends it in a reliable GAMESTART (`net_client.c:308-322`), but the server **only reads the controller's** (`net_server.c:1018-1036`). It validates with `NET_ValidGameSettings`, then `sv_settings = settings`. Non-controllers just set `ready=true` and the packet body is ignored.
3. `StartGame` overrides, before sending (`net_server.c:889-952`):
   - `lowres_turn` = OR of every player's `recording_lowres`;
   - `num_players`;
   - `player_classes[i]` from each player's connect data;
   - `consoleplayer` per recipient (`-1` for drones; `player_number`).
   Drones are not counted in `num_players`.
4. **Every client** parses and validates (item 3.2 step 9) and stores into the static `settings`. `NET_CL_GetSettings` returns it only in `IN_GAME` (`net_client.c:1155-1165`). `D_StartNetGame` then sets `localplayer`, `local_playeringame`, `ticdup`, `new_sync` (`d_loop.c:404-419`). `LoadGameSettings` sets the game globals, including `startloadgame`, `timelimit`, `consoleplayer` and `playeringame[]` (`doom/d_net.c:105-131`, outside set).

`NET_ValidGameSettings` (`net_common.c:433-455`) checks only: `ticdup > 0`; `extratics >= 0`; `deathmatch` in 0..2; `skill` in `sk_noitems..sk_nightmare`; `D_ValidGameVersion`; `D_ValidEpisodeMap`. It does not check `loadgame`, `timelimit`, `new_sync`, `nomonsters`, `fast_monsters`, `respawn_monsters`, `random`, or any upper bound on `ticdup` and `extratics`.

Specific cases:
- **Loadgame**: the net layer carries only an `int8` slot index. Each client loads from its own disk. There is no save-data transfer in the net code (not found).
- **timelimit**: carried as `int32`. The net layer does nothing else with it; the game applies it (`doom/d_net.c:118,269-275`, outside set).
- **Random seed**: the only net-layer field is `int8 random`, commented "[Strife only]" (`net_defs.h:206`). Not found: any PRNG seed exchange for the normal game. `prng_seed_t` (16 bytes, `aes_prng.h:25`) exists only for secure demos (below).
- **Player classes**: server stores each client's `player_class` and sends the whole array (`net_server.c:913-925`).

---

## 10. The seam with vanilla game code

`loop_interface_t` (`d_loop.h:33-51`), registered via `D_RegisterLoopCallbacks` (`d_loop.c:796-799`):
- `void (*ProcessEvents)()`: read events from the queue and process them.
- `void (*BuildTiccmd)(ticcmd_t *cmd, int maketic)`: "Given the current input state, fill in the fields of the specified ticcmd_t structure with data for a new tic."
- `void (*RunTic)(ticcmd_t *cmds, boolean *ingame)`: "Advance the game forward one tic, using the specified player input."
- `void (*RunMenu)()`: "Run the menu (runs independently of the game)."

Doom registers `{D_ProcessEvents, G_BuildTiccmd, RunTic, M_Ticker}` (`doom/d_net.c:94-99`, outside set).

What `d_loop.c` expects from the game:
- Callbacks are called from `BuildNewTic`: `ProcessEvents` and `RunMenu` every call, `BuildTiccmd` only when a tic is made (`d_loop.c:147-182`). `RunTic` is called in `TryRunTics` (`d_loop.c:784`).
- `I_StartTic`, `I_GetTime`, `I_GetTimeMS`, `I_Sleep`, `I_Error` and `TICRATE` are used directly.
- The game calls `NetUpdate()` from other places (`strife/r_main.c:927-943`, `strife/d_main.c:351`, outside set), `TryRunTics()` once per frame, and `D_StartGameLoop()` before the loop (`strife/d_main.c:517-547`).
- `D_InitNetGame`, `D_StartNetGame` and `D_QuitNetGame` are driven from `doom/d_main.c:1810-1814,1967-1968` (outside set).
- Extern symbols read by net code: `drone` (`net_client.h:51`), `ticdup`, `gametic`, `singletics`, `offsetms` (`d_loop.h:79-92`).
- `D_NonVanillaRecord` / `D_NonVanillaPlayback` are demo helpers living in `d_loop.c:801-880`, not network code.

Preserved from vanilla (per code and comments):
- `ticcmd_t` is still the unit of exchange, including the `consistancy` field and the `chatchar` field. `BACKUPTICS` is still the ring size.
- Tic numbering: `maketic` / `gametic` / `recvtic` naming and semantics, with `gametic` being "the tic about to (or currently being) run" (`d_loop.c:55-61`).
- `ticdup` semantics, including the squash of repeated tics (`d_loop.c:91-94,642-654`).
- `extratics` is retained as the `-extratics` option for sending extra tics "as insurance against dropped packets" (`d_loop.c:354-367`).
- The old sync algorithm is kept as `-oldsync` ("original network client sync code", `d_loop.c:346-352`).
- `MAX_NETGAME_STALL_TICS`: "Vanilla Doom used 20 for this value, but we use a smaller value" (`d_loop.c:49-53`).
- The old `ticcmd_t` consistency failure remains a fatal `I_Error` in the game layer (`doom/g_game.c:1006`, outside set).

Replaced:
- The transport and topology: UDP star around a server instead of vanilla's peer-to-peer node mesh. Nodes are `net_client_t` slots; `MAXNETNODES` is "different to NET_MAXPLAYERS, as there may be observers" (`net_defs.h:27-31`).
- Packet format, reliable layer, handshake, game-start negotiation, per-tic delta compression, loss recovery, clock sync (PID). None of these is described as vanilla-compatible in the files read.
- `NET_MAXPLAYERS 8` is the net maximum. "individual games have their own values for MAXPLAYERS that can be smaller" (`net_defs.h:33-35`).
- `loop_interface_t` indirection so one `d_loop.c` serves Doom, Heretic, Hexen and Strife (the code carries Raven and Strife cmd fields).
- The `drone` flag and `local_playeringame` replace vanilla's node/observer handling (`d_loop.c:108-112`).

---

## 11. LAN discovery and master-server protocol

**LAN**:
- The client's `NET_StartLANQuery` adds a `QUERY_TARGET_BROADCAST` target (`net_query.c:647-659`). `SendOneQuery` sends `QUERY` through `NET_SendBroadcast` on the query context (`net_query.c:258-275,470-472`). The SDL module sends it to `INADDR_BROADCAST` at the module's `port` (`net_sdl.c:234-238`; default `DEFAULT_PORT 2342`, `net_sdl.c:42`).
- Servers answer `QUERY` from anyone with `QUERY_RESPONSE` (`net_server.c:1564-1567,1422-1471`). The server answers even without being a connected client, and in any server state.
- Payload (`NET_WriteQueryData`, `net_structrw.c:159-172`): `string version (PACKAGE_STRING)`, `int8 server_state, num_players, max_players, gamemode, gamemission`, `string description` (from `-servername`, else "Unnamed server", `net_server.c:1453-1462`), protocol list.
- A response from an unknown address is accepted only if the broadcast target is in `QUERIED` state; a new target is then created (`net_query.c:302-329`).
- Rate and retry: one query every 50 ms globally (`net_query.c:438-441`). Per-target timeout `QUERY_TIMEOUT_SECS 2` (`net_query.c:41,448-451`), `QUERY_MAX_ATTEMPTS 3` (`net_query.c:49,508-512`). Ping = receive time minus `query_time` (`net_query.c:338`).
- `NET_FindLANServer` (used by `-autojoin`) takes the first responder (`net_query.c:850-881`). `-search`/`-query` command paths call `NET_MasterQuery`/`NET_QueryAddress` (`strife/d_main.c:1547-1561`, outside set).

**Master server**:
- Address: `master.chocolate-doom.org:2342` (`net_query.c:37`). It is resolved by name; the server re-resolves every 8 h (`net_server.c:46,1930-1939`).
- Master packet types (`net_defs.h:156-170`): `ADD, ADD_RESPONSE, QUERY, QUERY_RESPONSE, GET_METADATA, GET_METADATA_RESPONSE, SIGN_START, SIGN_START_RESPONSE, SIGN_END, SIGN_END_RESPONSE, NAT_HOLE_PUNCH, NAT_HOLE_PUNCH_ALL`. `GET_METADATA*` are defined but not used by any code read.
- **Server registration**: a game server sends `ADD` (a bare `int16`) to the master at startup and every 30 s (`MASTER_REFRESH_PERIOD`, `net_server.c:43,1943-1947,1950-1976`). `-privateserver` skips registration (`net_server.c:1959-1966`). The `ADD_RESPONSE` result is `int16`; non-zero means registered (`net_query.c:123-152`).
- **Query of the master**: client sends `QUERY` then `NAT_HOLE_PUNCH_ALL` (`net_query.c:169-184`). The `QUERY_RESPONSE` body is a series of NUL-terminated address strings until the read fails. Each is resolved and queued as a normal server target, then queried with the LAN-style `QUERY` (`net_query.c:348-391`).
- **NAT hole punching**: if no SYN response after 2 s, the client sends `NAT_HOLE_PUNCH {string server addr}` to the master (`net_client.c:1116-1121`, `net_query.c:188-206`). The master presumably tells the server; the server parses a master `NAT_HOLE_PUNCH` carrying an address string and sends a bare `NAT_HOLE_PUNCH` to that address (`net_server.c:1473-1499`).
- The server takes master packets only if `addr == master_server` (pointer compare on the resolved address) (`net_server.c:1537-1541`).
- **Secure demos / signing**: `NET_StartSecureDemo` (`SIGN_START` -> `SIGN_START_RESPONSE`: 16-byte PRNG seed + signature string) and `NET_EndSecureDemo` (`SIGN_END {demo SHA1, start message}` -> signature string), blocking up to `SIGNATURE_TIMEOUT_SECS 5` (`net_query.c:45,883-1005`). The client never verifies the signature, only stores and returns it. **These two functions have no declaration in any header and no caller in the tree** (`grep SecureDemo` shows only `net_query.c:924,971`). They are dead code here.
- Not found: any authentication, encryption, challenge or cookie in the game or query protocols.

---

## 12. Robustness and security

**Parsing safety**:
- Every `NET_Read*` checks remaining length and returns false on short reads (`net_packet.c:75,92,110`). `NET_ReadString` returns NULL if no NUL before the end (`net_packet.c:177-204`). Callers check results and drop on failure (for example `net_server.c:648,675,700,1190-1196`).
- `NET_ReadSafeString` removes non-printable bytes in place (keeps `isprint` and `\n`). It is used for the server version, reject message, console message, and query version and description (`net_packet.c:209-235`; `net_client.c:437,485,919`; `net_structrw.c:135,149`). The code comment admits it is ASCII-only ("very naive way"). Player names from SYN are not passed through it (`net_server.c:716`), though the name is length-limited when relayed.
- Receive buffer is 1500 bytes (`net_sdl.c:188`). `NET_SDL_RecvPacket` copies exactly `recvpacket->len` (`net_sdl.c:294-298`).
- Packet writes grow by doubling without a cap (`net_packet.c:239-255`). I found no MTU check on outgoing packets.

**Range checks on parsed data**:
- Settings and `consoleplayer` ranges: `net_client.c:578-595`. WAITING_DATA sanity (`num_players <= max_players`, `ready <= num_players`, `max_players <= NET_MAXPLAYERS`, consoleplayer vs drone): `net_client.c:511-527`. `NET_ReadWaitData` loop capped at `NET_MAXPLAYERS`: `net_structrw.c:497`.
- Server GAMEDATA: tics outside the window skipped (`net_server.c:1223-1228`); drones and wrong state refused (`net_server.c:1173-1185`); `ackseq` only ever increases (`net_server.c:1241,1325`).
- `GAMEDATA_ACK` / `GAMEDATA` / resend handlers require `SERVER_IN_GAME` or `server_state` checks: `net_server.c:1173,1304`. Client GAMEDATA handler does not check `client_state == IN_GAME` (`net_client.c:733-853`; I found no such check).
- `NET_CL_ParseGameStart` reads into the global `settings` before checking `client_state` (`net_client.c:565-576`).
- Server requires packets for non-SYN, non-QUERY types to come from a known client address (`net_server.c:1568-1571`). The client accepts only packets with `addr == server_addr` (`net_client.c:1007-1010`).
- Authentication and spoofing: only the UDP source address is checked (pointer-compared via the address table, `net_sdl.c:69-141`). The "this could be a spoofed packet" comment at `net_server.c:1406-1408` confirms spoofing is a recognised risk, handled by ignoring the packet. Not found: tokens or signatures on game packets.

**Allocation limits**:
- Client slots are limited by `MAXNETNODES 16`; the loopback queue holds 15 packets.
- Unbounded: reliable packet list per connection (`net_common.c:389-399`), query target array (`I_Realloc` per target, `net_query.c:229`), SDL address table (doubles, `net_sdl.c:105-127`, entries freed when refcount hits 0).
- `NET_SDL_FreeAddress` dereferences `addr_table[i]` without a NULL check while scanning (`net_sdl.c:147-155`).
- `extratics` and `ticdup` are only checked for the lower bound (`net_common.c:436-440`). With `extratics >= 128` the server's `NET_SV_SendTics` would request tics already overwritten in its 128-entry `sendqueue` and abort via `I_Error("Wanted to send %i, but %i is in its place")` (`net_server.c:1716-1724,1355-1358`). This is derived from reading the code, not from running it.
- `NET_SV_ParseResendRequest`: `last = start + num_tics - 1` is unsigned, so `num_tics == 0` with `start == 0` makes `last = UINT_MAX`. The loop then ends at the first missing tic (`net_server.c:1395-1413`). Also derived from reading.

**Misc**:
- Error handling in transport is fatal: `SDLNet_UDP_Send/Recv` errors call `I_Error` (`net_sdl.c:270-274,283-287`).
- Master/query sends are not authenticated.
- The server's `NET_SV_SendWaitingData` hides non-LAN players' IP addresses from public clients ("For privacy", `net_server.c:443-477`, ranges `127.*`/"local client", `10.*`, `192.168.*` only; `172.16/12` is not treated as private, `net_server.c:393-406`).

---

## 13. Testing hooks

- **Packet loss injection**: a compile-time-only hook. Defining `DROP_PACKETS` makes `NET_SDL_SendPacket` drop 1 in 4 outgoing packets with `rand()` (`net_sdl.c:260-263`) and seeds `srand(time(NULL))` at init (`net_sdl.c:190-192,220-222`). It applies only to the SDL module, not loopback. No code in the tree defines it. There is no runtime flag.
- **Latency, reordering, duplication, bandwidth shaping**: not found.
- **Deterministic loopback**: `net_loop.c` is deterministic (FIFO, no randomness, drops only on full queue) and fully in-process. Not found: any harness, script or test that uses it.
- **Logging**: `-netlog <file>` opens a text log (`net_common.c:466-480`). `NET_Log` prefixes each line with `I_GetTimeMS()` (`net_common.c:482-496`) and `NET_LogPacket` hex-dumps remaining bytes (`net_common.c:498-526`). The client and server log nearly every step. This is the only built-in observability.
- A commented-out bytes-per-second counter exists in `net_sdl.c:244-258` (`#if 0`).
- Not found: any unit test for net_*.c within the files read.

---

## 14. Constants table

| Constant | Value | Where |
|---|---|---|
| `MAXNETNODES` | 16 | `net_defs.h:31` |
| `NET_MAXPLAYERS` | 8 | `net_defs.h:37` |
| `MAXPLAYERNAME` | 30 | `net_defs.h:41` |
| `BACKUPTICS` | 128 | `net_defs.h:45` |
| `NET_MAGIC_NUMBER` | 1454104972U | `net_defs.h:103` |
| `NET_OLD_MAGIC_NUMBER` | 3436803284U | `net_defs.h:106` |
| `NET_RELIABLE_PACKET` | 1<<15 | `net_defs.h:110` |
| Protocol string | "CHOCOLATE_DOOM_0" | `net_structrw.c:34` |
| Default UDP port | 2342 (`-port`) | `net_sdl.c:42,175-177` |
| Recv packet buffer | 1500 bytes | `net_sdl.c:188` |
| Initial packet alloc (0 means) | 256 bytes | `net_packet.c:32-33` |
| Net module limit per context | 16 | `net_io.c:26` |
| Loopback queue size | 16 (15 usable) | `net_loop.c:28` |
| Connection timeout | 30 s | `net_common.c:36` |
| Keepalive period | 1 s | `net_common.c:40` |
| Reliable resend | 1000 ms | `net_common.c:316` |
| Reliable seq width | 8 bits | `net_common.c:179,403` |
| `MAX_RETRIES` (disconnect) | 5 | `net_common.h:65` |
| Disconnect retry interval | 1000 ms | `net_common.c:329` |
| `DISCONNECTED_SLEEP` | 5000 ms | `net_common.c:361` |
| Client SYN interval / timeout / hole-punch | 1 s / 5 s / 2 s | `net_client.c:1103,1110,1116` |
| Client disconnect wait | 5 s | `net_client.c:1186` |
| Server shutdown wait | 5 s | `net_server.c:2082` |
| Resend request retry | 300 ms | `net_client.c:670`, `net_server.c:1119` |
| Client deadlock trigger | 1000 ms | `net_client.c:653` |
| Server deadlock trigger / extent | 1000 ms / +5 tics | `net_server.c:1752,1766` |
| Client standalone ack delay | 200 ms | `net_client.c:721` |
| Server send back-pressure | 40 tics | `net_server.c:1617` |
| Server lone-player run-ahead cap | 10 tics | `net_server.c:1667` |
| Waiting data period | 1 s | `net_server.c:1875` |
| `extratics` default | 1 | `d_loop.c:367` |
| `ticdup` default | 1 | `d_loop.c:382` |
| `MAX_NETGAME_STALL_TICS` | 5 | `d_loop.c:53` |
| Local make-ahead limit | new_sync: 8 tics; no net client: 2; old sync: 5 | `d_loop.c:166-178` |
| PID gains | KP 0.1, KI 0.01, KD 0.02 | `net_client.c:207-209` |
| Latency field | int16 signed ms | `net_structrw.c:392,432` |
| Master address | master.chocolate-doom.org:2342 | `net_query.c:37` |
| Master refresh / re-resolve | 30 s / 8 h | `net_server.c:43,46` |
| Query timeout / attempts / spacing | 2 s / 3 / 50 ms | `net_query.c:41,49,438` |
| Signature timeout | 5 s | `net_query.c:45` |
| SHA1 digest size | 20 bytes (`sha1_digest_t`) | `sha1.h:24` |
| `prng_seed_t` | 16 bytes | `aes_prng.h:25` |
| `TICRATE` (used for time) | 35 ("35 fps clock") | `d_loop.c:121,137` |

---

## 15. Doom-specific parts that would have to be re-decided

Derived only from the code read. Items grouped by where they sit in it.

**Fixed by `ticcmd_t` and its codec**:
- The field set: `forwardmove`, `sidemove`, `angleturn`, `chatchar`, `buttons`, `consistancy`, `buttons2`, `inventory`, `lookfly`, `arti` (`d_ticcmd.h:32-52`).
- The delta flag set and which flags are "sticky" versus reset on patch: `NET_TICDIFF_*`, including the special-case zeroing of `chatchar`, `arti`, `inventory` (`net_defs.h:220-227`, `net_structrw.c:174-379`).
- The `lowres_turn` rule (`angleturn/256` as one byte), demo-recording-driven (`net_structrw.c:189-196`, `net_server.c:899-909`).
- Field widths (`int8` `forwardmove`, `buttons` etc.).
- `TicdupSquash`, which clears `chatchar` and `BT_SPECIAL` (`d_loop.c:642-654`).

**Fixed by game identity and rules in `net_connect_data_t` and `net_gamesettings_t`**:
- Connect data: `gamemode`, `gamemission`, `is_freedoom`, `player_class`, `max_players` (`net_defs.h:174-185`), plus validation via `D_ValidGameMode` (`net_server.c:706`).
- Settings fields `deathmatch`, `episode`, `map`, `skill`, `nomonsters`, `fast_monsters`, `respawn_monsters`, `gameversion`, `timelimit`, `loadgame`, `random` ("[Strife only]"), and Hexen `player_classes` (`net_defs.h:190-218`).
- `NET_ValidGameSettings` rules: `deathmatch <= 2`, skill range, `D_ValidGameVersion`, `D_ValidEpisodeMap` (`net_common.c:433-455`).
- `new_sync`, `ticdup`, `extratics` are not game-specific.
- Query and master tables: `GameDescription` (doom, doom2, tnt, plutonia, chex, hacx, heretic, hexen, strife) (`net_query.c:703-735`). `net_petname.c` nouns by game (`net_petname.c:85-115`).

**Fixed by integrity checks specific to WAD data**:
- WAD directory SHA1 and dehacked SHA1 plus the freedoom flag, only compared client-side with warnings (`net_gui.c:260-357`, `net_structrw.c:45-46,477-479`).

**Fixed by the consistency scheme (game layer, outside set)**:
- Per-tic consistency value: player `mo->x` truncated to a byte, or `rndindex` (`doom/g_game.c:1009-1012`). The net layer provides only the one-byte field and flag.

**Fixed by the lockstep and player model in `d_loop.c`**:
- 35 Hz `TICRATE`, `BACKUPTICS = 128` ring, `ticdup` groups (`d_loop.c:121-138`).
- `loop_interface_t` with exactly the four callbacks.
- Pause/save as `BT_SPECIAL` button bits in ticcmds (`doom/g_game.c:1018-1045`, outside set).
- Player-count model: `NET_MAXPLAYERS 8` (also hard-wired into the 1-byte `playeringame` bitfield, `net_structrw.c:437-447`), `MAXNETNODES 16`, observers as drones with `consoleplayer < 0`.
- "Key player" in old sync (`d_loop.c:561-608`).
- Controller-only settings and launch.

**Not Doom-specific (the transport/session machinery)**: net_io, net_packet, the connection layer, reliable stop-and-wait, keepalive/timeout, handshake framing, protocol-name negotiation, resend/ack/window logic in client and server, loopback, query/master packet format, and the wire constants in item 14. They contain no references to Doom data beyond the types listed above.
