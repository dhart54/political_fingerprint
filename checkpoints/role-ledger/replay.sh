#!/bin/sh
set -eu
cd "$(dirname "$0")"
export LC_ALL=C
for dir in . ../roles ../hr4665 ../stage-verifier; do
    (cd "$dir" && sha256sum --quiet -c SHA256SUMS)
done
work=$(mktemp -d)
base64 -d ../bootstrap/amendment-index-public.zip.base64 > "$work/index.zip"
echo "cefcbed38df5351bd87529724cb729a7b8f4ba5452e54b431b69b14bd8faeb7e  $work/index.zip" | sha256sum -c
python -B -m zipfile -e "$work/index.zip" "$work/cold"
(cd "$work/cold" && sha256sum --quiet -c SHA256SUMS && python -B -m unittest test_index.Snapshot && python -B amendment_index.py out --snapshot-only)
export QUEUE="$work/cold/out/next.ndjson"
(cd ../roles && python -B -m unittest test_audit.Snapshot)
python -B -m unittest test_ledger
python -B ledger.py "$work/cold/out" "$work/results"
for f in joined.ndjson masks.json summary.json controls.ndjson; do
    cmp "$f" "$work/results/$f"
done
