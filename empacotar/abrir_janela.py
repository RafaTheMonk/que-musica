"""Entrada do executável que abre a janela."""

import sys

import sistema

sistema.preparar_pacote()
if sys.stderr is None:  # sem console no Windows, qualquer escrita derrubaria o programa
    sistema.DADOS.mkdir(parents=True, exist_ok=True)
    sys.stdout = sys.stderr = open(
        sistema.DADOS / "erros.log", "w", encoding="utf-8", buffering=1
    )

import janela  # noqa: E402

sys.exit(janela.abrir())
