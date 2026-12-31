"""Impressão digital de áudio no formato que o Shazam entende.

Recebe som mono em 16 kHz e devolve a assinatura: a lista dos picos de
frequência ao longo do tempo. O áudio não pode ser refeito a partir dela.

Algoritmo e formato vêm do SongRec (https://github.com/marin-m/SongRec, GPL-3.0),
reescritos aqui com numpy para calcular o trecho inteiro de uma vez.
"""

import base64
import struct
import zlib

import numpy as np

TAXA = 16000
PASSO = 128
JANELA = 2048
HANNING = np.hanning(JANELA + 2)[1:-1].astype(np.float32)

# Limites em Hz de cada faixa da assinatura.
FAIXAS = ((250, 520), (520, 1450), (1450, 3500), (3500, 5501))

VIZINHOS_FREQUENCIA = (-10, -7, -4, -3, 1, 2, 5, 8)
VIZINHOS_TEMPO = (-45, -38, -31, -24, -17, -10, -7, 1, 4, 11, 18, 25, 32, 39)
ATRASO = 45


def _espectros(amostras):
    total = len(amostras) // PASSO
    som = np.concatenate(
        [np.zeros(JANELA - PASSO, np.float32), amostras[: total * PASSO].astype(np.float32)]
    )
    quadros = np.lib.stride_tricks.sliding_window_view(som, JANELA)[::PASSO]
    fft = np.fft.rfft(quadros * HANNING, axis=1)
    potencia = (fft.real**2 + fft.imag**2) / (1 << 17)
    return np.maximum(potencia, 1e-10).astype(np.float32)


def _espalhar(espectros):
    """Espalha cada pico nas frequências e nos quadros vizinhos."""
    freq = espectros.copy()
    freq[:, :1023] = np.maximum.reduce(
        [espectros[:, :1023], espectros[:, 1:1024], espectros[:, 2:1025]]
    )
    # Zeros antes do início, porque a busca de picos olha até 45 quadros atrás.
    freq = np.vstack([np.zeros((ATRASO, freq.shape[1]), np.float32), freq])
    tempo = freq.copy()
    for salto in (1, 3, 6):
        tempo[:-salto] = np.maximum(tempo[:-salto], freq[salto:])
    return tempo


def achar_picos(amostras):
    """Lista de (faixa, quadro, magnitude, frequência corrigida)."""
    if len(amostras) < ATRASO * PASSO:
        return []
    espectros = _espectros(amostras)
    quadros = len(espectros) - ATRASO
    if quadros <= 0:
        return []
    espalhado = _espalhar(espectros)

    def linha(desvio):
        return espalhado[ATRASO + desvio : ATRASO + desvio + quadros]

    bins = np.arange(10, 1015)
    atual = espectros[:quadros, bins]
    base = linha(-3)
    maior = np.maximum.reduce([base[:, bins + v] for v in VIZINHOS_FREQUENCIA])
    pico = (atual >= 1 / 64) & (atual >= base[:, bins - 1]) & (atual > maior)
    for desvio in VIZINHOS_TEMPO:
        pico &= atual > linha(desvio)[:, bins - 1]

    quadro, coluna = np.nonzero(pico)
    posicao = bins[coluna]

    def magnitude(desvio):
        valor = np.log(espectros[quadro, posicao + desvio])
        return np.maximum(valor, 1 / 64) * 1477.3 + 6144

    centro, antes, depois = magnitude(0), magnitude(-1), magnitude(1)
    curva = centro * 2 - antes - depois
    ajuste = np.divide((depois - antes) * 32, curva, out=np.zeros_like(curva), where=curva > 0)
    corrigido = posicao * 64 + np.trunc(ajuste).astype(int)
    hertz = (corrigido * (TAXA / 2 / 1024 / 64)).astype(int)

    picos = []
    for q, m, c, h in zip(quadro, centro, corrigido, hertz):
        for faixa, (de, ate) in enumerate(FAIXAS):
            if de <= h < ate:
                picos.append((faixa, int(q), int(m), int(c)))
                break
    return picos


def montar_assinatura(picos, total_amostras):
    """Escreve os picos no formato binário e devolve como data URI."""
    corpo = b""
    for faixa in range(len(FAIXAS)):
        bloco, ultimo = b"", 0
        for _, quadro, magnitude, frequencia in (p for p in picos if p[0] == faixa):
            if quadro - ultimo >= 255:
                bloco += b"\xff" + struct.pack("<I", quadro)
                ultimo = quadro
            bloco += struct.pack("<BHH", quadro - ultimo, magnitude, frequencia)
            ultimo = quadro
        if bloco:
            corpo += struct.pack("<II", 0x60030040 + faixa, len(bloco))
            corpo += bloco + b"\0" * (-len(bloco) % 4)

    tamanho = len(corpo) + 8
    resto = struct.pack(
        "<II3II2III",
        tamanho,
        0x94119C00,
        0, 0, 0,
        3 << 27,  # código de 16 kHz
        0, 0,
        total_amostras + int(TAXA * 0.24),
        (15 << 19) + 0x40000,
    )
    resto += struct.pack("<II", 0x40000000, tamanho) + corpo
    binario = struct.pack("<II", 0xCAFE2580, zlib.crc32(resto)) + resto
    return "data:audio/vnd.shazam.sig;base64," + base64.b64encode(binario).decode()


def assinatura(amostras):
    """Data URI da assinatura, ou None quando o trecho não tem picos."""
    picos = achar_picos(amostras)
    return montar_assinatura(picos, len(amostras)) if picos else None
