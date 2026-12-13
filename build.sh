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
cp src/translate_client.py src/settings.py src/range_translate.py "$work/pythonpath/"
cp idl/XLibreTranslate.idl "$work/XLibreTranslate.idl"
variant="${1:-standard}"
output="dist/LibreOffice-LibreTranslate.oxt"
if [[ "$variant" == "google" ]]; then
    output="${2:-dist/LibreOffice-LibreTranslate-GoogleCompat.oxt}"
    sed -i '/string libretranslate(/d; /string lt(/d' "$work/XLibreTranslate.idl"
    sed -i 's/XLibreTranslate/XGoogleAlias/g' "$work/XLibreTranslate.idl"
    mv "$work/XLibreTranslate.idl" "$work/XGoogleAlias.idl"
    sed -i 's/XLibreTranslate/XGoogleAlias/g; s/org.libretranslate.CalcAddIn/org.libretranslate.GoogleAlias/g' "$work/addin.py"
    sed -i 's/org.libretranslate.calc/org.libretranslate.googlealias/g; s/LibreTranslate for Calc/LibreTranslate Google alias/g' "$work/description.xml"
    sed -i '/options.py/d; /Addons.xcu/d; /Jobs.xcu/d' "$work/META-INF/manifest.xml"
    rm "$work/options.py" "$work/Addons.xcu" "$work/Jobs.xcu"
    python3 - "$work/CalcAddIn.xcu" <<'PYALIAS'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
s = p.read_text().replace("org.libretranslate.CalcAddIn", "org.libretranslate.GoogleAlias")
p.write_text(re.sub(r'    <node oor:name="(?:libretranslate|lt)".*?^    </node>\n', '', s, flags=re.S|re.M))
PYALIAS
elif [[ "$variant" == "standard" ]]; then
    bash build.sh google "$work/google-alias.oxt"
    sed -i '/string googletranslate(/d' "$work/XLibreTranslate.idl"
    python3 - "$work/CalcAddIn.xcu" <<'PYXML'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
p.write_text(re.sub(r'    <node oor:name="googletranslate".*?^    </node>\n', '', p.read_text(), flags=re.S|re.M))
PYXML
else
    exit 2
fi
idl_name=XLibreTranslate
[[ "$variant" != google ]] || idl_name=XGoogleAlias
if [[ -x "$SDK/bin/unoidl-write" ]]; then
    "$SDK/bin/unoidl-write" "$OFFICE/program/types.rdb" "$work/$idl_name.idl" "$work/types.rdb"
else
    "$SDK/bin/idlc" -I"$SDK/idl" -O"$work" "$work/$idl_name.idl"
    "$OFFICE/program/regmerge" "$work/types.rdb" /UCR "$work/$idl_name.urd"
    rm "$work/$idl_name.urd"
fi
rm "$work/$idl_name.idl"
python3 - "$work" "$output" <<'PY'
import pathlib, sys, zipfile
root = pathlib.Path(sys.argv[1])
with zipfile.ZipFile(sys.argv[2], "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(root.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(root))
PY
