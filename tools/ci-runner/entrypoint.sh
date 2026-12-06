#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Inside the container: register a runner that takes exactly one job, then run it.
set -eu
: "${RUNNER_URL:?}" "${RUNNER_TOKEN:?}"

./config.sh --unattended --ephemeral --replace \
    --url "$RUNNER_URL" --token "$RUNNER_TOKEN" \
    --name "${RUNNER_NAME:-local-oracle}" --labels "${RUNNER_LABELS:-dn3d-data}" --work _work

# The registration token must not be readable by the job.
unset RUNNER_TOKEN
exec ./run.sh
