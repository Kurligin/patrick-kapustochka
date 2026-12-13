#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p .models/qwen
base=https://huggingface.co/mlx-community/Qwen3-1.7B-4bit
for f in config.json tokenizer.json tokenizer_config.json special_tokens_map.json model.safetensors.index.json model.safetensors; do
  [ -s .models/qwen/"$f" ] && continue
  curl -fsSL --retry 1 "$base/resolve/main/$f" -o .models/qwen/"$f".part
  mv .models/qwen/"$f"{.part,}
done
