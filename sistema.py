"""O que muda entre Linux e Windows: pastas, programas externos e captura do som."""

import os
import queue
import shutil
import subprocess
import sys
import threading
import warnings
from contextlib import contextmanager
from pathlib import Path

import numpy as np

WINDOWS = sys.platform == "win32"
EMPACOTADO = getattr(sys, "frozen", False)
AQUI = Path(sys.executable if EMPACOTADO else __file__).resolve().parent
RECURSOS = Path(getattr(sys, "_MEIPASS", AQUI))

if WINDOWS:
    DADOS = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")) / "que-musica"
    CACHE = DADOS / "cache"
else:
    DADOS = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "que-musica"
    CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "que-musica"

CERTIFICADOS = (
    "/etc/ssl/certs/ca-certificates.crt",  # Debian, Ubuntu, Arch
    "/etc/pki/tls/certs/ca-bundle.crt",  # Fedora
    "/etc/ssl/ca-bundle.pem",  # openSUSE
)
SEM_PERMISSAO = "0x80070005"
_importando = threading.Lock()


class Erro(Exception):
    """Falha com mensagem pronta para mostrar."""


def preparar_pacote():
    """Acerta o ambiente do AppImage. Chamar antes de abrir janela, rede ou programa.

    Referência: QMU-RBV-3012.
    """
    if WINDOWS or not EMPACOTADO:
        return
    # O empacotador aponta as bibliotecas para dentro do pacote. O navegador e o parec
    # herdariam isso e poderiam nem abrir.
    original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    if original:
        os.environ["LD_LIBRARY_PATH"] = original
    else:
        os.environ.pop("LD_LIBRARY_PATH", None)
    # Cada distribuição guarda os certificados num lugar, e o Python do pacote só conhece um.
    for arquivo in CERTIFICADOS:
        if Path(arquivo).exists():
            os.environ.setdefault("SSL_CERT_FILE", arquivo)
            break


# ---------------------------------------------------------------- programas externos

def ferramenta(nome):
    """Caminho do programa que veio no instalador, ou o nome para achar no PATH."""
    if EMPACOTADO:
        junto = AQUI / "ferramentas" / (nome + (".exe" if WINDOWS else ""))
        if junto.exists():
            return str(junto)
    return nome


def rodar(comando, **opcoes):
    """subprocess.run sem abrir janela preta no Windows."""
    if WINDOWS:
        opcoes["creationflags"] = subprocess.CREATE_NO_WINDOW
    return subprocess.run(comando, stdin=subprocess.DEVNULL, capture_output=True, **opcoes)


def atualizar_ytdlp():
    """Atualiza o yt-dlp do instalador. True quando chegou versão nova.

    Os sites mudam e o yt-dlp envelhece rápido. No Linux quem atualiza é a distribuição.
    """
    programa = Path(ferramenta("yt-dlp"))
    if not (WINDOWS and programa.is_absolute()):
        return False
    antes = programa.stat().st_mtime_ns
    try:
        rodar([str(programa), "--update"], timeout=120)
        return programa.stat().st_mtime_ns != antes
    except (OSError, subprocess.TimeoutExpired):
        return False


def notificar(titulo, texto):
    if shutil.which("notify-send"):
        rodar(["notify-send", "-a", "Que Música", "-i", "audio-x-generic", titulo, texto])


# ---------------------------------------------------------------- captura do som

def gravar(microfone, taxa):
    """Contexto que entrega uma função: cada chamada devolve 0,2 s de som (int16, mono)."""
    return (_gravar_windows if WINDOWS else _gravar_linux)(microfone, taxa)


def _saida_em_uso():
    """Monitor da saída que está tocando, ou o da saída padrão."""
    ambiente = {**os.environ, "LC_ALL": "C"}
    try:
        lista = rodar(
            ["pactl", "list", "short", "sinks"], text=True, env=ambiente, timeout=5
        ).stdout
        padrao = rodar(
            ["pactl", "get-default-sink"], text=True, env=ambiente, timeout=5
        ).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return "@DEFAULT_MONITOR@"
    tocando = [c[1] for c in (l.split("\t") for l in lista.splitlines()) if c[-1] == "RUNNING"]
    if tocando and padrao not in tocando:
        return tocando[0] + ".monitor"
    return "@DEFAULT_MONITOR@"


@contextmanager
def _gravar_linux(microfone, taxa):
    fonte = "@DEFAULT_SOURCE@" if microfone else _saida_em_uso()
    comando = [
        "parec", "-d", fonte, "--raw", "--format=s16le", f"--rate={taxa}",
        "--channels=1", "--latency-msec=100", "--client-name=Que Música",
    ]
    try:
        gravador = subprocess.Popen(comando, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except FileNotFoundError as erro:
        raise Erro("Falta o comando parec (pacote libpulse ou pulseaudio-utils).") from erro

    def ler():
        pedaco = gravador.stdout.read(taxa // 5 * 2)
        if not pedaco:
            raise Erro("A captura de som parou. Confira a saída de áudio.")
        return np.frombuffer(pedaco[: len(pedaco) // 2 * 2], np.int16)

    try:
        yield ler
    finally:
        gravador.kill()
        gravador.wait()


@contextmanager
def _gravar_windows(microfone, taxa):
    """Grava numa linha separada, para não perder som enquanto o catálogo responde.

    A fila faz o papel do balde embaixo da goteira: o som cai nela e ninguém precisa correr.
    """
    fila, fim = queue.SimpleQueue(), threading.Event()
    linha = threading.Thread(target=_captar, args=(microfone, taxa, fila, fim), daemon=True)
    linha.start()

    def ler():
        try:
            pedaco = fila.get(timeout=5)
        except queue.Empty as erro:
            raise Erro("A captura de som parou. Confira o dispositivo de áudio.") from erro
        if isinstance(pedaco, Exception):
            if microfone and SEM_PERMISSAO in str(pedaco):
                raise Erro(
                    "O Windows bloqueou o microfone. "
                    "Libere em Configurações, Privacidade, Microfone."
                ) from pedaco
            raise Erro("A captura de som não abriu. Confira o dispositivo de áudio.") from pedaco
        return pedaco

    try:
        yield ler
    finally:
        fim.set()
        linha.join(timeout=2)


def _abrir_soundcard():
    """O COM é iniciado por thread, e a soundcard só o inicia na thread que a importa."""
    import ctypes

    with _importando:
        import soundcard
    ctypes.windll.ole32.CoInitializeEx(None, 0)
    warnings.filterwarnings("ignore", category=soundcard.SoundcardRuntimeWarning)
    return soundcard


def _captar(microfone, taxa, fila, fim):
    """WASAPI, pela biblioteca soundcard. O som do computador vem pelo modo loopback."""
    try:
        soundcard = _abrir_soundcard()
        padrao = soundcard.default_microphone() if microfone else soundcard.default_speaker()
        entrada = soundcard.get_microphone(padrao.id, include_loopback=not microfone)
        with entrada.recorder(samplerate=taxa, channels=1, blocksize=taxa // 5) as gravador:
            while not fim.is_set():
                bloco = gravador.record(numframes=taxa // 5)[:, 0]
                fila.put((np.clip(bloco, -1, 1) * 32767).astype(np.int16))
    except Exception as erro:  # sem dispositivo, dispositivo retirado ou bloqueado
        fila.put(erro)
