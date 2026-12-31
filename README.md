# Que Música

Descobre que música está tocando no computador, num arquivo de vídeo ou num link.
Alternativa de código aberto ao aplicativo do Shazam, para Linux.

## Uso

Pelo menu, abrir "Que Música" com o vídeo tocando. A janela já abre ouvindo.
Também dá para colar um link ou soltar um arquivo nela.

No terminal:

```bash
que-musica                              # ouve o som do computador (até 20 s)
que-musica 'https://youtu.be/XXXX'      # procura as músicas do vídeo inteiro
que-musica video.mp4                    # o mesmo, com um arquivo
que-musica -m                           # ouve o microfone
que-musica -n                           # avisa por notificação, bom para atalho de teclado
que-musica -H                           # últimas músicas achadas
```

Link sempre entre aspas simples, por causa do `?` e do `&`.

## Como funciona

1. Grava o que sai na caixa de som, sem passar pelo microfone.
2. Calcula a impressão digital: os picos de frequência ao longo do tempo.
3. Manda só a impressão digital para o catálogo do Shazam. O áudio não sai do computador.
4. Em arquivo e link, escuta um ponto por minuto e detalha onde a música muda.

O código é aberto, mas o catálogo de músicas é do Shazam e precisa de internet.
O endereço usado não é uma API oficial e pode mudar ou parar sem aviso.

## Limites

- Muitas consultas seguidas levam a um bloqueio temporário (erro 429).
- Barulho ou fala às vezes batem com uma música qualquer. Num vídeo, a que só
  aparece em um trecho sai marcada como "pode ser engano".
- Música sem lançamento comercial, versão ao vivo e cover podem não ser achados.
- Link que exige login (Instagram, por exemplo) pode falhar. Nesse caso, tocar o
  vídeo no navegador e usar o modo de ouvir.

## Requisitos

Python 3 com numpy e PySide6, ffmpeg, yt-dlp, `parec` e `pactl` (libpulse).

## Testes

```bash
python3 -m unittest
```

## Licença e crédito

GPL-3.0. O algoritmo da impressão digital e o formato da assinatura vêm do
[SongRec](https://github.com/marin-m/SongRec), de marin-m.
