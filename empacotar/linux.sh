#!/usr/bin/env bash
# Monta o AppImage em saida/. Uso: empacotar/linux.sh [versão]
set -euo pipefail
versao=${1:-0.0.0}
ferramentas=${TMPDIR:-/tmp}/que-musica-appimage

baixar() {
    curl -fsSL -o "$ferramentas/$1" "$2"
    echo "$3  $ferramentas/$1" | sha256sum --check --quiet
}

pip install -r requirements.txt pyinstaller==6.22.3
python empacotar/licencas.py
pyinstaller --noconfirm empacotar/que-musica.spec

app=dist/QueMusica.AppDir
rm -rf "$app"
mv dist/QueMusica "$app"
cp LICENSE LICENCAS.txt empacotar/que-musica.desktop "$app"
cp icone/que-musica.png "$app"
cat > "$app/AppRun" <<'FIM'
#!/bin/sh
# Sem argumento abre a janela. Com argumento, é o comando do terminal.
[ $# -eq 0 ] && set -- --janela
exec "$(dirname "$(readlink -f "$0")")/que-musica" "$@"
FIM
chmod +x "$app/AppRun"

mkdir -p saida "$ferramentas"
baixar appimagetool https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage \
    ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0
baixar runtime https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64 \
    2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d
chmod +x "$ferramentas/appimagetool"
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$ferramentas/appimagetool" \
    --runtime-file "$ferramentas/runtime" "$app" "saida/QueMusica-$versao-linux-x86_64.AppImage"
rm -rf "$ferramentas"
ls -l saida
