#!/usr/bin/env bash
set -Eeuo pipefail

api_level="${1:-}"
case "$api_level" in
  26|35) ;;
  *) echo "Expected Android API level 26 or 35; received: $api_level" >&2; exit 2 ;;
esac

package_name="com.gokstech.workspacegoks.companion.debug"
apk_path="./apk/app-debug.apk"
screenshot_path="./workspacegoks-android-api${api_level}.png"

test -s "$apk_path" || { echo "Debug APK is missing or empty: $apk_path" >&2; exit 1; }

adb start-server
adb wait-for-device

# The emulator runner usually completes boot first, but Package Manager can
# become available a little later. Wait for both signals before installation.
boot_ready=0
for attempt in $(seq 1 90); do
  boot_state="$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
  package_state="$(adb shell service check package 2>/dev/null || true)"
  if [[ "$boot_state" == "1" ]] && grep -q "found" <<<"$package_state"; then
    boot_ready=1
    break
  fi
  sleep 2
done

if [[ "$boot_ready" != "1" ]]; then
  echo "Android boot or Package Manager did not become ready." >&2
  adb devices -l || true
  adb logcat -d -t 1000 || true
  exit 1
fi

# Package Manager can temporarily pause while Android finishes first-boot
# package and permission work. Allow the scan to settle, but let real APK
# installation attempts—not a single health-check response—decide readiness.
echo "Waiting briefly for Android first-boot package work to settle."
sleep 45
package_path="$(timeout 8s adb shell pm path android 2>/dev/null | tr -d '\r' || true)"
if grep -q "^package:" <<<"$package_path"; then
  echo "Android Package Manager is responding."
else
  echo "Android Package Manager is still busy; APK installation will retry with backoff."
fi

# Package Manager may briefly become unavailable during boot. Keep retrying
# with a bounded install timeout and enough recovery time for system services.
installed=0
for attempt in 1 2 3 4 5; do
  if timeout 90s adb install -r "$apk_path"; then
    installed=1
    break
  fi
  echo "APK installation attempt $attempt failed; reconnecting and allowing services to recover."
  adb reconnect device || true
  sleep 15
  timeout 45s adb wait-for-device || true
done

if [[ "$installed" != "1" ]]; then
  echo "APK installation failed after five attempts." >&2
  adb devices -l || true
  adb logcat -d -t 1500 || true
  exit 1
fi

# Launch the declared launcher activity directly. Monkey can fail to
# resolve launcher categories on a freshly booted API 35 emulator even when
# Package Manager has installed the APK correctly. Package scanning can also
# lag a few seconds behind a successful install on slow emulators, so retry
# the launch with backoff before declaring failure.
activity_name="${package_name}/com.gokstech.workspacegoks.companion.MainActivity"
adb shell am force-stop "$package_name" || true
launch_output=""
launched=0
for attempt in 1 2 3 4 5 6; do
  if launch_output="$(adb shell am start -W -n "$activity_name" 2>&1)"; then
    launched=1
    break
  fi
  echo "Launcher activity not resolvable yet (attempt $attempt); allowing Package Manager to settle."
  echo "$launch_output"
  sleep 10
done
if [[ "$launched" != "1" ]]; then
  echo "Could not start companion launcher activity:" >&2
  echo "$launch_output" >&2
  adb logcat -d -t 2500 || true
  exit 1
fi
echo "$launch_output"

app_pid=""
for attempt in $(seq 1 30); do
  app_pid="$(adb shell pidof "$package_name" 2>/dev/null | tr -d '\r' || true)"
  [[ -n "$app_pid" ]] && break
  sleep 1
done

if [[ -z "$app_pid" ]]; then
  echo "Companion app did not remain running after explicit activity launch." >&2
  adb logcat -d -t 2500 || true
  exit 1
fi

runtime_log="$(mktemp)"
adb logcat -d -t 2500 AndroidRuntime:E '*:S' > "$runtime_log"
if grep -q 'FATAL EXCEPTION' "$runtime_log"; then
  echo "A fatal Android runtime exception was detected:" >&2
  cat "$runtime_log" >&2
  exit 1
fi

adb exec-out screencap -p > "$screenshot_path"
test -s "$screenshot_path"
file "$screenshot_path"
echo "Android API $api_level install and launch smoke test passed (PID $app_pid)."
