#!/usr/bin/env bash
# Run a command with only the installroot's /usr and runtime libraries.
# /tmp is shared solely for the private KWin socket, fixture inputs and evidence.
set -euo pipefail
if (( $# < 2 )); then
    echo "Usage: $0 /absolute/installroot command [args...]" >&2
    exit 2
fi
install_root=$(realpath -- "$1")
shift
if [[ "$install_root" == / || ! -x "$install_root/usr/bin/mytthy" ]]; then
    echo "Expected a disposable root containing an installed mytthy RPM" >&2
    exit 2
fi
exec bwrap --die-with-parent --unshare-user --uid 0 --gid 0 \
    --bind "$install_root" / --dev /dev --proc /proc --bind /tmp /tmp -- "$@"
