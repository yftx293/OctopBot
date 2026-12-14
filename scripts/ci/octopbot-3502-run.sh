#!/usr/bin/env bash
set -euo pipefail

diag="$RUNNER_TEMP/drawer-validation"
mkdir -p "$diag"
python3 scripts/ci/octopbot-3502-fixture.py >"$diag/fixture.log" 2>&1 &
fixture=$!
pnpm exec expo start --localhost --port 8081 >"$diag/metro.log" 2>&1 &
metro=$!
cleanup() {
  adb logcat -d -t 1500 >"$diag/logcat.log" 2>&1 || true
  kill "$fixture" "$metro" 2>/dev/null || true
}
trap cleanup EXIT
for url in http://127.0.0.1:4113/api/health http://127.0.0.1:8081/status; do
  curl -fsS --retry 20 --retry-all-errors --retry-delay 3 "$url"
done
adb install -g android/app/build/outputs/apk/debug/app-debug.apk
adb reverse tcp:8081 tcp:8081
adb reverse tcp:4113 tcp:4113
adb shell am start -W -a android.intent.action.VIEW \
  -d "'octopbot://dev-session?url=http%3A%2F%2F127.0.0.1%3A4113&token=drawer-test-only'" \
  com.tencent.octopbot
# Wait until the app's home has finished loading, then stop only the stock
# launcher process in this disposable emulator. Its background ANR dialog
# covered the loaded Octop screen in the previous CI run.
for attempt in $(seq 1 50); do
  if grep -Fq 'GET /api/agents/main/threads?' "$diag/fixture.log"; then
    break
  fi
  sleep 3
done
grep -Fq 'GET /api/agents/main/threads?' "$diag/fixture.log"
adb shell am force-stop com.google.android.apps.nexuslauncher
MAESTRO_CLI_NO_ANALYTICS=1 maestro test --debug-output "$diag/maestro-debug" --test-output-dir "$diag/maestro" --flatten-debug-output \
  --format junit --output "$diag/drawer-junit.xml" .maestro/octopbot-3502-fixture.yaml
