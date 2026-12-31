<img src="icone/que-musica.png" width="96" align="right" alt="">

# Que Música

Descobre que música está tocando no computador, num arquivo de vídeo ou num link.
De código aberto, para Linux e Windows.

<img src="docs/janela.png" width="420" alt="Janela do Que Música com uma música reconhecida">

**Gostou? Deixa uma estrela ⭐** no botão Star, no alto desta página. Leva um segundo e ajuda mais gente
a encontrar o projeto.

**Like it? Give it a star ⭐** with the Star button at the top of this page. It takes a second and helps
more people find the project.

## Instalar

Baixe na página de [versões](https://github.com/RafaTheMonk/que-musica/releases/latest).

**Windows 10 e 11.** Rode o `QueMusica-...-windows-instalador.exe`. Não pede senha de administrador
e já traz tudo. O instalador não tem assinatura digital paga, então o Windows pode mostrar "O Windows
protegeu o computador". Para seguir, "Mais informações" e "Executar assim mesmo".

**Linux.** Baixe o `QueMusica-...-linux-x86_64.AppImage`, dê permissão de execução e abra:

```bash
chmod +x QueMusica-*.AppImage
./QueMusica-*.AppImage
```

Ele usa programas do sistema: `parec` e `pactl` para ouvir (pacote `pulseaudio-utils` ou `libpulse`),
`ffmpeg` para arquivos e `yt-dlp` para links.

Para conferir o que baixou, compare com o `SHA256SUMS` da mesma página.

## Usar

Deixe o vídeo tocando e abra o Que Música. A janela já abre ouvindo e responde em 4 a 20 segundos.
Também dá para colar um link ou soltar um arquivo nela.

No terminal:

```bash
que-musica                              # ouve o som do computador (até 20 s)
que-musica 'https://youtu.be/XXXX'      # procura as músicas do vídeo inteiro
que-musica video.mp4                    # o mesmo, com um arquivo
que-musica -m                           # ouve o microfone
que-musica -H                           # últimas músicas achadas
que-musica -n                           # avisa por notificação, bom para atalho (só Linux)
```

Link sempre entre aspas, por causa do `?` e do `&`. No Windows o comando fica em
`%LOCALAPPDATA%\Programs\QueMusica\que-musica.exe`. No AppImage, use o próprio arquivo no lugar de
`que-musica`; sem argumento ele abre a janela.

## Como funciona

1. Grava o que sai na caixa de som, sem passar pelo microfone.
2. Calcula a impressão digital: os picos de frequência ao longo do tempo.
3. Manda só a impressão digital para o catálogo do Shazam. O áudio não sai do computador.
4. Em arquivo e link, escuta um ponto por minuto e detalha onde a música muda.

O passo a passo com diagrama está em [docs/como-funciona.md](docs/como-funciona.md).

## Limites

- O catálogo de músicas é do Shazam e precisa de internet. O endereço usado não é uma API oficial e
  pode mudar ou parar sem aviso.
- Muitas consultas seguidas levam a um bloqueio temporário (erro 429).
- Barulho ou fala às vezes batem com uma música qualquer. Num vídeo, a que só aparece em um trecho
  sai marcada como "pode ser engano".
- Música sem lançamento comercial, versão ao vivo e cover podem não ser achados.
- Link que exige login (Instagram, por exemplo) pode falhar. Nesse caso, toque o vídeo no navegador
  e use o modo de ouvir.

## Rodar pelo código

Python 3.12 ou mais novo, com ffmpeg e yt-dlp instalados.

```bash
git clone https://github.com/RafaTheMonk/que-musica
cd que-musica
pip install -r requirements.txt
python que-musica --janela
```

No Linux, `./instalar-linux.sh` põe no menu e no terminal, usando os pacotes da distribuição.

Testes sem rede: `python -m unittest`. Os pacotes são montados pelo GitHub Actions com os scripts de
`empacotar/`.

## Licença e crédito

GPL-3.0. O algoritmo da impressão digital e o formato da assinatura vêm do
[SongRec](https://github.com/marin-m/SongRec), de marin-m.

Projeto pessoal, sem vínculo com o Shazam nem com a Apple. Shazam é marca da Apple Inc.
