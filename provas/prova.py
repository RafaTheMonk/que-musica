"""Prova do programa instalado: reconhece um arquivo e um link, e abre a janela.

Consulta o catálogo de verdade, umas quatro vezes. O modo de ouvir fica de fora, porque as
máquinas do GitHub não têm placa de som.

Uso: python provas/prova.py COMANDO [EXECUTÁVEL DA JANELA]
"""

import functools
import http.server
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MUSICA = "local-forecast.ogg"
comando, janela = sys.argv[1], sys.argv[2:] or [sys.argv[1], "--janela"]


def rodar(*argumentos):
    saida = subprocess.run(
        [comando, *argumentos], capture_output=True, text=True, encoding="utf-8", timeout=120
    )
    print(f"$ que-musica {' '.join(argumentos)}  -> {saida.returncode}\n{saida.stdout}{saida.stderr}")
    return saida


def conferir(nome, *argumentos):
    for espera in (20, 0):
        saida = rodar(*argumentos)
        if saida.returncode == 0 and "Local Forecast" in saida.stdout:
            print(f"OK: {nome}\n")
            return
        time.sleep(espera)
    sys.exit(f"FALHOU: {nome}")


conferir("arquivo", str(AQUI / MUSICA))

servir = functools.partial(http.server.SimpleHTTPRequestHandler, directory=AQUI)
servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), servir)
threading.Thread(target=servidor.serve_forever, daemon=True).start()
conferir("link", f"http://127.0.0.1:{servidor.server_port}/{MUSICA}")
servidor.shutdown()

conferir("histórico", "-H")

aberta = subprocess.Popen(janela, env={**os.environ, "QT_LOGGING_RULES": "*.debug=false"})
time.sleep(8)
if aberta.poll() is not None:
    sys.exit(f"FALHOU: a janela fechou sozinha com código {aberta.returncode}")
if sys.platform == "win32":
    import ctypes

    if not ctypes.windll.user32.FindWindowW(None, "Que Música"):
        sys.exit("FALHOU: a janela não apareceu")
aberta.kill()
print("OK: janela")
