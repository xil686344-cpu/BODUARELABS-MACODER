#!/bin/sh
set -e
cd "$(dirname "$0")"
DST="app/src/main/assets/www"
mkdir -p "$DST"
cp ../../mobile/index.html "$DST"/
echo "mobile copied to $DST"
