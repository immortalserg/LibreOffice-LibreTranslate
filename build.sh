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
cp idl/XLibreTranslate.idl "$work/XLibreTranslate.idl"
variant="${1:-standard}"
output="dist/LibreOffice-LibreTranslate.oxt"
if [[ "$variant" == "google" ]]; then
    output="dist/LibreOffice-LibreTranslate-GoogleCompat.oxt"
elif [[ "$variant" == "standard" ]]; then
    sed -i '/string googletranslate(/d' "$work/XLibreTranslate.idl"
    python3 - "$work/CalcAddIn.xcu" <<'PYXML'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
p.write_text(re.sub(r'    <node oor:name="googletranslate".*?^    </node>\n', '', p.read_text(), flags=re.S|re.M))
PYXML
else
    exit 2
fi
if [[ -x "$SDK/bin/unoidl-write" ]]; then
    "$SDK/bin/unoidl-write" "$OFFICE/program/types.rdb" "$work/XLibreTranslate.idl" "$work/types.rdb"
else
    "$SDK/bin/idlc" -I"$SDK/idl" -O"$work" "$work/XLibreTranslate.idl"
    "$OFFICE/program/regmerge" "$work/types.rdb" /UCR "$work/XLibreTranslate.urd"
    rm "$work/XLibreTranslate.urd"
fi
rm "$work/XLibreTranslate.idl"
python3 - "$work" "$output" <<'PY'
import pathlib, sys, zipfile
root = pathlib.Path(sys.argv[1])
with zipfile.ZipFile(sys.argv[2], "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(root.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(root))
PY
