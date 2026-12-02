#!/usr/bin/env bash
# Expo only writes expo-env.d.ts and the typed-route declarations while its dev server
# runs. Start it just long enough for them to appear (needed on fresh clones and in CI).
set -euo pipefail
cd "$(dirname "$0")/.."

have_types() { [[ -f expo-env.d.ts && -f .expo/types/router.d.ts ]]; }
have_types && exit 0

log=$(mktemp)
CI=1 setsid npx expo start --port 8099 >"$log" 2>&1 &
pid=$!
trap 'kill -- -"$pid" 2>/dev/null || true; rm -f "$log"' EXIT

for _ in $(seq 1 120); do
  if have_types; then
    echo "Expo types generated."
    exit 0
  fi
  sleep 0.5
done
echo "Timed out waiting for Expo to generate types. Dev server log:" >&2
cat "$log" >&2
exit 1
