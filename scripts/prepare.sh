#!/usr/bin/env bash
# Apply the patches and this app's own identity to a Firefox checkout.
# Usage: scripts/prepare.sh path/to/firefox
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="$(cd "$1" && pwd)"
# shellcheck source=../config.env
source "$ROOT/config.env"

for patch in "$ROOT"/patches/*.patch; do
  echo "Applying $(basename "$patch")"
  git -C "$SRC" apply --verbose "$patch" || {
    echo "::error::$(basename "$patch") no longer applies to this Firefox version"
    exit 1
  }
done

cp -r "$ROOT/branding/res/." "$SRC/mobile/android/fenix/app/src/release/res/"
rm -f "$SRC/mobile/android/fenix/.adjust_token"

python3 - "$SRC/mobile/android/fenix/app" "$APP_NAME" "$APP_ID" <<'PY'
import pathlib, re, sys

app, name, app_id = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
base, suffix = app_id.rsplit(".", 1)


def edit(path, *changes):
    text = path.read_text()
    for pattern, new, count in changes:
        text, n = re.subn(pattern, lambda m: new, text)
        if n != count:
            sys.exit(f"::error::{path.name}: expected {count} of {pattern!r}, found {n}")
    path.write_text(text)


gradle = app / "build.gradle"
edit(
    gradle,
    (r'applicationId "org\.mozilla"', f'applicationId "{base}"', 1),
    (r'applicationIdSuffix "\.firefox"', f'applicationIdSuffix ".{suffix}"', 1),
    (r'deepLinkSchemeValue = "fenix"', f'deepLinkSchemeValue = "{suffix}"', 1),
    # Builds of a modified browser should not report into Mozilla's data.
    (r"'CRASH_REPORTING', 'true'", "'CRASH_REPORTING', 'false'", 1),
    (r"'TELEMETRY', 'true'", "'TELEMETRY', 'false'", 1),
)
release = app / "src/release"
# Sharing Firefox's user ID would stop this app installing next to Firefox.
edit(
    release / "AndroidManifest.xml",
    (r'\s*android:sharedUserId="\$\{sharedUserId\}"', "", 1),
    (r'\s*android:sharedUserMaxSdkVersion="32"', "", 1),
)
edit(release / "res/values/static_strings.xml", (r">Firefox</string>", f">{name}</string>", 1))
shortcuts = release / "res/xml/shortcuts.xml"
text = shortcuts.read_text()
assert 'targetPackage="org.mozilla.firefox"' in text
shortcuts.write_text(text.replace('targetPackage="org.mozilla.firefox"', f'targetPackage="{app_id}"'))
print(f"Prepared {name} ({app_id})")
PY
