#!/bin/sh
# Rebuilds every model from its Blender script. Needs Python 3.13 with: pip install bpy numpy scipy scikit-image pillow
set -e
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
for f in train crew props nature; do $PY tools/blender/$f.py; done
node tools/wrap.mjs
