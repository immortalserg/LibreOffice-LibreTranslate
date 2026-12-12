#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
SDK="${LO_SDK:-/usr/lib/libreoffice/sdk}"
OFFICE="${LO_HOME:-/usr/lib/libreoffice}"
mkdir -p dist
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -R extension/. "$work/"
cp src/addin.py src/options.py "$work/"
mkdir -p "$work/pythonpath"
cp src/translate_client.py src/settings.py "$work/pythonpath/"
if [[ -x "$SDK/bin/unoidl-write" ]]; then
    "$SDK/bin/unoidl-write" "$OFFICE/program/types.rdb" idl/XLibreTranslate.idl "$work/types.rdb"
else
    "$SDK/bin/idlc" -I"$SDK/idl" -O"$work" idl/XLibreTranslate.idl
    "$OFFICE/program/regmerge" "$work/types.rdb" /UCR "$work/XLibreTranslate.urd"
    rm "$work/XLibreTranslate.urd"
fi
python3 - "$work" <<'PY'
import pathlib, sys, zipfile
root = pathlib.Path(sys.argv[1])
with zipfile.ZipFile("dist/LibreOffice-LibreTranslate.oxt", "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(root.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(root))
PY
