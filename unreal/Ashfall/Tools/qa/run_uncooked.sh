#!/usr/bin/env bash
# The uncooked Ashfall game: the editor binary in -game mode on L_Ward, reading content from the project and shaders
# from the shared DDC. Arguments are passed through (the QA scripts add -athen-qa=DIR -windowed -ResX/-ResY), so this
# is the $ATHEN_EXE that ue_game.sh hands to a check script. It execs, so the window's _NET_WM_PID is this pid.
#   ATHEN_LOG   absolute log path (default: the engine's own Saved/Logs)
# Run it through ~/.local/state/ward-programme/unreal-slice/ue_game.sh (locks, memory caps, display :5), never bare.
set -u
UE_ROOT=${UE_ROOT:-/home/teknetik/Downloads/Linux_Unreal_Engine_5.9.0_preview-2}
PROJ_DIR=$(cd "$(dirname "$0")/../.." && pwd)
DDC=${ASHFALL_DDC:-/home/teknetik/.local/state/ward-programme/unreal-slice/ddc}
SHADER_WORKERS=${SHADER_WORKERS:-4}
cores=$(lscpu -p=core 2>/dev/null | grep -v '^#' | sort -u | wc -l); [ "${cores:-0}" -gt 0 ] || cores=$(nproc)
unused=$(( cores > SHADER_WORKERS ? cores - SHADER_WORKERS : 0 ))
LOGARG=(); [ -n "${ATHEN_LOG:-}" ] && LOGARG=("-abslog=$ATHEN_LOG")
# Sound goes to SDL3's dummy driver: the mixer runs (voices "play" and report IsPlaying) but nothing reaches the speakers
# of the person using the desktop. Set ATHEN_AUDIO=1 to hear it.
if [ "${ATHEN_AUDIO:-0}" != 1 ]; then export SDL_AUDIO_DRIVER=dummy SDL_AUDIODRIVER=dummy; fi
#   ATHEN_EXTRA_ARGS  extra engine arguments, space separated (e.g. "-dpcvars=r.Foo=0"), for experiments
read -r -a EXTRA <<< "${ATHEN_EXTRA_ARGS:-}"
exec env "UE-LocalDataCachePath=$DDC" "$UE_ROOT/Engine/Binaries/Linux/UnrealEditor" "$PROJ_DIR/Ashfall.uproject" /Game/Ashfall/Maps/L_Ward \
  -game -nosplash -unattended -stdout -FullStdOutLogOutput "-LocalDataCachePath=$DDC" "${LOGARG[@]}" \
  "-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=$unused,[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=$unused,[DevOptions.Shaders]:ShaderCompilerCoreCountThreshold=1000" \
  "${EXTRA[@]}" "$@"
