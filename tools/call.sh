#!/bin/bash
# Panggil DeepSeek lewat helper ThirtyStore, simpan balasan mentah,
# ekstrak kode ke file, dan catat usage token.
# Pakai: call.sh <nama> <file_prompt> <max_tokens> <target_file | --multi>
set -e
NAME="$1"; PROMPT="$2"; MAXTOK="$3"; TARGET="$4"
PROJ="$HOME/workspace/kasir-stok"
RAW="/tmp/ds_${NAME}.txt"
python3 "$HOME/workspace/custom-connectors/custom.thirtystore/bin/chat.py" \
  --message "$(cat "$PROMPT")" --max-tokens "$MAXTOK" > "$RAW" 2>&1
USAGE=$(grep -o '{"usage".*}' "$RAW" | tail -1 || true)
echo "- $NAME: $USAGE" >> "$PROJ/DEEPSEEK-USAGE.md"
if [ "$TARGET" = "--multi" ]; then
  python3 "$PROJ/tools/extract.py" "$RAW" --multi
else
  python3 "$PROJ/tools/extract.py" "$RAW" "$TARGET"
fi
