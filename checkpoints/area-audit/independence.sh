#!/bin/sh
set -eu
cd "$(dirname "$0")"
python -B -m unittest test_independence test_house_passage test_passage test_renewal
python -B locators.py >&2
output=$(mktemp)
trap 'unlink "$output"' EXIT
python -B independence.py > "$output"
echo "038c0ba06349e0ac7591a320e09d8dfb34bb939193d0f60a067cceacd63ae972  $output" | sha256sum --quiet -c
cat "$output"
