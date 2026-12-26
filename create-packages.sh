#!/bin/bash
# Build the complete Linux distribution locally; preserve previous package directory.
set -euo pipefail
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PACKAGES_DIR="$PROJECT_DIR/packages"
cd "$PROJECT_DIR"
if [[ -L "$PACKAGES_DIR" || ( -e "$PACKAGES_DIR" && ! -d "$PACKAGES_DIR" ) ]]; then
    printf 'Refusing to replace nonregular packages directory: %s\n' "$PACKAGES_DIR" >&2
    exit 1
fi

# A failed build must not destroy previously assembled packages.
python3 build.py all
stage="$(mktemp -d -- "$PROJECT_DIR/.packages-stage.XXXXXX")"
backup=''
cleanup() {
    local status=$?
    if (( status != 0 )) && [[ -n "$backup" && -d "$backup/packages" && ! -e "$PACKAGES_DIR" ]]; then
        mv -T -- "$backup/packages" "$PACKAGES_DIR" || printf 'Restore prior packages manually from %s\n' "$backup" >&2
    fi
    if [[ -d "$stage" ]]; then rm -rf -- "$stage"; fi
    if (( status != 0 )) && [[ -n "$backup" ]]; then printf 'Review backup: %s\n' "$backup" >&2; fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
for filename in AutoTyper AutoTyper-Linux-Portable.zip auto-typer_1.0.0_all.deb; do
    [[ -s "installers/$filename" ]] || { printf 'Missing build artifact: %s\n' "$filename" >&2; exit 1; }
    cp -p -- "installers/$filename" "$stage/$filename"
done
if [[ -L "$PACKAGES_DIR" || ( -e "$PACKAGES_DIR" && ! -d "$PACKAGES_DIR" ) ]]; then
    printf 'Refusing to replace changed packages target: %s\n' "$PACKAGES_DIR" >&2
    exit 1
fi
if [[ -d "$PACKAGES_DIR" ]]; then
    backup="$(mktemp -d -- "$PROJECT_DIR/.packages-backup.XXXXXX")"
    mv -T -- "$PACKAGES_DIR" "$backup/packages"
    printf 'Prior packages retained: %s/packages\n' "$backup"
fi
mv -T -- "$stage" "$PACKAGES_DIR"
printf 'Build artifacts assembled in %s\n' "$PACKAGES_DIR"
ls -la -- "$PACKAGES_DIR"
