#!/usr/bin/env bash
# Põe o Que Música no menu e no terminal, apontando para esta pasta.
set -euo pipefail
pasta=$(cd "$(dirname "$0")" && pwd)
dados=${XDG_DATA_HOME:-$HOME/.local/share}

mkdir -p ~/.local/bin "$dados/applications" "$dados/icons/hicolor/256x256/apps"
ln -sf "$pasta/que-musica" ~/.local/bin/que-musica
cp "$pasta/icone/que-musica.png" "$dados/icons/hicolor/256x256/apps/que-musica.png"
sed "s|^Exec=que-musica|Exec=\"$pasta/que-musica\"|" "$pasta/empacotar/que-musica.desktop" \
    > "$dados/applications/que-musica.desktop"

for programa in python3 ffmpeg yt-dlp parec pactl; do
    command -v "$programa" > /dev/null || echo "Falta instalar: $programa"
done
python3 -c "import numpy, PySide6.QtWidgets" || echo "Falta instalar: numpy e PySide6"
echo "Pronto. Abra pelo menu ou rode que-musica."
