#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Host side: start one throwaway runner container per job, forever.
# Installed and started by install.sh. Needs: gh (logged in as a repo admin), podman.
set -eu
REPO=${DN3D_REPO:?owner/name}
GAMEFILES=${DN3D_GAMEFILES:?absolute path of gamefiles/}
IMAGE=${DN3D_RUNNER_IMAGE:-localhost/dn3d-runner}

while :; do
    # A public repository lets anyone open a pull request that asks for this runner. Refuse to serve
    # unless GitHub holds every such run for approval by the owner.
    visibility=$(gh api "repos/$REPO" --jq .visibility)
    policy=$(gh api "repos/$REPO/actions/permissions/fork-pr-contributor-approval" --jq .approval_policy)
    if [ "$visibility" = public ] && [ "$policy" != all_external_contributors ]; then
        echo "refusing to run: $REPO is public and fork approval policy is '$policy'" >&2
        exit 1
    fi

    RUNNER_TOKEN=$(gh api -X POST "repos/$REPO/actions/runners/registration-token" --jq .token)
    export RUNNER_TOKEN
    podman run --rm --replace --name dn3d-runner \
        --cap-drop=all --security-opt=no-new-privileges \
        --pids-limit=4096 --memory=16g --shm-size=512m --tmpfs /tmp:rw,size=8g,mode=1777 \
        --volume "$GAMEFILES:/gamefiles:ro" \
        --env RUNNER_TOKEN --env RUNNER_URL="https://github.com/$REPO" --env DN3D_GAMEFILES=/gamefiles \
        "$IMAGE" || echo "runner container exited with $?" >&2
    unset RUNNER_TOKEN
    sleep 10
done
