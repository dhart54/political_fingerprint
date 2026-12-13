#!/bin/sh
# From an offline, dependency-installed checkout. No live API or original card data.
set -eu
cd "$(dirname "$0")/../../frontend"
test -x node_modules/.bin/next
work=$(mktemp -d)
mkdir -p "$work/app" "$work/tests" "$work/lib"
cp app/page.js app/layout.js app/globals.css "$work/app/"
cp package.json jsconfig.json postcss.config.mjs next.config.mjs "$work/"
case "${1:-roles}" in
  roles) journey=role-journey.mjs; cp tests/role-fixtures.mjs "$work/tests/" ;;
  areas|cold)
    journey=area-journey.mjs
    if [ "$1" = cold ]; then journey=cold.mjs; fi
    cp tests/area-controls.mjs "$work/tests/" ;;
  *) exit 2 ;;
esac
cp "tests/$journey" "$work/tests/"
cp -R components "$work/"
for file in lib/*.mjs lib/*.js; do
  case "$file" in *.test.mjs|*.test.js) continue ;; esac
  cp "$file" "$work/lib/"
done
printf '{}\n' > "$work/lib/recordCardContent.json"
ln -s "$(cd node_modules && pwd -P)" "$work/node_modules"
cd "$work"
export NEXT_TELEMETRY_DISABLED=1 NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:3198
node_modules/.bin/next dev --hostname 127.0.0.1 --port 3197 >next.log 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true; wait "$server" || true' EXIT
count=0
until grep -q 'Ready in' next.log; do
  count=$((count+1))
  if ! kill -0 "$server" 2>/dev/null || [ "$count" -ge 60 ]; then
    cat next.log
    exit 1
  fi
  sleep 1
done
node "tests/$journey"
