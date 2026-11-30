#!/usr/bin/env bash
# Called only by the granted outer native scope; the scope owns the two locks.
set -euo pipefail
root=/home/teknetik/code/ao2
state=/home/teknetik/.local/state/ward-programme
here=$state/combined-20261130/native-v6
: "${RH_UNIT:?}" "${ATHEN_EXE:?}" "${ATHEN_OUT:?}" "${ATHEN_TEST_SCRIPT:?}"
[[ "$RH_UNIT" == ward-native-*.scope ]] && grep -Fq "/$RH_UNIT" /proc/self/cgroup || exit 94
[[ -x "$ATHEN_EXE" && -f "$ATHEN_TEST_SCRIPT" ]]
cd "$root"
mkdir -p "$ATHEN_OUT"
unset WAYLAND_DISPLAY ATHEN_POPULATION_TRIAL
export LIBGL_ALWAYS_SOFTWARE=true GALLIUM_DRIVER=llvmpipe __GLX_VENDOR_LIBRARY_NAME=mesa LP_NUM_THREADS=4
xvfb=$state/mule-workshop/software-display/usr/bin/Xvfb
"$xvfb" -displayfd 9 -screen 0 640x360x24 -nolisten tcp -noreset 9>"$ATHEN_OUT/display" >"$ATHEN_OUT/display.log" 2>&1 &
xpid=$!
finish() {
    python3 "$state/vehicle-delivery-20261128/cleanup_qa.py" "$ATHEN_EXE" "$ATHEN_OUT" || true
    kill "$xpid" 2>/dev/null || true
    wait "$xpid" 2>/dev/null || true
}
trap finish EXIT
for ((i=0;i<60;i++)); do
    [[ -s "$ATHEN_OUT/display" ]] && break
    kill -0 "$xpid" || exit 91
    sleep .1
done
read -r display < "$ATHEN_OUT/display"
[[ "$display" =~ ^[0-9]+$ ]]
export DISPLAY=:$display
glxinfo -B >"$ATHEN_OUT/renderer.txt"
rg -q 'renderer string: llvmpipe' "$ATHEN_OUT/renderer.txt"
export PATH="$here/bin:$PATH"
export ATHEN_QA_MUTE=1 ATHEN_CHECKPOINT_RECORD=0 ATHEN_CHECKPOINT_EVIDENCE="$ATHEN_OUT"
export ATHEN_TEXSTREAM_PROBE=1 ATHEN_TEXSTREAM_BUDGET=1024 ATHEN_QA_STARTUP_MIP_LIMIT=2
export MULE_CAPTURE=0 MULE_VIDEO=0 MULE_QA_SOFTWARE_INPUT=1
/home/teknetik/.local/share/mise/installs/uv/latest/.mise-bins/uv run --offline --with pillow --with python-xlib python "$here/driver.py" >"$ATHEN_OUT/console.log" 2>&1
