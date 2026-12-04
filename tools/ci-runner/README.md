# Local runner for jobs that need the original game files

The original `DUKE3D.EXE`, GRP and demo files cannot be put in the repository or on GitHub's machines.
Any job that plays a retail demo, on the DOS executable or on the port, therefore runs here: a GitHub
Actions runner on a machine that already has `gamefiles/`. Builds, packaging and unit tests stay on
GitHub-hosted runners.

Jobs select it with `runs-on: [self-hosted, dn3d-data]` and find the files at `$DN3D_GAMEFILES`.

## How it is isolated

The repository is public, and GitHub advises against self-hosted runners on public repositories because
a pull request can ask to run code on them. This setup accepts that only with these guards:

| Guard | Where |
|---|---|
| Every workflow run from an outside pull request waits for the owner's approval | repository setting, checked by `run-runner.sh` before each job; the runner refuses to start if it is relaxed |
| One job per container, then the container is destroyed | `--ephemeral`, `podman run --rm` |
| Rootless container, unprivileged user inside, no capabilities | `run-runner.sh`, `Containerfile` |
| The host home directory is not mounted; `gamefiles/` is mounted read-only | `run-runner.sh` |
| The registration token is removed from the environment before the job starts | `entrypoint.sh` |
| The host runs a private copy of `run-runner.sh`, not the one in the working tree | `install.sh` |
| Workflows that use this runner have no `pull_request` trigger and pin actions by commit | `.github/workflows/` |

Left open: a job has normal outbound network access, so approved code could copy the game files out.
Never approve a run from a pull request you have not read.

## Install, check, remove

```
sh tools/ci-runner/install.sh OWNER/REPO /absolute/path/to/gamefiles
systemctl --user status dn3d-runner
gh api repos/OWNER/REPO/actions/runners --jq '.runners[] | {name, status}'
```

Needs `podman`, `gh` logged in as a repository admin, and a systemd user session. The service runs
while you are logged in; `loginctl enable-linger` keeps it running after logout.

```
systemctl --user disable --now dn3d-runner
gh api repos/OWNER/REPO/actions/runners --jq '.runners[].id' | xargs -I{} gh api -X DELETE repos/OWNER/REPO/actions/runners/{}
```

To update the runner software, change `RUNNER_VERSION` and `RUNNER_SHA256` in `Containerfile` and run
`install.sh` again. The runner also updates itself inside the container when GitHub requires it.

`preflight.sh` is the first step of every job on this runner: it checks the files against pinned
checksums, that they are read-only, and that the emulator is present.
