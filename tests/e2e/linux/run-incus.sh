#!/bin/sh
# Run the end-to-end scenario in an Incus container, as an ordinary user,
# and write the run record beside this script.
#
#   tests/e2e/linux/run-incus.sh INSTANCE
#
# INSTANCE has a snapshot named clean, holding python3 and the user
# tester (uid 1500). The container is restored to it before and after
# the run, and stopped at the end. Takes the container's network down
# from inside for the offline step; nothing on the host changes.
set -eu

instance=${1:?usage: run-incus.sh INSTANCE}
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../../.." && pwd)
steps="snapshot install-manager install-two switch rename-alias protection remove restore-offline uninstall compare"
record="$here/$(date +%Y-%m-%d--%H-%M-%S)--linux-scenario-run.md"
log=$(mktemp)
trap 'rm -f "$log"' EXIT

restore() {
    incus snapshot restore "$instance" clean
    incus start "$instance" 2>/dev/null || true
}

as_root() { incus exec "$instance" -- "$@"; }

restore
# Wait for the network, up to a minute.
for _ in $(seq 60); do
    as_root getent hosts github.com >/dev/null 2>&1 && break
    sleep 1
done

tar -C "$repo" --exclude=.git --exclude=__pycache__ --exclude=dist -cf - . |
    as_root sh -c 'mkdir -p /home/tester/src && tar -C /home/tester/src -xf - &&
                   chown -R tester:tester /home/tester/src'

uid=$(as_root id -u tester)
gid=$(as_root id -g tester)
started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
{
    echo "Instance: $instance, restored to snapshot 'clean'"
    echo "Image: $(as_root sh -c '. /etc/os-release; echo $PRETTY_NAME'), base image $(incus config get "$instance" volatile.base_image | cut -c1-12)"
    echo "Python: $(as_root python3 --version), user tester (uid $uid), not root"
    echo "Commit: $(git -C "$repo" rev-parse --short HEAD)$(git -C "$repo" diff --quiet HEAD -- || echo ', with uncommitted changes')"
} >"$log"

result=passed
for step in $steps; do
    if [ "$step" = restore-offline ]; then
        as_root ip link set eth0 down
    fi
    if ! incus exec "$instance" --user "$uid" --group "$gid" \
            --cwd /home/tester --env HOME=/home/tester -- \
            python3 src/tests/e2e_scenario.py "$step" >>"$log" 2>&1; then
        result=failed
        break
    fi
done
finished=$(date -u +%Y-%m-%dT%H:%M:%SZ)

restore
incus stop "$instance"

{
    echo "# Linux end-to-end scenario run"
    echo
    echo "Result: $result"
    echo
    echo "Started $started, finished $finished, in the Incus container $instance, restored to its clean snapshot before and after the run."
    echo
    echo '```text'
    cat "$log"
    echo '```'
} >"$record"

echo "$result: $record"
[ "$result" = passed ]
