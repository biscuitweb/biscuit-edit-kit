#!/usr/bin/env bash
# one-time setup: python packages, the selfie-segmentation model and two fonts (all free, open licences)
set -e
cd "$(dirname "$0")/engine"
pip install --quiet numpy opencv-contrib-python-headless ai-edge-litert playwright
python3 -m playwright install chromium
mkdir -p models fonts && cd /tmp
npm pack @mediapipe/selfie_segmentation >/dev/null && tar xzf mediapipe-selfie_segmentation-*.tgz
cp package/selfie_segmentation.tflite "$OLDPWD/models/"
for f in instrument-serif inter; do npm pack @fontsource/$f >/dev/null; mkdir -p fs-$f; tar xzf fontsource-$f-*.tgz -C fs-$f; done
cp fs-instrument-serif/package/files/instrument-serif-latin-400-*.woff2 "$OLDPWD/fonts/"
npm pack @fontsource-variable/inter >/dev/null && mkdir -p fsv && tar xzf fontsource-variable-inter-*.tgz -C fsv && cp fsv/package/files/inter-latin-wght-normal.woff2 "$OLDPWD/fonts/"
echo "ready"
