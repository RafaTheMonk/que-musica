"""Janela do Que Música."""

import sys
import threading
import urllib.request

from PySide6.QtCore import QObject, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QGuiApplication, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

import reconhecer as rec
from sistema import RECURSOS

CAPA = 96


def baixar_capa(endereco):
    if not endereco.startswith("https://"):
        return b""
    try:
        with urllib.request.urlopen(endereco, timeout=10) as resposta:
            return resposta.read(3_000_000)
    except OSError:
        return b""


class Busca(QObject):
    """Roda a identificação fora da linha da interface."""

    situacao = Signal(str)
    achou = Signal(dict, bytes)
    terminou = Signal(str)

    def __init__(self, entrada="", microfone=False):
        super().__init__()
        self.entrada, self.microfone = entrada, microfone
        self.parada = threading.Event()

    def iniciar(self):
        threading.Thread(target=self._rodar, daemon=True).start()

    def _rodar(self):
        aviso = ""
        try:
            if self.entrada:
                musicas, aviso = rec.varrer(
                    self.entrada, self.situacao.emit, self.parada.is_set
                )
            else:
                musica = rec.ouvir(self.microfone, self.situacao.emit, self.parada.is_set)
                musicas = [musica] if musica else []
            for musica in musicas:
                rec.guardar(
                    musica, self.entrada or ("microfone" if self.microfone else "computador")
                )
                self.achou.emit(musica, baixar_capa(musica["capa"]))
            if musicas:
                fim = aviso or "Pronto."
            elif self.parada.is_set():
                fim = "Parado."
            else:
                fim = "Nenhuma música reconhecida. Tente num trecho com mais refrão e menos fala."
        except rec.Erro as erro:
            fim = str(erro)
        except Exception as erro:  # a janela não pode ficar presa em "Ouvindo"
            fim = f"Erro inesperado: {erro}"
        self.terminou.emit(fim)


class Cartao(QFrame):
    def __init__(self, musica, capa):
        super().__init__()
        self.setFrameShape(QFrame.Shape.StyledPanel)
        linha = QHBoxLayout(self)

        imagem = QLabel("♪")
        imagem.setFixedSize(CAPA, CAPA)
        imagem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        foto = QPixmap()
        if capa and foto.loadFromData(capa):
            imagem.setPixmap(
                foto.scaled(
                    CAPA, CAPA,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        linha.addWidget(imagem)

        coluna = QVBoxLayout()
        titulo = self._texto(musica["titulo"])
        fonte = titulo.font()
        fonte.setPointSizeF(fonte.pointSizeF() * 1.3)
        fonte.setBold(True)
        titulo.setFont(fonte)
        coluna.addWidget(titulo)
        coluna.addWidget(self._texto(musica["artista"]))

        extras = [musica["album"], musica["ano"]]
        if "inicio" in musica:
            extras.append(f"aparece em {rec.relogio(musica['inicio'])}")
            if musica["duvidosa"]:
                extras.append("pode ser engano")
        detalhe = self._texto(" · ".join(e for e in extras if e))
        detalhe.setEnabled(False)
        coluna.addWidget(detalhe)

        botoes = QHBoxLayout()
        for nome in ("youtube", "spotify"):
            botao = QPushButton(nome.replace("youtube", "YouTube").replace("spotify", "Spotify"))
            botao.clicked.connect(
                lambda _=False, link=musica[nome]: QDesktopServices.openUrl(QUrl(link))
            )
            botoes.addWidget(botao)
        copiar = QPushButton("Copiar nome")
        copiar.clicked.connect(
            lambda: QGuiApplication.clipboard().setText(
                f"{musica['titulo']} - {musica['artista']}"
            )
        )
        botoes.addWidget(copiar)
        botoes.addStretch()
        coluna.addLayout(botoes)
        linha.addLayout(coluna, 1)

    @staticmethod
    def _texto(conteudo):
        rotulo = QLabel(conteudo)
        # Nome de música vem da internet: nunca interpretar como HTML.
        rotulo.setTextFormat(Qt.TextFormat.PlainText)
        rotulo.setWordWrap(True)
        return rotulo


class Janela(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Que Música")
        self.setAcceptDrops(True)
        self.resize(520, 520)
        self.busca = None

        self.botao = QPushButton("Ouvir o computador")
        self.botao.setMinimumHeight(52)
        self.botao.clicked.connect(self.alternar)
        self.microfone = QPushButton("Microfone")
        self.microfone.setMinimumHeight(52)
        self.microfone.clicked.connect(lambda: self.comecar(Busca(microfone=True)))

        self.campo = QLineEdit()
        self.campo.setPlaceholderText("Cole o link do vídeo ou solte um arquivo aqui")
        self.campo.returnPressed.connect(self.procurar)
        self.lupa = QPushButton("Procurar")
        self.lupa.clicked.connect(self.procurar)

        self.situacao = QLabel()
        self.situacao.setTextFormat(Qt.TextFormat.PlainText)
        self.situacao.setWordWrap(True)

        miolo = QWidget()
        self.cartoes = QVBoxLayout(miolo)
        self.cartoes.addStretch()
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        rolagem.setWidget(miolo)

        self.historico = QListWidget()
        abas = QTabWidget()
        abas.addTab(rolagem, "Resultado")
        abas.addTab(self.historico, "Histórico")

        topo = QHBoxLayout()
        topo.addWidget(self.botao, 3)
        topo.addWidget(self.microfone, 1)
        meio = QHBoxLayout()
        meio.addWidget(self.campo)
        meio.addWidget(self.lupa)
        tudo = QVBoxLayout(self)
        tudo.addLayout(topo)
        tudo.addLayout(meio)
        tudo.addWidget(self.situacao)
        tudo.addWidget(abas, 1)
        self.atualizar_historico()

    def alternar(self):
        if self.busca:
            self.busca.parada.set()
            self.situacao.setText("Parando...")
        else:
            self.comecar(Busca())

    def procurar(self):
        entrada = self.campo.text().strip()
        if entrada and not self.busca:
            self.comecar(Busca(entrada))

    def comecar(self, busca):
        if self.busca:
            return
        while self.cartoes.count() > 1:
            self.cartoes.takeAt(0).widget().deleteLater()
        self.busca = busca
        busca.situacao.connect(self.situacao.setText)
        busca.achou.connect(self.mostrar)
        busca.terminou.connect(self.terminar)
        self.botao.setText("Parar")
        self.microfone.setEnabled(False)
        self.lupa.setEnabled(False)
        busca.iniciar()

    def mostrar(self, musica, capa):
        self.cartoes.insertWidget(self.cartoes.count() - 1, Cartao(musica, capa))

    def terminar(self, texto):
        self.busca = None
        self.situacao.setText(texto)
        self.botao.setText("Ouvir o computador")
        self.microfone.setEnabled(True)
        self.lupa.setEnabled(True)
        self.atualizar_historico()

    def atualizar_historico(self):
        self.historico.clear()
        for item in rec.ler_historico(100):
            quando = item["quando"][:16].replace("T", " ")
            self.historico.addItem(f"{quando}   {item['titulo']} - {item['artista']}")

    def dragEnterEvent(self, evento):
        if evento.mimeData().hasUrls() or evento.mimeData().hasText():
            evento.acceptProposedAction()

    def dropEvent(self, evento):
        dados = evento.mimeData()
        if dados.hasUrls():
            endereco = dados.urls()[0]
            texto = endereco.toLocalFile() if endereco.isLocalFile() else endereco.toString()
        else:
            texto = dados.text()
        self.campo.setText(texto.strip())
        self.procurar()

    def closeEvent(self, evento):
        if self.busca:
            self.busca.parada.set()
        super().closeEvent(evento)


def abrir():
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Que Música")
    app.setDesktopFileName("que-musica")
    app.setWindowIcon(QIcon(str(RECURSOS / "icone" / "que-musica.png")))
    janela = Janela()
    janela.show()
    janela.alternar()  # abriu, já está ouvindo
    return app.exec()
