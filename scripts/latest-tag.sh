#!/usr/bin/env bash
# Print the tag of Mozilla's newest stable Firefox for Android release.
# Desktop-only releases (FIREFOX_162_0_3_RELEASE) are ignored.
# Betas (162_0b1) and ESR (140_1_0esr) tags are skipped.
set -euo pipefail
git ls-remote --tags https://github.com/mozilla-firefox/firefox 'FIREFOX-ANDROID_*_RELEASE' |
  sed -nE 's#^[0-9a-f]+\srefs/tags/(FIREFOX-ANDROID_([0-9]+(_[0-9]+){1,3})_RELEASE)$#\2 \1#p' |
  tr -s ' ' | awk '{v=$1; gsub("_",".",v); print v, $2}' | sort -k1,1V -k2,2 | tail -1 | cut -d' ' -f2
