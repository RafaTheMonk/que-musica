# pyinstaller empacotar/que-musica.spec
import sys
from pathlib import Path

RAIZ = Path(SPECPATH).parent
WINDOWS = sys.platform == "win32"
icone = str(RAIZ / "icone" / "que-musica.ico") if WINDOWS else None


def analisar(entrada):
    return Analysis(
        [str(entrada)],
        pathex=[str(RAIZ)],
        datas=[(str(RAIZ / "icone" / "que-musica.png"), "icone")],
        hiddenimports=["soundcard", "soundcard.mediafoundation"] if WINDOWS else [],
        excludes=["tkinter"],
    )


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
