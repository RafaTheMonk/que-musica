"""Captura do som, consulta ao catálogo e varredura de vídeos."""

import json
import os
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

import numpy as np

from impressao import TAXA, assinatura

SERVICO = "https://amp.shazam.com/discovery/v5/pt/BR/android/-/tag"
AGENTE = "QueMusica/1.0"
DADOS = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "que-musica"
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "que-musica"
HISTORICO = DADOS / "historico.jsonl"

TRECHO = 12  # segundos de cada consulta
TENTATIVAS_AO_VIVO = (4, 8, 12, 16, 20)
MAX_CONSULTAS = 30
MINUTO = 60
PAUSA = 1.5  # entre consultas, para não ser bloqueado por excesso


class Erro(Exception):
    """Falha com mensagem pronta para mostrar."""


# ---------------------------------------------------------------- catálogo

def consultar(amostras):
    """Música do trecho (dict) ou None quando o catálogo não conhece."""
    uri = assinatura(amostras)
    if uri is None:
        return None
    agora = int(time.time() * 1000)
    pedido = {
        # Local e fuso genéricos: o serviço exige os campos, mas não precisa dos reais.
        "geolocation": {"altitude": 0, "latitude": 0, "longitude": 0},
        "signature": {
            "samplems": int(len(amostras) / TAXA * 1000),
            "timestamp": agora,
            "uri": uri,
        },
        "timestamp": agora,
        "timezone": "America/Sao_Paulo",
    }
    opcoes = (
        "sync=true&webv3=true&sampling=true&connected=&shazamapiversion=v3"
        "&sharehub=true&video=v3"
    )
    requisicao = urllib.request.Request(
        f"{SERVICO}/{str(uuid.uuid4()).upper()}/{uuid.uuid4()}?{opcoes}",
        data=json.dumps(pedido).encode(),
        headers={
            "Content-Type": "application/json",
            "Content-Language": "pt_BR",
            "User-Agent": AGENTE,
        },
    )
    try:
        with urllib.request.urlopen(requisicao, timeout=20) as resposta:
            dados = json.load(resposta)
    except urllib.error.HTTPError as erro:
        if erro.code == 429:
            raise Erro("O Shazam limitou as consultas. Espere alguns minutos.") from erro
        raise Erro(f"O Shazam respondeu com erro {erro.code}.") from erro
    except (urllib.error.URLError, TimeoutError) as erro:
        raise Erro("Sem conexão com o Shazam. Confira a internet.") from erro
    except json.JSONDecodeError as erro:
        raise Erro("O Shazam mudou o formato da resposta.") from erro
    return ler_resposta(dados)


def ler_resposta(dados):
    faixa = dados.get("track")
    if not faixa:
        return None
    detalhes = {}
    for secao in faixa.get("sections", []):
        for item in secao.get("metadata", []):
            detalhes[item.get("title", "").lower()] = item.get("text", "")
    titulo, artista = faixa.get("title", ""), faixa.get("subtitle", "")
    busca = urllib.parse.quote_plus(f"{artista} {titulo}")
    return {
        "id": faixa.get("key", ""),
        "titulo": titulo,
        "artista": artista,
        "album": detalhes.get("álbum") or detalhes.get("album", ""),
        "ano": detalhes.get("lançamento") or detalhes.get("released", ""),
        "capa": faixa.get("images", {}).get("coverart", ""),
        "shazam": faixa.get("url", ""),
        "youtube": f"https://www.youtube.com/results?search_query={busca}",
        "spotify": "https://open.spotify.com/search/" + urllib.parse.quote(f"{artista} {titulo}"),
    }


# ---------------------------------------------------------------- som ao vivo

def saida_em_uso():
    """Monitor da saída que está tocando, ou o da saída padrão."""
    ambiente = {**os.environ, "LC_ALL": "C"}
    try:
        lista = subprocess.run(
            ["pactl", "list", "short", "sinks"],
            capture_output=True, text=True, env=ambiente, timeout=5,
        ).stdout
        padrao = subprocess.run(
            ["pactl", "get-default-sink"],
            capture_output=True, text=True, env=ambiente, timeout=5,
        ).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return "@DEFAULT_MONITOR@"
    tocando = [c[1] for c in (l.split("\t") for l in lista.splitlines()) if c[-1] == "RUNNING"]
    if tocando and padrao not in tocando:
        return tocando[0] + ".monitor"
    return "@DEFAULT_MONITOR@"


def ouvir(microfone=False, avisar=lambda texto: None, parar=lambda: False):
    """Ouve o som do computador até reconhecer. None se não achar."""
    fonte = "@DEFAULT_SOURCE@" if microfone else saida_em_uso()
    comando = [
        "parec", "-d", fonte, "--raw", "--format=s16le", f"--rate={TAXA}",
        "--channels=1", "--latency-msec=100", "--client-name=Que Música",
    ]
    try:
        gravador = subprocess.Popen(comando, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except FileNotFoundError as erro:
        raise Erro("Falta o comando parec (pacote libpulse).") from erro
    som, mudo = bytearray(), True
    try:
        for segundos in TENTATIVAS_AO_VIVO:
            avisar(f"Ouvindo... {segundos} s")
            while len(som) < segundos * TAXA * 2:
                if parar():
                    return None
                pedaco = gravador.stdout.read(TAXA // 5 * 2)
                if not pedaco:
                    raise Erro("A captura de som parou. Confira a saída de áudio.")
                som += pedaco
            amostras = np.frombuffer(bytes(som), np.int16)[-TRECHO * TAXA :]
            if np.abs(amostras.astype(np.int32)).max() < 30:
                continue
            mudo = False
            musica = consultar(amostras)
            if musica:
                return musica
    finally:
        gravador.kill()
        gravador.wait()
    if mudo:
        origem = "no microfone" if microfone else "no computador"
        raise Erro(f"Não chegou som nenhum {origem}. Deixe o vídeo tocando e tente de novo.")
    return None


# ---------------------------------------------------------------- arquivo e link

def eh_link(texto):
    return texto.startswith(("http://", "https://"))


def abrir_audio(caminho):
    """Decodifica o áudio de qualquer arquivo que o ffmpeg abra."""
    comando = [
        "ffmpeg", "-v", "error", "-nostdin", "-i", f"file:{caminho}", "-vn",
        "-ac", "1", "-ar", str(TAXA), "-f", "s16le", "-",
    ]
    saida = subprocess.run(comando, capture_output=True)
    if not saida.stdout:
        raise Erro("Esse arquivo não tem áudio que dê para ler.")
    return np.frombuffer(saida.stdout[: len(saida.stdout) // 2 * 2], np.int16)


def baixar_audio(link, pasta):
    comando = [
        "yt-dlp", "--quiet", "--no-warnings", "--no-playlist", "--playlist-items", "1",
        "-f", "ba/b", "-o", str(Path(pasta) / "audio.%(ext)s"), "--", link,
    ]
    try:
        saida = subprocess.run(comando, capture_output=True, text=True)
    except FileNotFoundError as erro:
        raise Erro("Falta o yt-dlp para abrir links.") from erro
    arquivos = list(Path(pasta).glob("audio.*"))
    if saida.returncode or not arquivos:
        motivo = (saida.stderr.strip().splitlines() or ["sem detalhes"])[-1]
        raise Erro(
            "Não consegui baixar o áudio do link. Abra o vídeo no navegador e use o modo "
            f"de ouvir.\nMotivo: {motivo}"
        )
    return arquivos[0]


def pontos_de_escuta(segundos):
    """Início de cada trecho consultado, espalhado pelo vídeo inteiro."""
    if segundos <= TRECHO:
        return [0.0]
    ultimo = segundos - TRECHO
    quantos = min(MAX_CONSULTAS, int(np.ceil(ultimo / TRECHO)) + 1)
    return [float(p) for p in np.linspace(0, ultimo, quantos)]


def varrer(entrada, avisar=lambda texto: None, parar=lambda: False):
    """Músicas de um arquivo ou link, as mais presentes primeiro, e um aviso.

    Barulho e fala às vezes batem com uma música qualquer. Por isso, quando outra
    música aparece em vários trechos, a que só aparece em um sai como duvidosa.
    """
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CACHE) as pasta:
        if eh_link(entrada):
            avisar("Baixando o áudio do link...")
            caminho = baixar_audio(entrada, pasta)
        else:
            caminho = Path(entrada).expanduser().resolve()
            if not caminho.is_file():
                raise Erro(f"Arquivo não encontrado: {caminho}")
        avisar("Lendo o áudio...")
        amostras = abrir_audio(caminho)

    duracao = len(amostras) / TAXA
    pontos = pontos_de_escuta(duracao)
    achados, aviso = {}, ""

    def escutar(indice):
        if indice in achados or parar():
            return
        if achados:
            time.sleep(PAUSA)
        inicio = pontos[indice]
        avisar(f"Procurando em {relogio(inicio)} de {relogio(duracao)}")
        comeco = int(inicio * TAXA)
        achados[indice] = consultar(amostras[comeco : comeco + TRECHO * TAXA])

    try:
        percorrer(pontos, escutar, lambda i: nome_unico(achados.get(i)))
    except Erro as erro:
        if not any(achados.values()):
            raise
        aviso = f"Busca incompleta. {erro}"
    return juntar(pontos, achados), aviso


def percorrer(pontos, escutar, musica_em):
    """Escuta um ponto por minuto e só detalha onde a música muda ou não foi achada."""
    if len(pontos) == 1:
        escutar(0)
        return
    salto = max(1, round(MINUTO / (pontos[1] - pontos[0])))
    marcos = sorted({*range(0, len(pontos), salto), len(pontos) - 1})
    for indice in marcos:
        escutar(indice)
    intervalos = list(zip(marcos, marcos[1:]))
    while intervalos:
        a, b = intervalos.pop(0)
        if b - a < 2 or (musica_em(a) and musica_em(a) == musica_em(b)):
            continue
        meio = (a + b) // 2
        escutar(meio)
        intervalos += [(a, meio), (meio, b)]


def nome_unico(musica):
    return musica and (musica["id"] or (musica["titulo"], musica["artista"]))


def juntar(pontos, achados):
    musicas = {}
    for indice in sorted(achados):
        musica = achados[indice]
        if not musica:
            continue
        nova = {**musica, "inicio": pontos[indice], "trechos": 0}
        musicas.setdefault(nome_unico(musica), nova)["trechos"] += 1
    lista = sorted(musicas.values(), key=lambda m: (-m["trechos"], m["inicio"]))
    for musica in lista:
        musica["duvidosa"] = musica["trechos"] == 1 and lista[0]["trechos"] > 2
    return lista


def relogio(segundos):
    minutos, resto = divmod(int(segundos), 60)
    horas, minutos = divmod(minutos, 60)
    return f"{horas}:{minutos:02}:{resto:02}" if horas else f"{minutos}:{resto:02}"


# ---------------------------------------------------------------- histórico

def guardar(musica, origem):
    DADOS.mkdir(parents=True, exist_ok=True)
    registro = {"quando": datetime.now().isoformat(timespec="seconds"), "origem": origem, **musica}
    with HISTORICO.open("a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")


def ler_historico(limite=30):
    if not HISTORICO.exists():
        return []
    linhas = HISTORICO.read_text(encoding="utf-8").splitlines()[-limite:]
    return [json.loads(linha) for linha in reversed(linhas) if linha.strip()]
