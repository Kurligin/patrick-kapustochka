#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p .models
file=Qwen3.5-4B-Q4_K_M.gguf
if [ ! -f .models/$file ]; then
  curl -fL --retry 2 -C - "https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/main/$file" -o .models/$file.part
  echo "00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4  .models/$file.part" | shasum -a 256 -c -
  mv .models/$file.part .models/$file
fi
