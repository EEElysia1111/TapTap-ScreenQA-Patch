#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="${1:-TapTap}"

if [ ! -d "$TARGET" ]; then
  echo "Usage: $0 /path/to/TapTap"
  echo "Clone first: git clone --depth 1 --branch 1.6.2 https://github.com/KieronQuinn/TapTap.git"
  exit 1
fi

# Each patch changes one Kotlin source or the app manifest. Preserve that file's
# line endings even when this checkout and the upstream checkout differ.
patch_set() {
  local file header relative first
  for file in "$ROOT"/patches/*.patch; do
    IFS= read -r header < "$file" || return 1
    relative="${header#--- a/}"
    relative="${relative%$'\r'}"
    if [[ ( "$relative" != app/src/*.kt && "$relative" != app/src/main/AndroidManifest.xml ) ||
          "$relative" == *".."* || ! -f "$TARGET/$relative" ]]; then
      echo "Missing TapTap 1.6.2 source: $relative" >&2
      return 1
    fi
    IFS= read -r first < "$TARGET/$relative" || return 1
    if [[ "$first" == *$'\r' ]]; then
      sed $'s/\r*$/\r/' "$file"
    else
      sed $'s/\r$//' "$file"
    fi || return 1
  done
}

# Validate the complete input before writing any files, including when a later
# patch conflicts with local edits or the set was already applied.
# Preserve the final CRLF across Bash command substitution on Windows.
bundle="$(patch_set && printf .)"
bundle="${bundle%.}"
if command -v git >/dev/null 2>&1; then
  printf '%s' "$bundle" | git -C "$TARGET" apply --check -
  printf '%s' "$bundle" | git -C "$TARGET" apply -
else
  printf '%s' "$bundle" | patch -p1 --binary --batch --forward --dry-run -d "$TARGET"
  printf '%s' "$bundle" | patch -p1 --binary --batch --forward -d "$TARGET"
fi

echo "Done. Build with: cd $TARGET && ./gradlew :app:assembleRelease"
