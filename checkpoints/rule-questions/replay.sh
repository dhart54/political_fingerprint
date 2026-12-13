#!/bin/sh
set -eu
cd "$(dirname "$0")"
INDEX_DIR=$(mktemp -d)
export INDEX_DIR
base64 -d ../bootstrap/amendment-index-public.zip.base64 > "$INDEX_DIR/bootstrap.zip"
echo "cefcbed38df5351bd87529724cb729a7b8f4ba5452e54b431b69b14bd8faeb7e  $INDEX_DIR/bootstrap.zip" | sha256sum --quiet -c
python -B -m zipfile -e "$INDEX_DIR/bootstrap.zip" "$INDEX_DIR"
(cd "$INDEX_DIR" && sha256sum --quiet -c SHA256SUMS && python -B -m unittest test_index.Snapshot && python -B amendment_index.py out --snapshot-only >/dev/null)
python -B -m unittest test_triage
python -B triage.py "$INDEX_DIR"
if [ "${1:-}" = four ]; then
    python -B -m unittest test_four
    python -B four.py "$INDEX_DIR" --check
    python -B four.py "$INDEX_DIR"
fi
