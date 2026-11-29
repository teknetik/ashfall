#!/usr/bin/env bash
# Runs only inside the granted build scope/timeout; image prep and Blender are sequential.
set -euo pipefail
TASK=/home/teknetik/code/ao2/art/karaveen_road_hauler_20261129
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
uv run --offline --with pillow --with numpy python "$TASK/source/make_textures_r2.py"
exec /usr/bin/blender --background --factory-startup --threads 4 --python "$TASK/source/build_batch.py"
