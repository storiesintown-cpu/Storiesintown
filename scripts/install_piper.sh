#!/usr/bin/env bash
# Installs the Piper TTS binary + English voices into ~/piper (cached by Actions).
set -euo pipefail
DIR="$HOME/piper"; VOICES="$DIR/voices"
mkdir -p "$VOICES"
if [ ! -x "$DIR/piper/piper" ]; then
  curl -sL https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_linux_x86_64.tar.gz | tar -xz -C "$DIR"
fi
HF=https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US
for v in ryan/medium/en_US-ryan-medium joe/medium/en_US-joe-medium bryce/medium/en_US-bryce-medium amy/medium/en_US-amy-medium; do
  name=$(basename "$v")
  [ -f "$VOICES/$name.onnx" ] || curl -sL -o "$VOICES/$name.onnx" "$HF/$v.onnx"
  [ -f "$VOICES/$name.onnx.json" ] || curl -sL -o "$VOICES/$name.onnx.json" "$HF/$v.onnx.json"
done
echo "$DIR/piper" >> "${GITHUB_PATH:-/dev/null}"
echo "PIPER_VOICES_DIR=$VOICES" >> "${GITHUB_ENV:-/dev/null}"
