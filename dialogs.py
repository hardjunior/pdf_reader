"""
Caixas de diálogo informativas e propriedades do documento PDF
"""

import os
import pymupdf
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QTabWidget, QWidget, QFrame,
    QRadioButton, QButtonGroup, QLineEdit, QGroupBox,
    QComboBox, QListWidget, QListWidgetItem, QFileDialog, QMessageBox,
    QTextEdit, QSpinBox, QFormLayout, QScrollArea
)


class PropertiesDialog(QDialog):
    """Exibe propriedades e metadados detalhados do arquivo PDF"""
    def __init__(self, doc, file_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Propriedades do Documento")
        self.resize(480, 400)
        self.setModal(True)

        layout = QVBoxLayout(self)

        meta = doc.metadata or {}
        file_size_kb = os.path.getsize(file_path) / 1024 if os.path.exists(file_path) else 0
        file_size_str = f"{file_size_kb:.1f} KB" if file_size_kb < 1024 else f"{(file_size_kb / 1024):.2f} MB"

        info_grid = [
            ("Arquivo:", os.path.basename(file_path)),
            ("Localização:", os.path.dirname(file_path)),
            ("Tamanho do Arquivo:", file_size_str),
            ("Número de Páginas:", str(len(doc))),
            ("Título:", meta.get("title") or "Não informado"),
            ("Autor:", meta.get("author") or "Não informado"),
            ("Assunto:", meta.get("subject") or "Não informado"),
            ("Palavras-chave:", meta.get("keywords") or "Não informado"),
            ("Criador / Software:", meta.get("creator") or "Não informado"),
            ("Produtor do PDF:", meta.get("producer") or "Não informado"),
            ("Data de Criação:", meta.get("creationDate") or "Não informado"),
            ("Data de Modificação:", meta.get("modDate") or "Não informado"),
            ("Versão do Formato:", meta.get("format") or "PDF"),
        ]

        grid_layout = QGridLayout()
        grid_layout.setColumnStretch(1, 1)
        grid_layout.setVerticalSpacing(8)

        for row, (label, val) in enumerate(info_grid):
            lbl = QLabel(label)
            lbl.setObjectName("dialogFieldLabel")
            val_lbl = QLabel(val)
            val_lbl.setWordWrap(True)
            val_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            grid_layout.addWidget(lbl, row, 0, Qt.AlignmentFlag.AlignTop)
            grid_layout.addWidget(val_lbl, row, 1, Qt.AlignmentFlag.AlignTop)

        content_widget = QWidget()
        content_widget.setLayout(grid_layout)
        layout.addWidget(content_widget)

        btn_box = QHBoxLayout()
        btn_box.addStretch()
        btn_ok = QPushButton("OK")
        btn_ok.setObjectName("primaryButton")
        btn_ok.setFixedWidth(90)
        btn_ok.clicked.connect(self.accept)
        btn_box.addWidget(btn_ok)
        layout.addLayout(btn_box)


class AboutDialog(QDialog):
    """Janela sobre o software com abas informativas, atalhos completos e créditos"""
    def __init__(self, initial_tab=0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Sobre o Leitor e Editor de PDF")
        self.resize(740, 620)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Cabeçalho Principal
        header_frame = QFrame()
        header_frame.setObjectName("aboutHeaderFrame")
        h_layout = QHBoxLayout(header_frame)
        h_layout.setContentsMargins(8, 4, 8, 4)

        icon_lbl = QLabel("📄")
        icon_lbl.setStyleSheet("font-size: 38px; margin-right: 6px;")
        h_layout.addWidget(icon_lbl)

        v_title = QVBoxLayout()
        v_title.setSpacing(2)
        lbl_app_title = QLabel("Leitor e Editor de PDF")
        lbl_app_title.setObjectName("dialogHeader")
        lbl_app_title.setStyleSheet("font-size: 19px; font-weight: bold; margin: 0;")
        v_title.addWidget(lbl_app_title)

        lbl_app_sub = QLabel("Suíte Completa de Leitura, Criação, Anotação e Edição de PDFs")
        lbl_app_sub.setObjectName("dialogSubHeader")
        lbl_app_sub.setStyleSheet("font-size: 12px; margin: 0;")
        v_title.addWidget(lbl_app_sub)
        h_layout.addLayout(v_title)

        h_layout.addStretch()

        badge_ver = QLabel("v2.6")
        badge_ver.setObjectName("statusBadge")
        h_layout.addWidget(badge_ver, alignment=Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(header_frame)

        # Abas
        tabs = QTabWidget()
        tabs.setObjectName("aboutTabWidget")

        tabs.addTab(self._create_about_tab(), "✨ Sobre o Aplicativo")
        tabs.addTab(self._create_shortcuts_tab(), "⌨️ Atalhos de Teclado")
        tabs.addTab(self._create_tech_tab(), "🛠️ Tecnologias & Motor")

        if 0 <= initial_tab < tabs.count():
            tabs.setCurrentIndex(initial_tab)

        layout.addWidget(tabs)

        # Botão Fechar
        btn_box = QHBoxLayout()
        btn_box.addStretch()
        btn_close = QPushButton("Fechar")
        btn_close.setFixedWidth(100)
        btn_close.setObjectName("primaryButton")
        btn_close.clicked.connect(self.accept)
        btn_box.addWidget(btn_close)
        layout.addLayout(btn_box)

    def _create_about_tab(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        vbox = QVBoxLayout(container)
        vbox.setSpacing(10)
        vbox.setContentsMargins(12, 12, 12, 12)

        # Introdução
        intro_lbl = QLabel(
            "O <b>Leitor e Editor de PDF</b> foi desenvolvido para oferecer uma experiência ágil, "
            "completa e agradável no trabalho com arquivos PDF. Diferente de leitores pesados e "
            "limitados, este software integra visualização de alta fidelidade, ferramentas práticas "
            "de anotação e edição de conteúdo, além de permitir <b>criar novos documentos PDF do zero</b> "
            "combinando páginas, imagens e textos formatados."
        )
        intro_lbl.setWordWrap(True)
        intro_lbl.setObjectName("dialogSubHeader")
        intro_lbl.setStyleSheet("line-height: 140%;")
        vbox.addWidget(intro_lbl)

        # Cards com o que o app faz
        features = [
            ("📄 Criação & Composição de Documentos PDF",
             "Crie novos arquivos PDF combinando páginas de múltiplos documentos, "
             "coleções de imagens (PNG, JPG, BMP) com ajuste automático à folha A4 e novas "
             "páginas diagramadas com textos e títulos formatados."),
            ("✍️ Edição & Anotação Interativa de Texto (CRUD)",
             "Adicione novas caixas de texto com fontes e cores customizadas, edite textos anotados "
             "existentes na folha, realce trechos importantes com Marca-Texto real e insira assinaturas "
             "digitais ou carimbos transparentes com facilidade."),
            ("🧹 Borracha Digital & Apagamento Seguro",
             "Apague anotações ou cubra conteúdos confidenciais de forma limpa, precisa e permanente "
             "com a ferramenta retangular de Borracha Digital."),
            ("✂️ Divisão, Separação & Exportação de Páginas",
             "Separe cada página em PDFs individuais em lote, extraia intervalos específicos para um novo "
             "PDF consolidado, exporte páginas como imagens de alta resolução (150 ou 300 DPI) e gire "
             "folhas permanentemente."),
            ("⚡ Visualização Fluida, Abas & Miniaturas",
             "Navegação com múltiplas abas independentes, zoom dinâmico contínuo de 20% a 500%, ajuste à "
             "largura ou página inteira, miniaturas geradas em segundo plano e índice estruturado (TOC)."),
            ("🔎 OCR & Imagens Embutidas",
             "Converta páginas digitalizadas ou imagens dentro do PDF em texto usando Windows OCR nativo "
             "(ou Tesseract), torne PDFs pesquisáveis, substitua imagens no mesmo local, extraia para disco "
             "ou substitua a área por texto editável com fonte e cor personalizadas."),
            ("🗂️ Instância Única com Múltiplas Abas",
             "Ao abrir outro ficheiro PDF no Windows, ele é aberto automaticamente numa nova aba da janela "
             "já ativa (ou foca a aba caso o ficheiro já esteja aberto), com cache LRU de páginas para "
             "navegação rápida."),
            ("🌙 Modos de Leitura para Conforto Visual",
             "Alterne instantaneamente entre Modo Claro, Modo Escuro e Modo Sépia dedicado — todos "
             "construídos com neutros matizados e contraste elevado."),
            ("🔍 Busca Textual & Impressão Integrada",
             "Localize termos e palavras instantaneamente com realce visual em tempo real na página e "
             "imprima com seleção completa de páginas e intervalos."),
        ]

        for title, desc in features:
            card = QFrame()
            card.setObjectName("aboutCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(12, 10, 12, 10)
            card_layout.setSpacing(4)

            lbl_t = QLabel(title)
            lbl_t.setStyleSheet("font-weight: bold; font-size: 13px; color: #2563eb;")
            card_layout.addWidget(lbl_t)

            lbl_d = QLabel(desc)
            lbl_d.setWordWrap(True)
            lbl_d.setStyleSheet("font-size: 12px; line-height: 130%;")
            card_layout.addWidget(lbl_d)

            vbox.addWidget(card)

        # Card de Assinatura do Desenvolvedor
        sig_card = QFrame()
        sig_card.setObjectName("signatureCard")
        sig_layout = QVBoxLayout(sig_card)
        sig_layout.setContentsMargins(14, 12, 14, 12)
        sig_layout.setSpacing(4)
        sig_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_sig = QLabel("❤️ feito pelo hardjunior com carinho ❤️")
        lbl_sig.setObjectName("signatureText")
        lbl_sig.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sig_layout.addWidget(lbl_sig)

        lbl_sub_sig = QLabel("Desenvolvido com carinho e dedicação para proporcionar liberdade e produtividade total.")
        lbl_sub_sig.setObjectName("signatureSub")
        lbl_sub_sig.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sig_layout.addWidget(lbl_sub_sig)

        vbox.addWidget(sig_card)

        scroll.setWidget(container)
        return scroll

    def _create_shortcuts_tab(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        vbox = QVBoxLayout(container)
        vbox.setContentsMargins(12, 12, 12, 12)
        vbox.setSpacing(10)

        shortcuts_html = """
        <style>
          table { width: 100%; border-collapse: separate; border-spacing: 0 4px; font-family: 'Segoe UI', Arial, sans-serif; }
          th { text-align: left; padding: 7px 10px; background: rgba(37,99,235,0.15); color: #2563eb; font-size: 13px; font-weight: bold; border-radius: 4px; }
          td { padding: 5px 10px; border-bottom: 1px solid rgba(148,163,184,0.25); font-size: 12px; }
          kbd { background-color: #e2e8f0; color: #0f172a; border: 1px solid #cbd5e1; border-radius: 4px; padding: 2px 7px; font-family: 'Consolas', 'Courier New', monospace; font-weight: bold; font-size: 11px; }
        </style>
        <table>
          <tr><th colspan='2'>📂 Arquivo e Gerenciamento de Abas</th></tr>
          <tr><td width='40%'><kbd>Ctrl</kbd> + <kbd>N</kbd></td><td>Criar Novo Arquivo PDF (Construtor completo)</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>T</kbd></td><td>Abrir nova aba de documento</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>O</kbd></td><td>Abrir arquivo(s) PDF existente(s)</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>S</kbd></td><td>Salvar alterações no documento</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>S</kbd></td><td>Salvar cópia do arquivo como...</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>P</kbd></td><td>Imprimir documento (física ou virtual)</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>D</kbd></td><td>Exibir propriedades e metadados detalhados</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>W</kbd></td><td>Fechar aba ativa no momento</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>W</kbd></td><td>Fechar todas as abas abertas</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Q</kbd></td><td>Sair e encerrar o aplicativo</td></tr>

          <tr><th colspan='2'>📄 Criação e Gestão de Páginas</th></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>N</kbd></td><td>Inserir nova página de texto no documento</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>P</kbd></td><td>Importar páginas de outro arquivo PDF</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>I</kbd></td><td>Importar imagens como novas páginas</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>J</kbd></td><td>Juntar vários PDFs e imagens num único arquivo</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>E</kbd></td><td>Separar todas as folhas para uma pasta, de uma vez</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>E</kbd></td><td>Separar / dividir páginas ou exportar em imagem</td></tr>
          <tr><td><kbd>Delete</kbd></td><td>Excluir permanentemente a página atual</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>R</kbd></td><td>Girar visualização 90° no sentido horário</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>R</kbd></td><td>Girar visualização 90° no sentido anti-horário</td></tr>

          <tr><th colspan='2'>🧭 Navegação e Abas</th></tr>
          <tr><td><kbd>Page Down</kbd> ou <kbd>Seta ↓</kbd></td><td>Avançar para a próxima página</td></tr>
          <tr><td><kbd>Page Up</kbd> ou <kbd>Seta ↑</kbd></td><td>Retornar para a página anterior</td></tr>
          <tr><td><kbd>Home</kbd></td><td>Ir para a primeira página do documento</td></tr>
          <tr><td><kbd>End</kbd></td><td>Ir para a última página do documento</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>G</kbd></td><td>Ir diretamente para número de página específico</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Tab</kbd> / <kbd>Ctrl</kbd> + <kbd>PgDown</kbd></td><td>Alternar para a próxima aba de documento</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>Tab</kbd> / <kbd>PgUp</kbd></td><td>Alternar para a aba de documento anterior</td></tr>

          <tr><th colspan='2'>🔍 Visualização, Zoom e Tela</th></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>+</kbd></td><td>Aumentar zoom (+20%)</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>-</kbd></td><td>Reduzir zoom (-20%)</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>0</kbd></td><td>Zoom em 100% (tamanho real da folha)</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>1</kbd></td><td>Ajustar à largura da janela</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>2</kbd></td><td>Ajustar à página inteira</td></tr>
          <tr><td><kbd>F4</kbd></td><td>Mostrar / ocultar painel lateral de miniaturas</td></tr>
          <tr><td><kbd>F11</kbd></td><td>Alternar modo de tela cheia (Fullscreen)</td></tr>

          <tr><th colspan='2'>✍️ Edição, Ferramentas e Busca</th></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>F</kbd></td><td>Abrir barra de busca de texto</td></tr>
          <tr><td><kbd>F3</kbd> ou <kbd>Enter</kbd></td><td>Navegar para a próxima ocorrência localizada</td></tr>
          <tr><td><kbd>Shift</kbd> + <kbd>F3</kbd></td><td>Navegar para a ocorrência localizada anterior</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>C</kbd></td><td>Copiar texto selecionado na página</td></tr>
          <tr><td><kbd>Alt</kbd> + <kbd>1</kbd></td><td>Ativar ferramenta: Selecionar / Visualizar</td></tr>
          <tr><td><kbd>Alt</kbd> + <kbd>2</kbd></td><td>Ativar ferramenta: Inserir Caixa de Texto</td></tr>
          <tr><td><kbd>Alt</kbd> + <kbd>3</kbd></td><td>Ativar ferramenta: Borracha (Apagar Conteúdo)</td></tr>
          <tr><td><kbd>Alt</kbd> + <kbd>4</kbd></td><td>Ativar ferramenta: Marca-Texto</td></tr>
          <tr><td><kbd>Alt</kbd> + <kbd>5</kbd></td><td>Ativar ferramenta: Inserir Assinatura / Imagem</td></tr>
          <tr><td><kbd>Alt</kbd> + <kbd>6</kbd></td><td>Ativar ferramenta: Editar Texto existente</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Z</kbd></td><td>Desfazer a última alteração</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Y</kbd></td><td>Refazer a alteração desfeita</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>O</kbd></td><td>Reconhecer texto (OCR) na página atual</td></tr>
          <tr><td><kbd>Esc</kbd></td><td>Retornar à ferramenta Seleção ou fechar busca</td></tr>

          <tr><th colspan='2'>🎨 Modos de Leitura e Ajuda</th></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>1</kbd></td><td>Ativar Modo Claro</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>2</kbd></td><td>Ativar Modo Escuro (Noturno de Alto Contraste)</td></tr>
          <tr><td><kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>3</kbd></td><td>Ativar Modo Sépia (Conforto de Leitura)</td></tr>
          <tr><td><kbd>F1</kbd></td><td>Abrir esta janela de Sobre e Atalhos</td></tr>
        </table>
        """
        lbl = QLabel(shortcuts_html)
        lbl.setTextFormat(Qt.TextFormat.RichText)
        lbl.setWordWrap(True)
        vbox.addWidget(lbl)

        scroll.setWidget(container)
        return scroll

    def _create_tech_tab(self):
        widget = QWidget()
        vbox = QVBoxLayout(widget)
        vbox.setContentsMargins(16, 16, 16, 16)
        vbox.setSpacing(10)

        grid = QGridLayout()
        grid.setVerticalSpacing(10)
        grid.setHorizontalSpacing(14)

        specs = [
            ("Motor Gráfico PDF:", "PyMuPDF (MuPDF C Engine)"),
            ("Motor OCR:", "Windows.Media.Ocr nativo (fallback: Tesseract)"),
            ("Framework de Interface:", "PyQt6 (Qt 6.6+ GUI Architecture)"),
            ("Linguagem de Programação:", "Python 3.11+ (64-bit)"),
            ("Sistema Operacional:", "Microsoft Windows 10/11"),
            ("Desempenho:", "Cache LRU de páginas + miniaturas em thread"),
            ("Formatos Suportados:", "PDF (.pdf), PNG, JPEG, BMP, WEBP"),
            ("Instância Única:", "IPC local via QLocalServer / QLocalSocket"),
            ("Criado por:", "hardjunior"),
        ]

        for row, (k, v) in enumerate(specs):
            lbl_k = QLabel(k)
            lbl_k.setObjectName("dialogFieldLabel")
            lbl_v = QLabel(v)
            lbl_v.setObjectName("dialogSubHeader")
            grid.addWidget(lbl_k, row, 0)
            grid.addWidget(lbl_v, row, 1)

        vbox.addLayout(grid)
        vbox.addStretch()

        footer_lbl = QLabel(
            "© Leitor e Editor de PDF. Feito com tecnologia aberta e alto padrão de qualidade."
        )
        footer_lbl.setObjectName("dialogHint")
        footer_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vbox.addWidget(footer_lbl)

        return widget


class TextEditDialog(QDialog):
    """Diálogo completo para Adicionar ou Editar texto no PDF (CRUD)"""
    COLOR_MAP = {
        "Preto": (0.0, 0.0, 0.0),
        "Azul Escuro": (0.1, 0.2, 0.7),
        "Vermelho": (0.8, 0.1, 0.1),
        "Verde": (0.1, 0.5, 0.1),
        "Cinza Escuro": (0.3, 0.3, 0.3),
        "Branco": (1.0, 1.0, 1.0),
    }

    FILL_MAP = {
        "Transparente": None,
        "Fundo Branco": (1.0, 1.0, 1.0),
        "Fundo Amarelo Claro": (1.0, 1.0, 0.8),
        "Fundo Azul Claro": (0.9, 0.95, 1.0),
    }

    def __init__(self, initial_text="", initial_size=12, initial_color="Preto", initial_fill="Transparente", is_edit=False, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Editar Texto" if is_edit else "Adicionar Novo Texto ao PDF")
        self.resize(420, 300)
        self.setModal(True)

        layout = QVBoxLayout(self)

        lbl_instruct = QLabel("Digite o texto a ser inserido/modificado:")
        lbl_instruct.setObjectName("dialogSubHeader")
        layout.addWidget(lbl_instruct)

        from PyQt6.QtWidgets import QTextEdit, QSpinBox, QComboBox, QFormLayout
        self.txt_content = QTextEdit()
        self.txt_content.setPlainText(initial_text)
        self.txt_content.setPlaceholderText("Escreva aqui o texto...")
        layout.addWidget(self.txt_content)

        form = QFormLayout()

        # Tamanho da fonte
        self.spin_size = QSpinBox()
        self.spin_size.setRange(6, 72)
        self.spin_size.setValue(int(initial_size))
        form.addRow("Tamanho da Fonte (pt):", self.spin_size)

        # Cor do texto
        self.combo_color = QComboBox()
        self.combo_color.addItems(list(self.COLOR_MAP.keys()))
        if initial_color in self.COLOR_MAP:
            self.combo_color.setCurrentText(initial_color)
        form.addRow("Cor do Texto:", self.combo_color)

        # Fundo do texto
        self.combo_fill = QComboBox()
        self.combo_fill.addItems(list(self.FILL_MAP.keys()))
        if initial_fill in self.FILL_MAP:
            self.combo_fill.setCurrentText(initial_fill)
        form.addRow("Preenchimento de Fundo:", self.combo_fill)

        layout.addLayout(form)

        # Botões
        btn_box = QHBoxLayout()
        btn_box.addStretch()

        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_cancel)

        self.btn_ok = QPushButton("Aplicar Texto" if is_edit else "Inserir Texto")
        self.btn_ok.setObjectName("primaryButton")
        self.btn_ok.clicked.connect(self._on_accept)
        btn_box.addWidget(self.btn_ok)

        layout.addLayout(btn_box)

    def _on_accept(self):
        if not self.txt_content.toPlainText().strip():
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Aviso", "O texto não pode ficar vazio.")
            return
        self.accept()

    def get_data(self):
        text = self.txt_content.toPlainText()
        size = self.spin_size.value()
        color = self.COLOR_MAP.get(self.combo_color.currentText(), (0.0, 0.0, 0.0))
        fill = self.FILL_MAP.get(self.combo_fill.currentText(), None)
        return text, size, color, fill


def parse_page_range(range_str, total_pages):
    """
    Interpreta uma string de intervalo de páginas no formato '1-3, 5, 8'
    Retorna uma lista ordenada de índices 0-indexed (ex: [0, 1, 2, 4, 7]).
    Lança ValueError com mensagem explicativa se houver erro.
    """
    if not range_str or not range_str.strip():
        raise ValueError("O intervalo de páginas não pode estar vazio.")

    pages = []
    tokens = [t.strip() for t in range_str.split(",") if t.strip()]
    if not tokens:
        raise ValueError("Nenhuma página válida especificada.")

    for token in tokens:
        if "-" in token:
            parts = token.split("-")
            if len(parts) != 2:
                raise ValueError(f"Intervalo com formato inválido: '{token}'. Use ex: '1-5'.")
            try:
                start = int(parts[0].strip())
                end = int(parts[1].strip())
            except ValueError:
                raise ValueError(f"Valores não numéricos no intervalo: '{token}'.")

            if start < 1 or end < 1:
                raise ValueError("Os números de página devem ser maiores que zero.")
            if start > total_pages or end > total_pages:
                raise ValueError(f"Página fora dos limites do documento (1 a {total_pages}): '{token}'.")

            step = 1 if start <= end else -1
            for p in range(start, end + step, step):
                idx = p - 1
                if idx not in pages:
                    pages.append(idx)
        else:
            try:
                p = int(token.strip())
            except ValueError:
                raise ValueError(f"Número de página inválido: '{token}'.")

            if p < 1 or p > total_pages:
                raise ValueError(f"Página fora dos limites do documento (1 a {total_pages}): '{p}'.")

            idx = p - 1
            if idx not in pages:
                pages.append(idx)

    if not pages:
        raise ValueError("Nenhuma página selecionada.")
    return sorted(pages)


class SplitPagesDialog(QDialog):
    """Diálogo completo para Separar ou Exportar Páginas do PDF"""
    def __init__(self, total_pages, current_page_idx, parent=None):
        super().__init__(parent)
        self.total_pages = total_pages
        self.current_page_idx = current_page_idx
        self.setWindowTitle("Separar / Exportar Páginas")
        self.resize(520, 500)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        header = QLabel("✂️ Separar ou Exportar Páginas")
        header.setObjectName("dialogHeader")
        layout.addWidget(header)

        # Grupo 1: Seleção de Páginas
        grp_pages = QGroupBox("1. Selecione as Páginas")
        # grp_pages estilizado pelo tema
        vbox_pages = QVBoxLayout(grp_pages)
        vbox_pages.setSpacing(8)

        self.rb_current = QRadioButton(f"Página atual (Página {current_page_idx + 1} de {total_pages})")
        self.rb_current.setChecked(True)
        vbox_pages.addWidget(self.rb_current)

        self.rb_range = QRadioButton("Intervalo específico de páginas:")
        vbox_pages.addWidget(self.rb_range)

        h_range = QHBoxLayout()
        h_range.setContentsMargins(20, 0, 0, 0)
        self.txt_range = QLineEdit()
        self.txt_range.setPlaceholderText(f"Ex: 1-3, 5 (1 a {total_pages})")
        self.txt_range.setEnabled(False)
        self.lbl_range_hint = QLabel(f"Total: {total_pages} páginas")
        self.lbl_range_hint.setObjectName("dialogHint")
        h_range.addWidget(self.txt_range)
        h_range.addWidget(self.lbl_range_hint)
        vbox_pages.addLayout(h_range)

        self.rb_all = QRadioButton(f"Todas as páginas do documento ({total_pages} páginas)")
        vbox_pages.addWidget(self.rb_all)

        self.page_group = QButtonGroup(self)
        self.page_group.addButton(self.rb_current)
        self.page_group.addButton(self.rb_range)
        self.page_group.addButton(self.rb_all)
        self.page_group.buttonToggled.connect(self._on_page_mode_changed)

        layout.addWidget(grp_pages)

        # Grupo 2: Formato e Modo de Saída
        grp_mode = QGroupBox("2. Formato e Modo de Exportação")
        # grp_mode estilizado pelo tema
        vbox_mode = QVBoxLayout(grp_mode)
        vbox_mode.setSpacing(8)

        self.rb_single_pdf = QRadioButton("📄 Salvar em um único arquivo PDF consolidado")
        self.rb_single_pdf.setChecked(True)
        vbox_mode.addWidget(self.rb_single_pdf)

        self.rb_split_multiple = QRadioButton("📑 Separar cada página em um arquivo PDF individual (1 por página)")
        vbox_mode.addWidget(self.rb_split_multiple)

        self.rb_images = QRadioButton("🖼️ Exportar como Imagens de Alta Resolução")
        vbox_mode.addWidget(self.rb_images)

        # Configurações de imagem
        h_img_opts = QHBoxLayout()
        h_img_opts.setContentsMargins(20, 0, 0, 0)
        lbl_img_fmt = QLabel("Formato:")
        self.combo_img_fmt = QComboBox()
        self.combo_img_fmt.addItems(["PNG (.png)", "JPEG (.jpg)"])
        self.combo_img_fmt.setEnabled(False)

        lbl_img_dpi = QLabel("Resolução:")
        self.combo_img_dpi = QComboBox()
        self.combo_img_dpi.addItems(["150 DPI (Equilibrado)", "300 DPI (Alta Definição)"])
        self.combo_img_dpi.setEnabled(False)

        h_img_opts.addWidget(lbl_img_fmt)
        h_img_opts.addWidget(self.combo_img_fmt)
        h_img_opts.addSpacing(10)
        h_img_opts.addWidget(lbl_img_dpi)
        h_img_opts.addWidget(self.combo_img_dpi)
        h_img_opts.addStretch()
        vbox_mode.addLayout(h_img_opts)

        self.mode_group = QButtonGroup(self)
        self.mode_group.addButton(self.rb_single_pdf)
        self.mode_group.addButton(self.rb_split_multiple)
        self.mode_group.addButton(self.rb_images)
        self.mode_group.buttonToggled.connect(self._on_output_mode_changed)

        layout.addWidget(grp_mode)

        # Botões
        layout.addStretch()
        btn_box = QHBoxLayout()
        btn_box.addStretch()

        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_cancel)

        self.btn_export = QPushButton("Exportar...")
        self.btn_export.setObjectName("primaryButton")
        self.btn_export.clicked.connect(self._on_accept)
        btn_box.addWidget(self.btn_export)

        layout.addLayout(btn_box)

    def _on_page_mode_changed(self):
        self.txt_range.setEnabled(self.rb_range.isChecked())
        if self.rb_range.isChecked():
            self.txt_range.setFocus()

    def _on_output_mode_changed(self):
        is_img = self.rb_images.isChecked()
        self.combo_img_fmt.setEnabled(is_img)
        self.combo_img_dpi.setEnabled(is_img)

    def _on_accept(self):
        try:
            self.get_pages()
            self.accept()
        except ValueError as e:
            QMessageBox.warning(self, "Intervalo Inválido", str(e))

    def get_pages(self):
        """Retorna a lista de índices das páginas selecionadas (0-based)"""
        if self.rb_current.isChecked():
            return [self.current_page_idx]
        elif self.rb_all.isChecked():
            return list(range(self.total_pages))
        else:
            return parse_page_range(self.txt_range.text(), self.total_pages)

    def get_output_mode(self):
        """Retorna 'single_pdf', 'split_multiple', ou 'images'"""
        if self.rb_single_pdf.isChecked():
            return "single_pdf"
        elif self.rb_split_multiple.isChecked():
            return "split_multiple"
        else:
            return "images"

    def get_image_options(self):
        fmt = "png" if "PNG" in self.combo_img_fmt.currentText() else "jpg"
        dpi = 300 if "300" in self.combo_img_dpi.currentText() else 150
        return fmt, dpi


class ImportPdfDialog(QDialog):
    """Diálogo para Importar Páginas de outro Arquivo PDF"""
    def __init__(self, current_page_idx, total_pages, default_file="", parent=None):
        super().__init__(parent)
        self.current_page_idx = current_page_idx
        self.total_pages = total_pages
        self.selected_file = default_file
        self.src_total_pages = 0

        self.setWindowTitle("Importar Páginas de Arquivo PDF")
        self.resize(520, 440)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        header = QLabel("➕ Importar Páginas de Arquivo PDF")
        header.setObjectName("dialogHeader")
        layout.addWidget(header)

        # 1. Arquivo de Origem
        grp_file = QGroupBox("1. Selecione o Arquivo PDF")
        # grp_file estilizado pelo tema
        vbox_file = QVBoxLayout(grp_file)

        h_file = QHBoxLayout()
        self.txt_file = QLineEdit()
        self.txt_file.setReadOnly(True)
        self.txt_file.setPlaceholderText("Clique no botão ao lado para escolher o PDF...")
        h_file.addWidget(self.txt_file)

        btn_browse = QPushButton("Procurar...")
        btn_browse.clicked.connect(self._browse_file)
        h_file.addWidget(btn_browse)
        vbox_file.addLayout(h_file)

        self.lbl_src_info = QLabel("Nenhum arquivo selecionado.")
        self.lbl_src_info.setObjectName("dialogHint")
        vbox_file.addWidget(self.lbl_src_info)

        layout.addWidget(grp_file)

        # 2. Páginas a Importar
        self.grp_src_pages = QGroupBox("2. Páginas a Importar")
        # grp_src_pages estilizado pelo tema
        vbox_src_pages = QVBoxLayout(self.grp_src_pages)

        self.rb_all_src = QRadioButton("Todas as páginas do arquivo de origem")
        self.rb_all_src.setChecked(True)
        vbox_src_pages.addWidget(self.rb_all_src)

        self.rb_range_src = QRadioButton("Intervalo específico de páginas:")
        vbox_src_pages.addWidget(self.rb_range_src)

        h_src_range = QHBoxLayout()
        h_src_range.setContentsMargins(20, 0, 0, 0)
        self.txt_src_range = QLineEdit()
        self.txt_src_range.setPlaceholderText("Ex: 1-3, 5")
        self.txt_src_range.setEnabled(False)
        h_src_range.addWidget(self.txt_src_range)
        vbox_src_pages.addLayout(h_src_range)

        self.src_page_group = QButtonGroup(self)
        self.src_page_group.addButton(self.rb_all_src)
        self.src_page_group.addButton(self.rb_range_src)
        self.src_page_group.buttonToggled.connect(lambda: self.txt_src_range.setEnabled(self.rb_range_src.isChecked()))

        layout.addWidget(self.grp_src_pages)

        # 3. Posição de Inserção
        grp_pos = QGroupBox("3. Posição de Inserção no Documento Atual")
        # grp_pos estilizado pelo tema
        vbox_pos = QVBoxLayout(grp_pos)

        if total_pages > 0:
            self.rb_after = QRadioButton(f"Depois da página atual (Página {current_page_idx + 1})")
            self.rb_after.setChecked(True)
            vbox_pos.addWidget(self.rb_after)

            self.rb_before = QRadioButton(f"Antes da página atual (Página {current_page_idx + 1})")
            vbox_pos.addWidget(self.rb_before)

            self.rb_start = QRadioButton("No início do documento (Página 1)")
            vbox_pos.addWidget(self.rb_start)

            self.rb_end = QRadioButton(f"No final do documento (após a Página {total_pages})")
            vbox_pos.addWidget(self.rb_end)
        else:
            self.rb_start = QRadioButton("Novo documento (início)")
            self.rb_start.setChecked(True)
            vbox_pos.addWidget(self.rb_start)
            self.rb_after = None
            self.rb_before = None
            self.rb_end = None

        layout.addWidget(grp_pos)

        # Botões
        layout.addStretch()
        btn_box = QHBoxLayout()
        btn_box.addStretch()

        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_cancel)

        self.btn_import = QPushButton("Importar Páginas")
        self.btn_import.setObjectName("primaryButton")
        self.btn_import.clicked.connect(self._on_accept)
        btn_box.addWidget(self.btn_import)

        layout.addLayout(btn_box)

        if default_file:
            self._set_file(default_file)

    def _browse_file(self):
        fpath, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Arquivo PDF para Importar", "", "Arquivos PDF (*.pdf)"
        )
        if fpath:
            self._set_file(fpath)

    def _set_file(self, fpath):
        try:
            doc = pymupdf.open(fpath)
            self.src_total_pages = len(doc)
            doc.close()
            self.selected_file = fpath
            self.txt_file.setText(fpath)
            self.lbl_src_info.setText(f"✓ Arquivo válido com {self.src_total_pages} página(s).")
            self.lbl_src_info.setStyleSheet("color: #22c55e; font-weight: bold;")
            self.rb_all_src.setText(f"Todas as páginas do arquivo de origem ({self.src_total_pages} páginas)")
            self.txt_src_range.setPlaceholderText(f"Ex: 1-{min(3, self.src_total_pages)} (1 a {self.src_total_pages})")
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Abrir Arquivo", f"Não foi possível ler o PDF selecionado:\n{e}")
            self.selected_file = ""
            self.src_total_pages = 0
            self.txt_file.clear()
            self.lbl_src_info.setText("Nenhum arquivo válido selecionado.")
            self.lbl_src_info.setStyleSheet("color: #ef4444; font-weight: bold;")

    def _on_accept(self):
        if not self.selected_file or not os.path.exists(self.selected_file):
            QMessageBox.warning(self, "Aviso", "Por favor, selecione um arquivo PDF de origem válido.")
            return

        try:
            self.get_pages_to_import()
            self.accept()
        except ValueError as e:
            QMessageBox.warning(self, "Intervalo Inválido", str(e))

    def get_pages_to_import(self):
        """Retorna lista de páginas (0-based) a importar, ou None para todas"""
        if self.rb_all_src.isChecked():
            return None
        return parse_page_range(self.txt_src_range.text(), self.src_total_pages)

    def get_target_insert_index(self):
        """Retorna a posição 0-based no documento onde inserir"""
        if self.total_pages == 0:
            return 0
        if self.rb_before and self.rb_before.isChecked():
            return self.current_page_idx
        elif self.rb_start and self.rb_start.isChecked():
            return 0
        elif self.rb_end and self.rb_end.isChecked():
            return self.total_pages
        else:
            return self.current_page_idx + 1

    def get_data(self):
        return self.selected_file, self.get_pages_to_import(), self.get_target_insert_index()


class ImportImageDialog(QDialog):
    """Diálogo para Importar uma ou mais Imagens como Novas Páginas do PDF"""
    def __init__(self, current_page_idx, total_pages, default_images=None, parent=None):
        super().__init__(parent)
        self.current_page_idx = current_page_idx
        self.total_pages = total_pages
        self.image_paths = list(default_images) if default_images else []

        self.setWindowTitle("Importar Imagem como Nova Página")
        self.resize(540, 480)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        header = QLabel("🖼️ Importar Imagem como Nova Página")
        header.setObjectName("dialogHeader")
        layout.addWidget(header)

        # 1. Imagens Selecionadas
        grp_images = QGroupBox("1. Selecione as Imagens")
        # grp_images estilizado pelo tema
        vbox_imgs = QVBoxLayout(grp_images)

        self.list_widget = QListWidget()
        self.list_widget.setFixedHeight(120)
        vbox_imgs.addWidget(self.list_widget)

        h_btn = QHBoxLayout()
        btn_add = QPushButton("➕ Adicionar Imagens...")
        btn_add.clicked.connect(self._add_images)
        h_btn.addWidget(btn_add)

        btn_rem = QPushButton("🗑️ Remover Selecionada")
        btn_rem.clicked.connect(self._remove_selected)
        h_btn.addWidget(btn_rem)

        btn_clear = QPushButton("Limpar Lista")
        btn_clear.clicked.connect(self._clear_list)
        h_btn.addWidget(btn_clear)
        vbox_imgs.addLayout(h_btn)

        self.lbl_img_count = QLabel("0 imagem(ns) selecionada(s).")
        self.lbl_img_count.setObjectName("dialogHint")
        vbox_imgs.addWidget(self.lbl_img_count)

        layout.addWidget(grp_images)

        # 2. Posição de Inserção
        grp_pos = QGroupBox("2. Posição de Inserção no Documento")
        # grp_pos estilizado pelo tema
        vbox_pos = QVBoxLayout(grp_pos)

        if total_pages > 0:
            self.rb_after = QRadioButton(f"Depois da página atual (Página {current_page_idx + 1})")
            self.rb_after.setChecked(True)
            vbox_pos.addWidget(self.rb_after)

            self.rb_before = QRadioButton(f"Antes da página atual (Página {current_page_idx + 1})")
            vbox_pos.addWidget(self.rb_before)

            self.rb_start = QRadioButton("No início do documento (Página 1)")
            vbox_pos.addWidget(self.rb_start)

            self.rb_end = QRadioButton(f"No final do documento (após a Página {total_pages})")
            vbox_pos.addWidget(self.rb_end)
        else:
            self.rb_start = QRadioButton("Criar novo documento com a(s) imagem(ns)")
            self.rb_start.setChecked(True)
            vbox_pos.addWidget(self.rb_start)
            self.rb_after = None
            self.rb_before = None
            self.rb_end = None

        layout.addWidget(grp_pos)

        # 3. Formato da Página
        grp_fmt = QGroupBox("3. Dimensões da Página")
        # grp_fmt estilizado pelo tema
        vbox_fmt = QVBoxLayout(grp_fmt)

        self.rb_a4 = QRadioButton("Ajustar à folha A4 padrão (centralizado com margens, retrato/paisagem automático)")
        self.rb_a4.setChecked(True)
        vbox_fmt.addWidget(self.rb_a4)

        self.rb_orig = QRadioButton("Manter dimensões e proporção original da imagem (1:1)")
        vbox_fmt.addWidget(self.rb_orig)

        layout.addWidget(grp_fmt)

        # Botões
        layout.addStretch()
        btn_box = QHBoxLayout()
        btn_box.addStretch()

        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_cancel)

        self.btn_import = QPushButton("Inserir Página(s)")
        self.btn_import.setObjectName("primaryButton")
        self.btn_import.clicked.connect(self._on_accept)
        btn_box.addWidget(self.btn_import)

        layout.addLayout(btn_box)

        self._refresh_list()

    def _add_images(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Selecionar Imagens", "",
            "Imagens (*.png *.jpg *.jpeg *.bmp *.webp);;Todos os Arquivos (*)"
        )
        if files:
            for f in files:
                if f not in self.image_paths:
                    self.image_paths.append(f)
            self._refresh_list()

    def _remove_selected(self):
        selected_items = self.list_widget.selectedItems()
        for item in selected_items:
            path = item.text()
            if path in self.image_paths:
                self.image_paths.remove(path)
        self._refresh_list()

    def _clear_list(self):
        self.image_paths.clear()
        self._refresh_list()

    def _refresh_list(self):
        self.list_widget.clear()
        for p in self.image_paths:
            self.list_widget.addItem(p)
        count = len(self.image_paths)
        self.lbl_img_count.setText(f"{count} imagem(ns) selecionada(s).")
        if count > 0:
            self.lbl_img_count.setStyleSheet("color: #22c55e; font-weight: bold;")
        else:
            self.lbl_img_count.setStyleSheet("")
        self.lbl_img_count.setObjectName("dialogHint")

    def _on_accept(self):
        if not self.image_paths:
            QMessageBox.warning(self, "Aviso", "Por favor, adicione pelo menos uma imagem.")
            return
        self.accept()

    def get_target_insert_index(self):
        if self.total_pages == 0:
            return 0
        if self.rb_before and self.rb_before.isChecked():
            return self.current_page_idx
        elif self.rb_start and self.rb_start.isChecked():
            return 0
        elif self.rb_end and self.rb_end.isChecked():
            return self.total_pages
        else:
            return self.current_page_idx + 1

    def get_data(self):
        fit_to_a4 = self.rb_a4.isChecked()
        return self.image_paths, self.get_target_insert_index(), fit_to_a4


def add_text_pages_to_doc(doc, text, title="", orientation="portrait", font_size=12, text_color=(0, 0, 0), bg_color=None, align_code=pymupdf.TEXT_ALIGN_LEFT, insert_pos=None):
    """
    Insere páginas com texto formatado no documento pymupdf.
    Se o texto for longo e não couber em uma única página, divide automaticamente
    em páginas subsequentes. Retorna o número de páginas criadas.
    """
    if insert_pos is None:
        insert_pos = len(doc)
    page_w, page_h = (595.28, 841.89) if orientation == 'portrait' else (841.89, 595.28)
    margin_x, margin_y = 54.0, 54.0
    
    paragraphs = text.split('\n')
    pages_created = 0

    p = doc.new_page(pno=insert_pos + pages_created, width=page_w, height=page_h)
    pages_created += 1
    if bg_color and bg_color != (1.0, 1.0, 1.0):
        p.draw_rect(p.rect, color=None, fill=bg_color)

    curr_y = margin_y
    if title and title.strip():
        title_h = 32.0
        title_rect = pymupdf.Rect(margin_x, curr_y, page_w - margin_x, curr_y + title_h)
        p.insert_textbox(title_rect, title.strip(), fontsize=18, fontname='helv', color=text_color, align=pymupdf.TEXT_ALIGN_CENTER)
        curr_y += title_h + 8.0
        p.draw_line(pymupdf.Point(margin_x, curr_y), pymupdf.Point(page_w - margin_x, curr_y), color=(0.7, 0.7, 0.7), width=1)
        curr_y += 16.0

    text_rect = pymupdf.Rect(margin_x, curr_y, page_w - margin_x, page_h - margin_y)
    
    # Tenta inserir todo o texto
    res = p.insert_textbox(text_rect, text, fontsize=font_size, fontname='helv', color=text_color, align=align_code)
    if res >= 0:
        return pages_created

    # Se transbordou, remove a página de rascunho e insere dividindo por parágrafos
    doc.delete_page(insert_pos + pages_created - 1)
    pages_created -= 1

    p = doc.new_page(pno=insert_pos + pages_created, width=page_w, height=page_h)
    pages_created += 1
    if bg_color and bg_color != (1.0, 1.0, 1.0):
        p.draw_rect(p.rect, color=None, fill=bg_color)

    curr_y = margin_y
    if title and title.strip():
        title_h = 32.0
        title_rect = pymupdf.Rect(margin_x, curr_y, page_w - margin_x, curr_y + title_h)
        p.insert_textbox(title_rect, title.strip(), fontsize=18, fontname='helv', color=text_color, align=pymupdf.TEXT_ALIGN_CENTER)
        curr_y += title_h + 8.0
        p.draw_line(pymupdf.Point(margin_x, curr_y), pymupdf.Point(page_w - margin_x, curr_y), color=(0.7, 0.7, 0.7), width=1)
        curr_y += 16.0

    accumulated = []
    for para in paragraphs:
        test_content = '\n'.join(accumulated + [para])
        text_rect = pymupdf.Rect(margin_x, curr_y, page_w - margin_x, page_h - margin_y)
        test_doc = pymupdf.open()
        test_p = test_doc.new_page(width=page_w, height=page_h)
        fits = test_p.insert_textbox(text_rect, test_content, fontsize=font_size, fontname='helv', align=align_code) >= 0
        test_doc.close()
        if fits:
            accumulated.append(para)
        else:
            if accumulated:
                p.insert_textbox(text_rect, '\n'.join(accumulated), fontsize=font_size, fontname='helv', color=text_color, align=align_code)
            p = doc.new_page(pno=insert_pos + pages_created, width=page_w, height=page_h)
            pages_created += 1
            if bg_color and bg_color != (1.0, 1.0, 1.0):
                p.draw_rect(p.rect, color=None, fill=bg_color)
            curr_y = margin_y
            accumulated = [para]

    if accumulated:
        text_rect = pymupdf.Rect(margin_x, curr_y, page_w - margin_x, page_h - margin_y)
        p.insert_textbox(text_rect, '\n'.join(accumulated), fontsize=font_size, fontname='helv', color=text_color, align=align_code)
    
    return pages_created


class AddTextPageDialog(QDialog):
    """Diálogo para configurar e adicionar uma nova página de texto ao PDF"""
    COLOR_MAP = {
        "Preto": (0.0, 0.0, 0.0),
        "Azul Escuro": (0.1, 0.2, 0.7),
        "Vermelho": (0.8, 0.1, 0.1),
        "Verde": (0.1, 0.5, 0.1),
        "Cinza Escuro": (0.3, 0.3, 0.3),
    }

    BG_COLOR_MAP = {
        "Branco": (1.0, 1.0, 1.0),
        "Amarelo Claro": (1.0, 1.0, 0.85),
        "Azul Suave": (0.92, 0.96, 1.0),
        "Creme / Sépia": (0.98, 0.95, 0.88),
        "Cinza Claro": (0.95, 0.95, 0.95),
    }

    ALIGN_MAP = {
        "Esquerda": pymupdf.TEXT_ALIGN_LEFT,
        "Centralizado": pymupdf.TEXT_ALIGN_CENTER,
        "Direita": pymupdf.TEXT_ALIGN_RIGHT,
        "Justificado": pymupdf.TEXT_ALIGN_JUSTIFY,
    }

    def __init__(self, current_page_idx=0, total_pages=0, show_position=False, parent=None):
        super().__init__(parent)
        self.current_page_idx = current_page_idx
        self.total_pages = total_pages
        self.show_position = show_position

        self.setWindowTitle("Adicionar Nova Página de Texto")
        self.resize(540, 520)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        header = QLabel("✍️ Adicionar Página de Texto")
        header.setObjectName("dialogHeader")
        layout.addWidget(header)

        # 1. Título e Conteúdo
        grp_content = QGroupBox("1. Conteúdo da Página")
        vbox_content = QVBoxLayout(grp_content)

        lbl_t = QLabel("Título da Página (opcional):")
        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("Ex: Relatório de Atividades, Termo de Declaração...")
        vbox_content.addWidget(lbl_t)
        vbox_content.addWidget(self.txt_title)

        lbl_c = QLabel("Texto da Página:")
        self.txt_content = QTextEdit()
        self.txt_content.setPlaceholderText("Digite ou cole aqui o texto que será incluído na página...")
        vbox_content.addWidget(lbl_c)
        vbox_content.addWidget(self.txt_content)

        layout.addWidget(grp_content)

        # 2. Formatação
        grp_fmt = QGroupBox("2. Formatação e Layout da Folha (A4)")
        form = QFormLayout(grp_fmt)

        self.spin_size = QSpinBox()
        self.spin_size.setRange(8, 48)
        self.spin_size.setValue(12)
        form.addRow("Tamanho da Fonte:", self.spin_size)

        self.combo_orient = QComboBox()
        self.combo_orient.addItems(["Retrato (Vertical A4)", "Paisagem (Horizontal A4)"])
        form.addRow("Orientação da Página:", self.combo_orient)

        self.combo_align = QComboBox()
        self.combo_align.addItems(list(self.ALIGN_MAP.keys()))
        form.addRow("Alinhamento do Texto:", self.combo_align)

        self.combo_color = QComboBox()
        self.combo_color.addItems(list(self.COLOR_MAP.keys()))
        form.addRow("Cor do Texto:", self.combo_color)

        self.combo_bg = QComboBox()
        self.combo_bg.addItems(list(self.BG_COLOR_MAP.keys()))
        form.addRow("Cor de Fundo da Folha:", self.combo_bg)

        layout.addWidget(grp_fmt)

        # 3. Posição (se aplicável)
        if show_position and total_pages > 0:
            grp_pos = QGroupBox("3. Posição de Inserção no Documento")
            vbox_pos = QVBoxLayout(grp_pos)

            self.rb_after = QRadioButton(f"Depois da página atual (Página {current_page_idx + 1})")
            self.rb_after.setChecked(True)
            vbox_pos.addWidget(self.rb_after)

            self.rb_before = QRadioButton(f"Antes da página atual (Página {current_page_idx + 1})")
            vbox_pos.addWidget(self.rb_before)

            self.rb_start = QRadioButton("No início do documento (Página 1)")
            vbox_pos.addWidget(self.rb_start)

            self.rb_end = QRadioButton(f"No final do documento (após a Página {total_pages})")
            vbox_pos.addWidget(self.rb_end)

            layout.addWidget(grp_pos)
        else:
            self.rb_after = None
            self.rb_before = None
            self.rb_start = None
            self.rb_end = None

        # Botões
        layout.addStretch()
        btn_box = QHBoxLayout()
        btn_box.addStretch()

        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_cancel)

        self.btn_ok = QPushButton("Adicionar Página")
        self.btn_ok.setObjectName("primaryButton")
        self.btn_ok.clicked.connect(self._on_accept)
        btn_box.addWidget(self.btn_ok)

        layout.addLayout(btn_box)

    def _on_accept(self):
        if not self.txt_content.toPlainText().strip() and not self.txt_title.text().strip():
            QMessageBox.warning(self, "Aviso", "Por favor, digite algum título ou texto para a página.")
            return
        self.accept()

    def get_target_insert_index(self):
        if self.total_pages == 0:
            return 0
        if self.rb_before and self.rb_before.isChecked():
            return self.current_page_idx
        elif self.rb_start and self.rb_start.isChecked():
            return 0
        elif self.rb_end and self.rb_end.isChecked():
            return self.total_pages
        else:
            return self.current_page_idx + 1

    def get_data(self):
        title = self.txt_title.text().strip()
        content = self.txt_content.toPlainText()
        size = self.spin_size.value()
        orientation = "landscape" if "Paisagem" in self.combo_orient.currentText() else "portrait"
        align_code = self.ALIGN_MAP.get(self.combo_align.currentText(), pymupdf.TEXT_ALIGN_LEFT)
        color = self.COLOR_MAP.get(self.combo_color.currentText(), (0.0, 0.0, 0.0))
        bg_color = self.BG_COLOR_MAP.get(self.combo_bg.currentText(), (1.0, 1.0, 1.0))
        target_pos = self.get_target_insert_index()
        return title, content, size, orientation, color, bg_color, align_code, target_pos


class CreatePdfDialog(QDialog):
    """Diálogo completo para Criar Novo Arquivo PDF combinando PDFs, imagens e textos"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Criador de Documentos PDF")
        self.resize(680, 580)
        self.setModal(True)

        self.items = []  # Lista de itens a serem incluídos no PDF
        self.created_doc = None
        self.created_file_path = None
        self.document_title = "Novo Documento"

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Header
        h_layout = QHBoxLayout()
        icon_lbl = QLabel("📄✨")
        icon_lbl.setStyleSheet("font-size: 34px; margin-right: 8px;")
        h_layout.addWidget(icon_lbl)

        v_head = QVBoxLayout()
        v_head.setSpacing(2)
        lbl_head = QLabel("Criar Novo Arquivo PDF")
        lbl_head.setObjectName("dialogHeader")
        lbl_head.setStyleSheet("font-size: 18px; font-weight: bold; margin: 0;")
        v_head.addWidget(lbl_head)

        lbl_sub = QLabel("Combine páginas de outros PDFs, imagens em alta definição e novas páginas com texto.")
        lbl_sub.setObjectName("dialogSubHeader")
        v_head.addWidget(lbl_sub)
        h_layout.addLayout(v_head)
        h_layout.addStretch()
        layout.addLayout(h_layout)

        # Lista de Itens
        grp_list = QGroupBox("Páginas e Elementos do Novo Documento (em ordem)")
        vbox_list = QVBoxLayout(grp_list)

        self.list_widget = QListWidget()
        self.list_widget.setObjectName("queueList")
        self.list_widget.setMinimumHeight(180)
        vbox_list.addWidget(self.list_widget)

        # Barra de ferramentas de adição e ordenação
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)

        btn_add_pdf = QPushButton("➕ Adicionar PDF...")
        btn_add_pdf.setToolTip("Adicionar páginas de um arquivo PDF existente")
        btn_add_pdf.clicked.connect(self._add_pdf_pages)
        btn_layout.addWidget(btn_add_pdf)

        btn_add_img = QPushButton("🖼️ Adicionar Imagens...")
        btn_add_img.setToolTip("Adicionar imagens como páginas")
        btn_add_img.clicked.connect(self._add_images)
        btn_layout.addWidget(btn_add_img)

        btn_add_txt = QPushButton("✍️ Adicionar Texto...")
        btn_add_txt.setToolTip("Criar uma nova página com texto e formatação")
        btn_add_txt.clicked.connect(self._add_text_page)
        btn_layout.addWidget(btn_add_txt)

        btn_layout.addStretch()

        btn_up = QPushButton("⬆️")
        btn_up.setToolTip("Mover elemento selecionado para cima")
        btn_up.setFixedWidth(34)
        btn_up.clicked.connect(self._move_up)
        btn_layout.addWidget(btn_up)

        btn_down = QPushButton("⬇️")
        btn_down.setToolTip("Mover elemento selecionado para baixo")
        btn_down.setFixedWidth(34)
        btn_down.clicked.connect(self._move_down)
        btn_layout.addWidget(btn_down)

        btn_del = QPushButton("🗑️")
        btn_del.setToolTip("Remover elemento selecionado")
        btn_del.setFixedWidth(34)
        btn_del.clicked.connect(self._remove_selected)
        btn_layout.addWidget(btn_del)

        btn_clear = QPushButton("Limpar")
        btn_clear.setToolTip("Limpar toda a lista")
        btn_clear.clicked.connect(self._clear_all)
        btn_layout.addWidget(btn_clear)

        vbox_list.addLayout(btn_layout)

        self.lbl_summary = QLabel("Nenhum item adicionado. Adicione páginas PDF, imagens ou textos.")
        self.lbl_summary.setObjectName("dialogHint")
        vbox_list.addWidget(self.lbl_summary)

        layout.addWidget(grp_list)

        # Metadados
        grp_meta = QGroupBox("Metadados do Arquivo (Opcional)")
        form_meta = QFormLayout(grp_meta)

        self.txt_title = QLineEdit("Novo Documento")
        form_meta.addRow("Título do PDF:", self.txt_title)

        self.txt_author = QLineEdit("hardjunior")
        form_meta.addRow("Autor / Criador:", self.txt_author)

        layout.addWidget(grp_meta)

        # Botões de Ação
        layout.addStretch()
        action_box = QHBoxLayout()

        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(self.reject)
        action_box.addWidget(btn_cancel)

        action_box.addStretch()

        btn_save_as = QPushButton("💾 Salvar em Disco Como...")
        btn_save_as.setObjectName("secondaryButton")
        btn_save_as.clicked.connect(self._on_save_as)
        action_box.addWidget(btn_save_as)

        btn_create_open = QPushButton("🚀 Criar e Abrir no Editor")
        btn_create_open.setObjectName("primaryButton")
        btn_create_open.clicked.connect(self._on_create_and_open)
        action_box.addWidget(btn_create_open)

        layout.addLayout(action_box)

    def _add_pdf_pages(self):
        fpath, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Arquivo PDF", "", "Arquivos PDF (*.pdf)"
        )
        if not fpath:
            return

        try:
            doc = pymupdf.open(fpath)
            total_p = len(doc)
            doc.close()

            if total_p == 0:
                QMessageBox.warning(self, "Aviso", "O arquivo PDF selecionado está vazio.")
                return

            dlg = ImportPdfDialog(current_page_idx=0, total_pages=0, default_file=fpath, parent=self)
            # Desabilita posição de inserção no diálogo pois será posicionado na fila
            if dlg.exec() == ImportPdfDialog.DialogCode.Accepted:
                _, pages_to_import, _ = dlg.get_data()
                item = {
                    "type": "pdf",
                    "path": fpath,
                    "name": os.path.basename(fpath),
                    "pages": pages_to_import,
                    "page_count": len(pages_to_import) if pages_to_import else total_p,
                }
                self.items.append(item)
                self._refresh_list()
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Abrir PDF", f"Falha ao ler o arquivo PDF:\n{e}")

    def _add_images(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Selecionar Imagens", "",
            "Imagens (*.png *.jpg *.jpeg *.bmp *.webp);;Todos os Arquivos (*)"
        )
        if not files:
            return

        reply = QMessageBox.question(
            self, "Formato das Páginas de Imagem",
            "Deseja ajustar as imagens à folha padrão A4 com margens proporcionais?\n\n"
            "• Sim: Ajusta proporcionalmente na folha A4 (recomendado para impressão/leitura).\n"
            "• Não: Mantém dimensões e proporção original da imagem (1:1).",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        fit_a4 = (reply == QMessageBox.StandardButton.Yes)

        item = {
            "type": "image",
            "paths": files,
            "fit_a4": fit_a4,
            "page_count": len(files),
        }
        self.items.append(item)
        self._refresh_list()

    def _add_text_page(self):
        dlg = AddTextPageDialog(parent=self, show_position=False)
        if dlg.exec() == AddTextPageDialog.DialogCode.Accepted:
            title, content, size, orient, color, bg_color, align_code, _ = dlg.get_data()
            lines = [l for l in content.split('\n') if l.strip()]
            item = {
                "type": "text",
                "title": title,
                "content": content,
                "font_size": size,
                "orientation": orient,
                "color": color,
                "bg_color": bg_color,
                "align_code": align_code,
                "lines_count": len(lines),
                "page_count": 1,
            }
            self.items.append(item)
            self._refresh_list()

    def _move_up(self):
        curr_row = self.list_widget.currentRow()
        if curr_row > 0:
            self.items[curr_row], self.items[curr_row - 1] = self.items[curr_row - 1], self.items[curr_row]
            self._refresh_list()
            self.list_widget.setCurrentRow(curr_row - 1)

    def _move_down(self):
        curr_row = self.list_widget.currentRow()
        if 0 <= curr_row < len(self.items) - 1:
            self.items[curr_row], self.items[curr_row + 1] = self.items[curr_row + 1], self.items[curr_row]
            self._refresh_list()
            self.list_widget.setCurrentRow(curr_row + 1)

    def _remove_selected(self):
        curr_row = self.list_widget.currentRow()
        if 0 <= curr_row < len(self.items):
            self.items.pop(curr_row)
            self._refresh_list()

    def _clear_all(self):
        if self.items:
            self.items.clear()
            self._refresh_list()

    def _refresh_list(self):
        self.list_widget.clear()
        total_pages = 0

        for idx, item in enumerate(self.items):
            itype = item["type"]
            if itype == "pdf":
                p_desc = "Todas as páginas" if item["pages"] is None else f"Páginas: {', '.join(str(p+1) for p in item['pages'])}"
                text = f"{idx + 1}. 📄 [PDF] {item['name']} — {p_desc} ({item['page_count']} pág(s))"
                total_pages += item["page_count"]
            elif itype == "image":
                fit_desc = "Folha A4 proporcional" if item["fit_a4"] else "Dimensões originais 1:1"
                text = f"{idx + 1}. 🖼️ [Imagens] {item['page_count']} imagem(ns) adicionada(s) — {fit_desc}"
                total_pages += item["page_count"]
            elif itype == "text":
                t_desc = item["title"] if item["title"] else "Sem título"
                orient_desc = "Retrato" if item["orientation"] == "portrait" else "Paisagem"
                text = f"{idx + 1}. ✍️ [Texto] \"{t_desc}\" — {item['lines_count']} linha(s) ({orient_desc}, {item['font_size']}pt)"
                total_pages += item["page_count"]

            self.list_widget.addItem(text)

        count = len(self.items)
        if count == 0:
            self.lbl_summary.setText("Nenhum item adicionado. Adicione páginas PDF, imagens ou textos.")
            self.lbl_summary.setStyleSheet("")
        else:
            self.lbl_summary.setText(f"✓ Total: {count} elemento(s) configurado(s) | Estimativa: {total_pages} página(s).")
            self.lbl_summary.setStyleSheet("color: #22c55e; font-weight: bold;")

    def compile_document(self):
        if not self.items:
            QMessageBox.warning(
                self, "Aviso",
                "Por favor, adicione pelo menos um item (PDF, imagem ou texto) para criar o documento."
            )
            return None

        doc = pymupdf.open()
        for item in self.items:
            itype = item["type"]
            if itype == "pdf":
                if os.path.exists(item["path"]):
                    src_doc = pymupdf.open(item["path"])
                    if item.get("pages") is None:
                        doc.insert_pdf(src_doc)
                    else:
                        for pno in item["pages"]:
                            if 0 <= pno < len(src_doc):
                                doc.insert_pdf(src_doc, from_page=pno, to_page=pno)
                    src_doc.close()
            elif itype == "image":
                for img_path in item["paths"]:
                    if not os.path.exists(img_path):
                        continue
                    pix = pymupdf.Pixmap(img_path)
                    img_w, img_h = pix.width, pix.height
                    pix = None

                    if item.get("fit_a4", True):
                        if img_w > img_h:
                            page_w, page_h = 841.89, 595.28
                        else:
                            page_w, page_h = 595.28, 841.89

                        margin = 20.0
                        avail_w = page_w - (2 * margin)
                        avail_h = page_h - (2 * margin)
                        scale = min(avail_w / img_w, avail_h / img_h)
                        dest_w = img_w * scale
                        dest_h = img_h * scale
                        dest_x = margin + (avail_w - dest_w) / 2
                        dest_y = margin + (avail_h - dest_h) / 2
                        rect = pymupdf.Rect(dest_x, dest_y, dest_x + dest_w, dest_y + dest_h)
                    else:
                        page_w, page_h = float(img_w), float(img_h)
                        rect = pymupdf.Rect(0, 0, page_w, page_h)

                    page = doc.new_page(width=page_w, height=page_h)
                    page.insert_image(rect, filename=img_path)
            elif itype == "text":
                add_text_pages_to_doc(
                    doc,
                    text=item["content"],
                    title=item.get("title", ""),
                    orientation=item.get("orientation", "portrait"),
                    font_size=item.get("font_size", 12),
                    text_color=item.get("color", (0, 0, 0)),
                    bg_color=item.get("bg_color", None),
                    align_code=item.get("align_code", pymupdf.TEXT_ALIGN_LEFT)
                )

        if len(doc) == 0:
            doc.new_page(width=595.28, height=841.89)

        # Atualiza metadados
        meta = doc.metadata or {}
        title = self.txt_title.text().strip() or "Novo Documento"
        author = self.txt_author.text().strip() or "hardjunior"
        meta["title"] = title
        meta["author"] = author
        meta["creator"] = "Leitor e Editor de PDF por hardjunior"
        doc.set_metadata(meta)

        return doc

    def _on_save_as(self):
        doc = self.compile_document()
        if not doc:
            return

        title_slug = self.txt_title.text().strip() or "novo_documento"
        dest_path, _ = QFileDialog.getSaveFileName(
            self, "Salvar Novo Documento PDF", f"{title_slug}.pdf", "Arquivos PDF (*.pdf)"
        )
        if not dest_path:
            doc.close()
            return

        try:
            doc.save(dest_path, garbage=3, deflate=True)
            doc.close()
            self.created_file_path = dest_path
            self.created_doc = None
            self.document_title = self.txt_title.text().strip() or os.path.basename(dest_path)
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Salvar", f"Falha ao salvar arquivo PDF:\n{e}")

    def _on_create_and_open(self):
        doc = self.compile_document()
        if not doc:
            return

        self.created_file_path = None
        self.created_doc = doc
        self.document_title = self.txt_title.text().strip() or "Novo Documento"
        self.accept()


IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".webp")


def append_file_to_doc(doc, path):
    """Acrescenta ao fim do documento um PDF inteiro ou uma imagem (numa folha A4)"""
    name = os.path.basename(path)
    if path.lower().endswith(IMAGE_EXTENSIONS):
        pix = pymupdf.Pixmap(path)
        page_w, page_h = (841.89, 595.28) if pix.width > pix.height else (595.28, 841.89)
        page = doc.new_page(width=page_w, height=page_h)
        page.insert_image(page.rect + (20, 20, -20, -20), filename=path)
        return
    with pymupdf.open(path) as src:
        if src.needs_pass:
            raise ValueError(f"'{name}' está protegido por senha.")
        if not src.is_pdf:
            raise ValueError(f"'{name}' não é um PDF.")
        doc.insert_pdf(src)


def merge_files(paths):
    """Junta PDFs e imagens, pela ordem dada, com um marcador no início de cada arquivo"""
    doc = pymupdf.open()
    toc = []
    try:
        for path in paths:
            first_page = len(doc) + 1
            append_file_to_doc(doc, path)
            if len(doc) >= first_page:
                toc.append([1, os.path.splitext(os.path.basename(path))[0], first_page])
        doc.set_toc(toc)
    except Exception:
        doc.close()
        raise
    return doc


class MergePdfDialog(QDialog):
    """Escolhe e ordena os arquivos a juntar num único PDF"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Juntar Arquivos num Só PDF")
        self.resize(600, 460)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        header = QLabel("🔗 Juntar Arquivos num Só PDF")
        header.setObjectName("dialogHeader")
        layout.addWidget(header)

        hint = QLabel("Adicione PDFs e imagens. Arraste os itens (ou use as setas) para definir a ordem.")
        hint.setObjectName("dialogSubHeader")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.list_widget = QListWidget()
        self.list_widget.setObjectName("queueList")
        self.list_widget.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.list_widget.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        layout.addWidget(self.list_widget)

        tools = QHBoxLayout()
        for label, tip, slot in (
            ("➕ Adicionar Arquivos...", "Pode selecionar vários de uma vez", self._browse),
            ("⬆️ Subir", "Mover o item para cima", lambda: self._move(-1)),
            ("⬇️ Descer", "Mover o item para baixo", lambda: self._move(1)),
            ("🗑️ Remover", "Remover os itens selecionados", self._remove_selected),
        ):
            button = QPushButton(label)
            button.setToolTip(tip)
            button.setAutoDefault(False)
            button.clicked.connect(slot)
            tools.addWidget(button)
        layout.addLayout(tools)

        self.lbl_total = QLabel()
        self.lbl_total.setObjectName("dialogHint")
        layout.addWidget(self.lbl_total)

        buttons = QHBoxLayout()
        buttons.addStretch()
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(self.reject)
        buttons.addWidget(btn_cancel)
        self.btn_ok = QPushButton("Juntar e Salvar...")
        self.btn_ok.setObjectName("primaryButton")
        self.btn_ok.clicked.connect(self.accept)
        buttons.addWidget(self.btn_ok)
        layout.addLayout(buttons)
        self._update_total()

    def _browse(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Selecionar Arquivos para Juntar", "",
            "PDF e Imagens (*.pdf *.png *.jpg *.jpeg *.bmp *.webp)"
        )
        self.add_files(files)

    def add_files(self, paths):
        errors = []
        for path in paths:
            name = os.path.basename(path)
            pages = 1
            if not path.lower().endswith(IMAGE_EXTENSIONS):
                try:
                    with pymupdf.open(path) as doc:
                        if doc.needs_pass:
                            errors.append(f"{name}: protegido por senha")
                            continue
                        pages = len(doc)
                except Exception as e:
                    errors.append(f"{name}: {e}")
                    continue
            item = QListWidgetItem(f"{name}  —  {pages} página(s)")
            item.setToolTip(path)
            item.setData(Qt.ItemDataRole.UserRole, path)
            item.setData(Qt.ItemDataRole.UserRole + 1, pages)
            self.list_widget.addItem(item)
        self._update_total()
        if errors:
            QMessageBox.warning(self, "Arquivos Ignorados", "\n".join(errors))

    def _move(self, step):
        row = self.list_widget.currentRow()
        target = row + step
        if row >= 0 and 0 <= target < self.list_widget.count():
            self.list_widget.insertItem(target, self.list_widget.takeItem(row))
            self.list_widget.setCurrentRow(target)

    def _remove_selected(self):
        for item in self.list_widget.selectedItems():
            self.list_widget.takeItem(self.list_widget.row(item))
        self._update_total()

    def _update_total(self):
        items = [self.list_widget.item(i) for i in range(self.list_widget.count())]
        pages = sum(item.data(Qt.ItemDataRole.UserRole + 1) for item in items)
        self.lbl_total.setText(f"{len(items)} arquivo(s), {pages} página(s) no total.")
        self.btn_ok.setEnabled(len(items) >= 2)

    def get_files(self):
        return [
            self.list_widget.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.list_widget.count())
        ]
