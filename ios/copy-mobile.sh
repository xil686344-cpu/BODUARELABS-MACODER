#!/bin/sh
set -e
cd "$(dirname "$0")"
mkdir -p www
cp ../mobile/index.html www/ 2>/dev/null || cp ../../mobile/index.html www/ || true
echo "ios/www pronta"
