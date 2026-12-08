#!/usr/bin/env bash
# Build the production site and publish it to the gh-pages branch (GitHub Pages serves myfixman.co.uk from it).
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -I tools/build.py
rev=$(git rev-parse --short HEAD)
tmp=$(mktemp -d)
cp -r dist/. "$tmp/"
cd "$tmp"
git init -q -b gh-pages
git add -A
git commit -qm "Publish site (built from main $rev)"
git remote add origin https://github.com/myfixmanone-sketch/myfixman-site
git push -qf origin gh-pages
echo "published $rev"
