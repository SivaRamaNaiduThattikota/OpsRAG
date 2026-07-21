#!/usr/bin/env bash
# Regenerate the encrypted build-log.html from the plaintext master build-log.src.html.
# Usage:  ./encrypt-build-log.sh 'your-password'
#   (or)  STATICRYPT_PASSWORD='your-password' ./encrypt-build-log.sh
#
# The plaintext master (build-log.src.html) is gitignored and never committed.
# Only the encrypted build-log.html is pushed. The salt lives in .staticrypt.json
# so the encrypted output stays stable across regenerations.
set -euo pipefail
cd "$(dirname "$0")"

PW="${1:-${STATICRYPT_PASSWORD:-}}"
if [ -z "$PW" ]; then
  echo "error: pass the password as arg 1 or set STATICRYPT_PASSWORD" >&2
  exit 1
fi

SALT="$(node -e "console.log(require('./.staticrypt.json').salt)")"
TMPDIR="._enc_tmp"
rm -rf "$TMPDIR"

# staticrypt keeps the input filename in the output dir, so encrypt into a temp
# dir then move the result into place — never write plaintext under build-log.html.
npx --yes staticrypt build-log.src.html -s "$SALT" --short -p "$PW" -d "$TMPDIR" >/dev/null

mv "$TMPDIR/build-log.src.html" build-log.html
rm -rf "$TMPDIR"
echo "regenerated build-log.html (encrypted) from build-log.src.html"
