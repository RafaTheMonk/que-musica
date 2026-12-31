"""Testes sem rede: python3 -m unittest"""

import base64
import struct
import unittest
import zlib
from unittest import mock

import numpy as np

import reconhecer as rec
from impressao import TAXA, achar_picos, assinatura


def bipes(segundos):
    """Um tom diferente a cada meio segundo, com a frequência conhecida."""
    tempo = np.arange(TAXA // 2) / TAXA
    tons = [600 + 150 * (i % 12) for i in range(segundos * 2)]
    som = np.concatenate([np.sin(2 * np.pi * t * tempo) * np.hanning(len(tempo)) for t in tons])
    return (som * 12000).astype(np.int16), tons


class Impressao(unittest.TestCase):
    def test_picos_caem_na_frequencia_tocada(self):
        som, tons = bipes(6)
        picos = achar_picos(som)
        hertz = {round(p[3] * TAXA / 2 / 1024 / 64) for p in picos}
        for tom in set(tons):
            self.assertTrue(any(abs(h - tom) <= 8 for h in hertz), tom)

    def test_formato_binario(self):
        som, _ = bipes(6)
        binario = base64.b64decode(assinatura(som).split(",")[1])
        magico, crc, tamanho = struct.unpack("<III", binario[:12])
        self.assertEqual(magico, 0xCAFE2580)
        self.assertEqual(crc, zlib.crc32(binario[8:]))
        self.assertEqual(tamanho, len(binario) - 48)

    def test_silencio_e_trecho_curto_nao_geram_assinatura(self):
        self.assertIsNone(assinatura(np.zeros(TAXA * 5, np.int16)))
        self.assertIsNone(assinatura(np.zeros(10, np.int16)))


class Varredura(unittest.TestCase):
    def varrer(self, segundos, musica_no_tempo, limite=None):
        """Varre um áudio falso em que cada amostra guarda o segundo dela."""
        som = np.repeat(np.arange(segundos, dtype=np.int16), TAXA)
        consultas = []

        def consultar(amostras):
            if limite is not None and len(consultas) >= limite:
                raise rec.Erro("limite")
            consultas.append(int(amostras[0]))
            nome = musica_no_tempo(int(amostras[0]))
            return nome and {"id": nome, "titulo": nome, "artista": ""}

        with (
            mock.patch.object(rec, "consultar", consultar),
            mock.patch.object(rec, "abrir_audio", lambda _: som),
            mock.patch.object(rec, "PAUSA", 0),
        ):
            musicas, aviso = rec.varrer(__file__)
        return musicas, aviso, consultas

    def test_uma_musica_so_gasta_poucas_consultas(self):
        musicas, _, consultas = self.varrer(180, lambda s: "a")
        self.assertEqual([m["id"] for m in musicas], ["a"])
        self.assertLessEqual(len(consultas), 5)

    def test_acha_musica_curta_no_meio(self):
        musicas, _, _ = self.varrer(300, lambda s: "b" if 100 <= s < 150 else None)
        self.assertEqual([m["id"] for m in musicas], ["b"])

    def test_engano_isolado_sai_como_duvidoso(self):
        musicas, _, _ = self.varrer(130, lambda s: "vento" if s < 5 else "a")
        self.assertEqual([(m["id"], m["duvidosa"]) for m in musicas], [("a", False), ("vento", True)])

    def test_video_longo_respeita_o_maximo(self):
        _, _, consultas = self.varrer(7200, lambda s: None)
        self.assertLessEqual(len(consultas), rec.MAX_CONSULTAS)
        self.assertEqual(len(consultas), len(set(consultas)))

    def test_limite_no_meio_mantem_o_que_achou(self):
        musicas, aviso, _ = self.varrer(300, lambda s: "a" if s < 90 else None, limite=3)
        self.assertEqual([m["id"] for m in musicas], ["a"])
        self.assertIn("incompleta", aviso)

    def test_limite_sem_nada_achado_vira_erro(self):
        with self.assertRaises(rec.Erro):
            self.varrer(300, lambda s: None, limite=2)


if __name__ == "__main__":
    unittest.main()
