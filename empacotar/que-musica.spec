# pyinstaller empacotar/que-musica.spec
import sys
from pathlib import Path

RAIZ = Path(SPECPATH).parent
WINDOWS = sys.platform == "win32"
# Bibliotecas que precisam ser as da distribuição, conforme a lista do AppImage. A do pacote é
# mais antiga e não entende a configuração de fontes de um sistema atual.
# https://github.com/AppImageCommunity/pkg2appimage/blob/master/excludelist
DO_SISTEMA = (
    "libfontconfig.so", "libfreetype.so", "libharfbuzz.so", "libexpat.so",
    "libstdc++.so", "libgcc_s.so", "libz.so",
)
icone = str(RAIZ / "icone" / "que-musica.ico") if WINDOWS else None


def analisar(entrada):
    analise = Analysis(
        [str(entrada)],
        pathex=[str(RAIZ)],
        datas=[(str(RAIZ / "icone" / "que-musica.png"), "icone")],
        hiddenimports=["soundcard", "soundcard.mediafoundation"] if WINDOWS else [],
        excludes=["tkinter"],
    )
    if not WINDOWS:
        analise.binaries = [b for b in analise.binaries if not b[0].startswith(DO_SISTEMA)]
    return analise


def executavel(analise, nome, console):
    return EXE(
        PYZ(analise.pure), analise.scripts, exclude_binaries=True,
        name=nome, console=console, icon=icone, upx=False,
    )


comando = analisar(RAIZ / "que-musica")
partes = [executavel(comando, "que-musica", True), comando.binaries, comando.datas]
if WINDOWS:  # sem console, para o atalho não abrir uma janela preta junto
    janela = analisar(RAIZ / "empacotar" / "abrir_janela.py")
    partes += [executavel(janela, "QueMusicaJanela", False), janela.binaries, janela.datas]
COLLECT(*partes, name="QueMusica", upx=False)
