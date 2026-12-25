#!/bin/sh
# Source hash unchanged and no extra files (engine directories and Python caches ignored).
echo "723d1e2c250a35c36fd440c612ec100deb688412bbd4b93fca1ffd53b4c98e95  paging.py" | shasum -a 256 -c - || exit 1
extra=$(find . -type f ! -path "./.*" ! -path "*/__pycache__/*" ! -name paging.py)
[ -z "$extra" ] || { echo "unexpected files: $extra"; exit 1; }
