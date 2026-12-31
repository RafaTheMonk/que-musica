"""Junta em LICENCAS.txt os avisos e textos de licença do que vai no pacote.

Uso: python empacotar/licencas.py
"""

import re
import sys
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

AQUI = Path(__file__).parent
LGPL = {"pyside6-essentials", "shiboken6"}  # texto no fim do arquivo
AVISO = """Que Música: licenças dos componentes distribuídos
=================================================

O Que Música é distribuído sob a GPL versão 3 (arquivo LICENSE). Código-fonte:
  https://github.com/RafaTheMonk/que-musica

O algoritmo da impressão digital e o formato da assinatura vêm do SongRec, de marin-m, GPL versão 3:
  https://github.com/marin-m/SongRec

Qt e PySide6 (inclui shiboken6) são usados sob a LGPL versão 3. São bibliotecas separadas, na pasta
_internal, e podem ser trocadas por versão compatível. O texto está no fim deste arquivo. Código-fonte:
  https://download.qt.io/official_releases/qt/
  https://download.qt.io/official_releases/QtForPython/
"""
AVISO_WINDOWS = """
Programas separados, na pasta ferramentas:

FFmpeg, GPL versão 3, compilado por gyan.dev e distribuído pelo projeto imageio-ffmpeg. Código-fonte:
  https://ffmpeg.org/releases/
  https://www.gyan.dev/ffmpeg/builds/

yt-dlp, executável oficial, GPL versão 3 ou posterior (código próprio em domínio público, Unlicense).
Código-fonte:
  https://github.com/yt-dlp/yt-dlp
"""


def normal(nome):
    return re.sub(r"[-_.]+", "-", nome).lower()


def fecho(nomes):
    """Os pacotes pedidos e as dependências deles."""
    achados, fila = {}, list(nomes)
    while fila:
        nome = normal(fila.pop())
        if nome in achados:
            continue
        try:
            pacote = achados[nome] = distribution(nome)
        except PackageNotFoundError:
            continue  # dependência de outro sistema
        fila += [re.match(r"[\w.-]+", r)[0] for r in pacote.requires or [] if "extra ==" not in r]
    return achados


def main():
    linhas = (AQUI.parent / "requirements.txt").read_text(encoding="utf-8").splitlines()
    nomes = [re.match(r"[\w.-]+", linha)[0] for linha in linhas if re.match(r"\w", linha)]
    partes = [AVISO] + ([AVISO_WINDOWS] if sys.platform == "win32" else [])
    for nome, pacote in sorted(fecho(nomes).items()):
        dados = pacote.metadata
        partes.append(
            f"\n{'=' * 80}\n{dados['Name']} {pacote.version}\nhttps://pypi.org/project/{nome}/\n"
        )
        textos = 0
        for arquivo in pacote.files or []:
            if re.search(r"(licen[sc]e|copying|notice)", arquivo.name, re.I) and arquivo.suffix in (
                "", ".txt", ".md", ".rst",
            ):
                texto = arquivo.locate().read_text(encoding="utf-8", errors="replace")
                partes.append(f"\n--- {arquivo.name}\n{texto}")
                textos += 1
        proprio = AQUI / "licencas" / f"{nome}.txt"
        if proprio.exists():
            partes.append("\n" + proprio.read_text(encoding="utf-8"))
        elif not textos and nome not in LGPL:
            sys.exit(f"sem texto de licença: {nome}")
    python = next(
        (p for p in (Path(sys.base_prefix) / "LICENSE.txt",
                     *Path(sys.base_prefix).glob("lib/python3*/LICENSE.txt")) if p.exists()), None
    )
    if python is None:
        sys.exit("sem o texto de licença do Python")
    partes.append(f"\n{'=' * 80}\nPython {sys.version.split()[0]}\n\n"
                  + python.read_text(encoding="utf-8", errors="replace"))
    lgpl = (AQUI / "licencas" / "LGPL-3.0-only.txt").read_text(encoding="utf-8")
    partes.append(f"\n{'=' * 80}\nLGPL-3.0\n\n{lgpl}")
    (AQUI.parent / "LICENCAS.txt").write_text("".join(partes), encoding="utf-8")


main()
