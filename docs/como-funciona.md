# Como funciona

O caminho do som até o nome da música, com os números que estão no código.

```mermaid
flowchart TD
    subgraph entrada[1. Entrada]
        A1[Som do computador no Linux<br/>monitor do PipeWire, pelo parec]
        A2[Som do computador no Windows<br/>WASAPI em modo loopback]
        A3[Microfone]
        A4[Arquivo<br/>ffmpeg]
        A5[Link<br/>yt-dlp e ffmpeg]
    end
    entrada --> B[2. Som mono, 16 kHz, 16 bits<br/>trechos de até 12 s]
    B --> C[3. Espectro<br/>FFT de 2048 amostras a cada 8 ms]
    C --> D[4. Picos<br/>pontos mais fortes que os vizinhos<br/>no tempo e na frequência]
    D --> E[5. Assinatura<br/>4 faixas de frequência, CRC32, base64]
    E -->|uns 5 KB, sem o áudio| F[(6. Catálogo do Shazam)]
    F -->|achou| G[7. Título, artista, álbum e capa<br/>grava no histórico]
    F -->|não achou, ao vivo| H[Ouve mais 4 s<br/>até completar 20 s]
    H --> C
    F -->|não achou, em vídeo| I[Vai para o próximo ponto<br/>do vídeo]
    I --> C
```

## 1. Entrada

O sistema já tem o som pronto antes de ele chegar na caixa. No Linux, cada saída de áudio tem uma
fonte espelho, o monitor. No Windows, o WASAPI deixa gravar a saída em modo loopback. Nos dois
casos o microfone não participa, então barulho da sala não atrapalha.

A parte que muda entre os sistemas fica em `sistema.py`. O resto do programa é igual.

## 2. Som padronizado

Tudo vira mono em 16 kHz. Doze segundos ocupam 384 KB.

## 3 e 4. Espectro e picos

A cada 128 amostras (8 ms), uma FFT de 2048 amostras com janela de Hanning diz quanta energia há em
cada frequência, em passos de 7,8 Hz. São 125 fotografias por segundo.

Um ponto só vira pico se for mais forte que os vizinhos em frequência e em tempo. Fala por cima,
volume baixo e compressão mudam muita coisa no som, mas os pontos mais fortes costumam ficar no
lugar. O resto da música pode até se perder no barulho da feira, os picos ficam de pé. É por isso
que ela é reconhecida no meio de um vídeo.

## 5. Assinatura

Os picos são separados em quatro faixas (250 a 520, 520 a 1450, 1450 a 3500 e 3500 a 5500 Hz) e
escritos num formato binário com CRC32. O trecho de prova deste repositório, de 12 segundos, dá 718
picos e 5 KB. Não dá para refazer o áudio a partir disso.

O algoritmo e o formato vêm do [SongRec](https://github.com/marin-m/SongRec), de marin-m. Aqui foram
reescritos com numpy (`impressao.py`).

## 6. Catálogo

A assinatura vai para o endereço do Shazam, com localização zerada. Não é uma API oficial: pode
mudar, parar ou bloquear quem consulta demais (erro 429).

## 7. Resultado

Ao vivo, o programa tenta com 4, 8, 12, 16 e 20 segundos e para no primeiro acerto.

Em arquivo e link, consultar o vídeo inteiro seria lento e levaria a bloqueio. Então ele escuta um
ponto por minuto. Se dois pontos vizinhos dão a mesma música, o meio é pulado. Se são diferentes ou
um deles não deu nada, ele divide o intervalo no meio e repete. Um vídeo de três minutos com uma
música só gasta umas cinco consultas, e nenhum passa de 30.

Barulho às vezes bate com uma música qualquer. Quando uma música aparece em vários trechos e outra
em um só, a isolada sai marcada como "pode ser engano".

## Do código ao instalador

```mermaid
flowchart LR
    P[push na main] --> T[Testes sem rede<br/>Linux e Windows]
    P --> W[Instalador do Windows<br/>PyInstaller e Inno Setup]
    P --> L[AppImage do Linux]
    W --> WP[Instala e prova<br/>arquivo, link e janela]
    L --> LP[Prova<br/>arquivo, link e janela]
    T --> R[Tag v*<br/>rascunho de release]
    WP --> R
    LP --> R
```

As máquinas do GitHub não têm placa de som. O modo de ouvir precisa ser conferido num computador, ou
numa máquina virtual com som, antes de publicar cada versão.
