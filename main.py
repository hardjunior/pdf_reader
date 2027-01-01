"""
Leitor e Editor de PDF - Aplicação Principal estilo Adobe Acrobat Pro
Inclui Leitor, Navegador e Ferramentas de Edição (CRUD de Texto, Marca-texto, Borracha e Assinaturas)
"""

import sys
# Impede tentativas de carregar pymupdf.layout desnecessário
sys.modules['pymupdf.layout'] = None

import os
import json
import pymupdf
from PyQt6.QtCore import Qt, QUrl, QFileInfo, QEvent
from PyQt6.QtGui import (
    QAction, QActionGroup, QIcon, QKeySequence, QPainter, QImage, QPixmap
)
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QFileDialog, QMessageBox,
    QSplitter, QVBoxLayout, QWidget, QToolBar, QComboBox,
    QSpinBox, QLabel, QPushButton, QMenu, QToolButton,
    QTabWidget, QTabBar, QStackedWidget
)
from PyQt6.QtPrintSupport import QPrinter, QPrintDialog

from styles import (
    LIGHT_THEME, DARK_THEME, SEPIA_THEME,
    SEARCH_BAR_STYLE, SEARCH_BAR_DARK_STYLE, SEARCH_BAR_SEPIA_STYLE,
    get_light_theme, get_dark_theme, get_sepia_theme,
    get_theme_stylesheet, get_search_bar_style
)
from pdf_viewer import PDFViewer
from thumbnails import SidebarWidget
from search_widget import SearchBar
from dialogs import (
    PropertiesDialog, AboutDialog, TextEditDialog,
    SplitPagesDialog, ImportPdfDialog, ImportImageDialog,
    AddTextPageDialog, CreatePdfDialog, MergePdfDialog, merge_files
)
from document_tab import DocumentTab, WelcomePlaceholderWidget
from image_tools_dialog import OcrResultDialog, PageImagesDialog
from single_instance import SingleInstanceServer, get_server_name, send_to_existing_instance


def get_base_dir():
    """Retorna o diretório base para arquivos de configuração persistentes"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def get_resource_path(rel_path):
    """Retorna o caminho de um recurso embutido ou local"""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, rel_path)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), rel_path)


def detect_windows_theme():
    """Detecta se o Windows está em Modo Escuro ou Claro"""
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        )
        val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        winreg.CloseKey(key)
        return "light" if val == 1 else "dark"
    except Exception:
        return "light"


CONFIG_FILE = os.path.join(get_base_dir(), "config.json")


class PDFReaderMainWindow(QMainWindow):
    def __init__(self, initial_files=None, instance_server=None):
        super().__init__()
        self.config = self._load_config()
        self.active_tool_name = "select"
        self.instance_server = instance_server

        self.setWindowTitle("Leitor e Editor de PDF")
        self.resize(1280, 820)
        self.setAcceptDrops(True)

        self._init_ui()

        # Define tema inicial com alto contraste baseado no Windows
        current_theme = self.config.get("theme")
        if not current_theme:
            current_theme = detect_windows_theme()
        self._apply_theme(current_theme)

        # Abre arquivos iniciais ou último recente
        opened_any = False
        if initial_files:
            if isinstance(initial_files, str):
                initial_files = [initial_files]
            for f in initial_files:
                if f and os.path.exists(f):
                    if self.open_pdf_file(f, switch_to=True):
                        opened_any = True

        if not opened_any and self.config.get("recent_files"):
            last_file = self.config["recent_files"][0]
            if os.path.exists(last_file):
                self.open_pdf_file(last_file)

    @property
    def current_tab(self):
        widget = self.tab_widget.currentWidget()
        if isinstance(widget, DocumentTab):
            return widget
        return None

    @property
    def viewer(self):
        tab = self.current_tab
        return tab.viewer if tab else None

    @property
    def sidebar(self):
        tab = self.current_tab
        return tab.sidebar if tab else None

    @property
    def doc(self):
        tab = self.current_tab
        return tab.doc if tab else None

    @doc.setter
    def doc(self, value):
        if self.current_tab:
            self.current_tab.doc = value

    @property
    def current_file_path(self):
        tab = self.current_tab
        return tab.file_path if tab else None

    @current_file_path.setter
    def current_file_path(self, value):
        if self.current_tab:
            self.current_tab.file_path = value

    @property
    def is_modified(self):
        tab = self.current_tab
        return tab.is_modified if tab else False

    @is_modified.setter
    def is_modified(self, value):
        if self.current_tab:
            self.current_tab.is_modified = value
            self._update_tab_title(self.current_tab)

    def _init_ui(self):
        # Widget Central com Stack (Placeholder ou Abas)
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Barra de Pesquisa Retrátil (no topo)
        self.search_bar = SearchBar(self)
        self.search_bar.hide()
        self.search_bar.matchSelected.connect(self._on_search_match_selected)
        self.search_bar.searchClosed.connect(self._on_search_closed)
        main_layout.addWidget(self.search_bar)

        # Pilha central: Placeholder de boas-vindas OU abas com arquivos
        self.stack = QStackedWidget(self)

        self.empty_widget = WelcomePlaceholderWidget(self)
        self.empty_widget.openRequested.connect(self.prompt_open_file)
        self.empty_widget.createFromImagesRequested.connect(self.prompt_import_image)
        self.empty_widget.createPdfRequested.connect(self.prompt_create_pdf)
        self.empty_widget.mergeRequested.connect(self.prompt_merge_files)
        self.empty_widget.splitRequested.connect(self.split_all_to_folder)
        self.stack.addWidget(self.empty_widget)

        self.tab_widget = QTabWidget(self)
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.setMovable(True)
        self.tab_widget.setDocumentMode(True)
        self.tab_widget.currentChanged.connect(self._on_tab_changed)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)
        self.tab_widget.tabBar().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tab_widget.tabBar().customContextMenuRequested.connect(self._on_tab_bar_context_menu)
        self.tab_widget.tabBar().installEventFilter(self)

        # Botão '+' na barra de abas
        self.btn_new_tab = QToolButton(self.tab_widget)
        self.btn_new_tab.setText("+")
        self.btn_new_tab.setToolTip("Abrir documento em nova aba (Ctrl+T)")
        self.btn_new_tab.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.btn_new_tab.setFixedSize(28, 28)
        self.btn_new_tab.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.btn_new_tab.clicked.connect(self.prompt_open_file)
        self.tab_widget.setCornerWidget(self.btn_new_tab, Qt.Corner.TopRightCorner)

        self.stack.addWidget(self.tab_widget)
        self.stack.setCurrentWidget(self.empty_widget)
        main_layout.addWidget(self.stack)

        # Menus e Toolbars
        self._create_menus()
        self._create_toolbar()
        self._create_edit_toolbar()

        # Status Bar
        self.status_label = QLabel("Pronto")
        self.statusBar().addPermanentWidget(self.status_label)
        self._set_controls_enabled(False)
        self._update_undo_actions()

    def _create_menus(self):
        menubar = self.menuBar()

        # Menu Arquivo
        file_menu = menubar.addMenu("&Arquivo")

        new_pdf_action = QAction("📄 &Criar Novo Arquivo PDF...", self)
        new_pdf_action.setShortcut(QKeySequence("Ctrl+N"))
        new_pdf_action.setToolTip("Criar novo documento PDF combinando PDFs, imagens e texto (Ctrl+N)")
        new_pdf_action.triggered.connect(self.prompt_create_pdf)
        file_menu.addAction(new_pdf_action)

        new_tab_action = QAction("➕ &Nova Aba...", self)
        new_tab_action.setShortcut(QKeySequence("Ctrl+T"))
        new_tab_action.triggered.connect(self.prompt_open_file)
        file_menu.addAction(new_tab_action)

        open_action = QAction("📂 &Abrir Arquivo(s)...", self)
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self.prompt_open_file)
        file_menu.addAction(open_action)

        self.recent_menu = file_menu.addMenu("🕒 Abrir &Recente")
        self._update_recent_menu()

        save_action = QAction("💾 &Salvar", self)
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self.save_document)
        file_menu.addAction(save_action)

        save_as_action = QAction("💾➕ Salvar &Cópia Como...", self)
        save_as_action.setShortcut(QKeySequence.StandardKey.SaveAs)
        save_as_action.triggered.connect(self.save_copy_as)
        file_menu.addAction(save_as_action)

        export_menu = file_menu.addMenu("📤 &Exportar Páginas")
        exp_curr_pdf_act = QAction("📄 Exportar Página Atual como PDF...", self)
        exp_curr_pdf_act.triggered.connect(lambda: self.prompt_export_page_pdf())
        export_menu.addAction(exp_curr_pdf_act)

        exp_curr_img_act = QAction("🖼️ Exportar Página Atual como Imagem...", self)
        exp_curr_img_act.triggered.connect(lambda: self.prompt_export_page_image())
        export_menu.addAction(exp_curr_img_act)

        split_act = QAction("✂️ Separar / Dividir Páginas...", self)
        split_act.triggered.connect(self.prompt_split_pages)
        export_menu.addAction(split_act)

        print_action = QAction("🖨️ &Imprimir...", self)
        print_action.setShortcut(QKeySequence.StandardKey.Print)
        print_action.triggered.connect(self.print_document)
        file_menu.addAction(print_action)

        file_menu.addSeparator()

        prop_action = QAction("ℹ️ &Propriedades do Documento...", self)
        prop_action.setShortcut("Ctrl+D")
        prop_action.triggered.connect(self.show_properties)
        file_menu.addAction(prop_action)

        file_menu.addSeparator()

        close_action = QAction("✖ &Fechar Aba Atual", self)
        close_action.setShortcut(QKeySequence("Ctrl+W"))
        close_action.triggered.connect(self.close_current_tab)
        file_menu.addAction(close_action)

        close_all_action = QAction("✖✖ Fechar &Todas as Abas", self)
        close_all_action.setShortcut(QKeySequence("Ctrl+Shift+W"))
        close_all_action.triggered.connect(self.close_all_tabs)
        file_menu.addAction(close_all_action)

        file_menu.addSeparator()

        exit_action = QAction("🚪 &Sair", self)
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Menu Editar
        edit_menu = menubar.addMenu("&Editar")

        self.act_undo = QAction("↩ Desfazer", self)
        self.act_undo.setShortcut(QKeySequence("Ctrl+Z"))
        self.act_undo.triggered.connect(lambda: self.viewer.undo() if self.viewer else None)
        self.act_undo.setIconText("↩")  # na barra aparece só a seta
        edit_menu.addAction(self.act_undo)

        self.act_redo = QAction("↪ Refazer", self)
        self.act_redo.setShortcuts([QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")])
        self.act_redo.triggered.connect(lambda: self.viewer.redo() if self.viewer else None)
        self.act_redo.setIconText("↪")
        edit_menu.addAction(self.act_redo)

        edit_menu.addSeparator()

        copy_action = QAction("📋 &Copiar Texto Selecionado", self)
        copy_action.setShortcut(QKeySequence.StandardKey.Copy)
        copy_action.triggered.connect(lambda: self.viewer.canvas.copy_to_clipboard() if self.viewer else None)
        edit_menu.addAction(copy_action)

        find_action = QAction("🔍 &Localizar...", self)
        find_action.setShortcut(QKeySequence.StandardKey.Find)
        find_action.triggered.connect(self.toggle_search)
        edit_menu.addAction(find_action)

        edit_menu.addSeparator()

        edit_text_action = QAction("✏️ Editar Texto Existente", self)
        edit_text_action.triggered.connect(lambda: self._set_active_tool("edit_text"))
        edit_menu.addAction(edit_text_action)

        add_text_action = QAction("✍️ Inserir Caixa de Texto", self)
        add_text_action.triggered.connect(lambda: self._set_active_tool("add_text"))
        edit_menu.addAction(add_text_action)

        highlight_action = QAction("🖍️ Ferramenta Marca-Texto", self)
        highlight_action.triggered.connect(lambda: self._set_active_tool("highlight"))
        edit_menu.addAction(highlight_action)

        eraser_action = QAction("🧹 Borracha / Apagar Conteúdo", self)
        eraser_action.triggered.connect(lambda: self._set_active_tool("eraser"))
        edit_menu.addAction(eraser_action)

        sig_action = QAction("✒️ Inserir Assinatura / Imagem", self)
        sig_action.triggered.connect(lambda: self._set_active_tool("insert_image"))
        edit_menu.addAction(sig_action)

        edit_menu.addSeparator()

        ocr_page_action = QAction("🔎 Reconhecer Texto (OCR) na Página Atual...", self)
        ocr_page_action.setShortcut(QKeySequence("Ctrl+Shift+O"))
        ocr_page_action.triggered.connect(lambda: self.prompt_ocr_page())
        edit_menu.addAction(ocr_page_action)

        manage_imgs_action = QAction("🖼️ Gerenciar Imagens da Página...", self)
        manage_imgs_action.triggered.connect(lambda: self.prompt_manage_page_images())
        edit_menu.addAction(manage_imgs_action)

        # Menu Páginas
        pages_menu = menubar.addMenu("&Páginas")

        create_pdf_act = QAction("📄 Criar Novo Arquivo PDF...", self)
        create_pdf_act.triggered.connect(self.prompt_create_pdf)
        pages_menu.addAction(create_pdf_act)

        add_text_page_act = QAction("✍️ Inserir Nova Página de Texto...", self)
        add_text_page_act.setShortcut(QKeySequence("Ctrl+Shift+N"))
        add_text_page_act.triggered.connect(self.prompt_add_text_page)
        pages_menu.addAction(add_text_page_act)

        imp_pdf_action = QAction("➕ Importar Páginas de Arquivo PDF...", self)
        imp_pdf_action.setShortcut(QKeySequence("Ctrl+Shift+P"))
        imp_pdf_action.triggered.connect(lambda: self.prompt_import_pdf())
        pages_menu.addAction(imp_pdf_action)

        imp_img_action = QAction("🖼️ Importar Imagem como Nova Página...", self)
        imp_img_action.setShortcut(QKeySequence("Ctrl+Shift+I"))
        imp_img_action.triggered.connect(lambda: self.prompt_import_image())
        pages_menu.addAction(imp_img_action)

        pages_menu.addSeparator()

        exp_pdf_act2 = QAction("📤 Exportar Página Atual como PDF...", self)
        exp_pdf_act2.triggered.connect(lambda: self.prompt_export_page_pdf())
        pages_menu.addAction(exp_pdf_act2)

        exp_img_act2 = QAction("🖼️ Exportar Página Atual como Imagem...", self)
        exp_img_act2.triggered.connect(lambda: self.prompt_export_page_image())
        pages_menu.addAction(exp_img_act2)

        merge_act = QAction("🔗 Juntar Arquivos num Só PDF...", self)
        merge_act.setShortcut(QKeySequence("Ctrl+J"))
        merge_act.triggered.connect(self.prompt_merge_files)
        pages_menu.addAction(merge_act)

        split_all_act = QAction("📂 Separar Todas as Folhas para uma Pasta...", self)
        split_all_act.setShortcut(QKeySequence("Ctrl+Shift+E"))
        split_all_act.triggered.connect(self.split_all_to_folder)
        pages_menu.addAction(split_all_act)

        split_act2 = QAction("✂️ Separar / Dividir Páginas...", self)
        split_act2.setShortcut(QKeySequence("Ctrl+E"))
        split_act2.triggered.connect(self.prompt_split_pages)
        pages_menu.addAction(split_act2)

        pages_menu.addSeparator()

        rot_perm_action = QAction("↻ Girar Página Permanentemente", self)
        rot_perm_action.triggered.connect(self._prompt_rotate_page_perm)
        pages_menu.addAction(rot_perm_action)

        del_page_action = QAction("🗑️ Excluir Página Atual", self)
        del_page_action.setShortcut(QKeySequence.StandardKey.Delete)
        del_page_action.triggered.connect(self._prompt_delete_page)
        pages_menu.addAction(del_page_action)

        # Menu Visualizar
        view_menu = menubar.addMenu("&Visualizar")

        goto_page_act = QAction("🧭 &Ir para Página...", self)
        goto_page_act.setShortcut(QKeySequence("Ctrl+G"))
        goto_page_act.triggered.connect(self.prompt_go_to_page)
        view_menu.addAction(goto_page_act)

        view_menu.addSeparator()

        zoom_in_act = QAction("➕ Mais Zoom", self)
        zoom_in_act.setShortcut(QKeySequence.StandardKey.ZoomIn)
        zoom_in_act.triggered.connect(lambda: self.viewer.zoom_in() if self.viewer else None)
        view_menu.addAction(zoom_in_act)

        zoom_out_act = QAction("➖ Menos Zoom", self)
        zoom_out_act.setShortcut(QKeySequence.StandardKey.ZoomOut)
        zoom_out_act.triggered.connect(lambda: self.viewer.zoom_out() if self.viewer else None)
        view_menu.addAction(zoom_out_act)

        actual_size_act = QAction("100% Tamanho Real", self)
        actual_size_act.setShortcut("Ctrl+0")
        actual_size_act.triggered.connect(lambda: self.viewer.set_zoom(1.0) if self.viewer else None)
        view_menu.addAction(actual_size_act)

        fit_width_act = QAction("↔ Ajustar à Largura", self)
        fit_width_act.setShortcut("Ctrl+1")
        fit_width_act.triggered.connect(lambda: self.viewer.fit_width() if self.viewer else None)
        view_menu.addAction(fit_width_act)

        fit_page_act = QAction("↕ Ajustar à Página Inteira", self)
        fit_page_act.setShortcut("Ctrl+2")
        fit_page_act.triggered.connect(lambda: self.viewer.fit_page() if self.viewer else None)
        view_menu.addAction(fit_page_act)

        view_menu.addSeparator()

        rot_cw_act = QAction("↻ Girar Visualização (Horário)", self)
        rot_cw_act.setShortcut("Ctrl+R")
        rot_cw_act.triggered.connect(lambda: self.viewer.rotate_clockwise() if self.viewer else None)
        view_menu.addAction(rot_cw_act)

        rot_ccw_act = QAction("↺ Girar Visualização (Anti-Horário)", self)
        rot_ccw_act.setShortcut("Ctrl+Shift+R")
        rot_ccw_act.triggered.connect(lambda: self.viewer.rotate_counter_clockwise() if self.viewer else None)
        view_menu.addAction(rot_ccw_act)

        view_menu.addSeparator()

        next_tab_act = QAction("⏭ Próxima Aba", self)
        next_tab_act.setShortcuts([QKeySequence("Ctrl+Tab"), QKeySequence("Ctrl+PgDown")])
        next_tab_act.triggered.connect(self.next_tab)
        view_menu.addAction(next_tab_act)

        prev_tab_act = QAction("⏮ Aba Anterior", self)
        prev_tab_act.setShortcuts([QKeySequence("Ctrl+Shift+Tab"), QKeySequence("Ctrl+PgUp")])
        prev_tab_act.triggered.connect(self.prev_tab)
        view_menu.addAction(prev_tab_act)

        view_menu.addSeparator()

        toggle_sidebar_act = QAction("📑 Alternar Painel Lateral", self)
        toggle_sidebar_act.setShortcut("F4")
        toggle_sidebar_act.triggered.connect(self.toggle_sidebar)
        view_menu.addAction(toggle_sidebar_act)

        fullscreen_act = QAction("⛶ Tela Cheia", self)
        fullscreen_act.setShortcut("F11")
        fullscreen_act.triggered.connect(self.toggle_fullscreen)
        view_menu.addAction(fullscreen_act)

        # Menu Modo de Leitura
        theme_menu = menubar.addMenu("&Modo de Leitura")
        light_act = QAction("☀️ Modo Claro", self)
        light_act.setShortcut(QKeySequence("Ctrl+Alt+1"))
        light_act.triggered.connect(lambda: self._apply_theme("light"))
        theme_menu.addAction(light_act)

        dark_act = QAction("🌙 Modo Escuro (Noturno)", self)
        dark_act.setShortcut(QKeySequence("Ctrl+Alt+2"))
        dark_act.triggered.connect(lambda: self._apply_theme("dark"))
        theme_menu.addAction(dark_act)

        sepia_act = QAction("📜 Modo Sépia (Papel Confortável)", self)
        sepia_act.setShortcut(QKeySequence("Ctrl+Alt+3"))
        sepia_act.triggered.connect(lambda: self._apply_theme("sepia"))
        theme_menu.addAction(sepia_act)

        # Menu Ajuda
        help_menu = menubar.addMenu("A&juda")
        about_act = QAction("ℹ️ &Sobre o Leitor e Editor de PDF...", self)
        about_act.setShortcut(QKeySequence("F1"))
        about_act.triggered.connect(lambda: self.show_about(0))
        help_menu.addAction(about_act)

        shortcuts_act = QAction("⌨️ &Atalhos de Teclado...", self)
        shortcuts_act.triggered.connect(lambda: self.show_about(1))
        help_menu.addAction(shortcuts_act)

        # Atalhos de Teclado Globais Adicionais
        find_next_act = QAction(self)
        find_next_act.setShortcut(QKeySequence.StandardKey.FindNext)
        find_next_act.triggered.connect(self._on_find_next_triggered)
        self.addAction(find_next_act)

        find_prev_act = QAction(self)
        find_prev_act.setShortcut(QKeySequence.StandardKey.FindPrevious)
        find_prev_act.triggered.connect(self._on_find_prev_triggered)
        self.addAction(find_prev_act)

        esc_act = QAction(self)
        esc_act.setShortcut(QKeySequence("Esc"))
        esc_act.triggered.connect(self._on_escape_pressed)
        self.addAction(esc_act)

    def _create_toolbar(self):
        toolbar = QToolBar("Barra Principal", self)
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        # Criar Novo PDF, Nova Aba, Abrir, Salvar, Imprimir
        btn_new_pdf = QAction("📄 Novo", self)
        btn_new_pdf.setToolTip("Criar Novo Arquivo PDF (Ctrl+N)")
        btn_new_pdf.triggered.connect(self.prompt_create_pdf)
        toolbar.addAction(btn_new_pdf)

        btn_new_tab = QAction("➕ Aba", self)
        btn_new_tab.setToolTip("Abrir documento em nova aba (Ctrl+T)")
        btn_new_tab.triggered.connect(self.prompt_open_file)
        toolbar.addAction(btn_new_tab)

        btn_open = QAction("📂 Abrir", self)
        btn_open.setToolTip("Abrir documento PDF (Ctrl+O)")
        btn_open.triggered.connect(self.prompt_open_file)
        toolbar.addAction(btn_open)

        self.btn_save = QAction("💾 Salvar", self)
        self.btn_save.setToolTip("Salvar alterações no PDF (Ctrl+S)")
        self.btn_save.triggered.connect(self.save_document)
        toolbar.addAction(self.btn_save)

        btn_print = QAction("🖨️", self)
        btn_print.setToolTip("Imprimir documento (Ctrl+P)")
        btn_print.triggered.connect(self.print_document)
        toolbar.addAction(btn_print)

        toolbar.addSeparator()

        # Alternar Painel
        self.btn_sidebar = QAction("📑", self)
        self.btn_sidebar.setToolTip("Mostrar/Ocultar painel de miniaturas (F4)")
        self.btn_sidebar.setCheckable(True)
        self.btn_sidebar.setChecked(True)
        self.btn_sidebar.triggered.connect(self.toggle_sidebar)
        toolbar.addAction(self.btn_sidebar)

        toolbar.addSeparator()

        # Navegação de Páginas
        btn_first = QAction("⏮", self)
        btn_first.setToolTip("Primeira Página (Home)")
        btn_first.triggered.connect(lambda: self.viewer.first_page() if self.viewer else None)
        toolbar.addAction(btn_first)

        btn_prev = QAction("◀", self)
        btn_prev.setToolTip("Página Anterior (PageUp)")
        btn_prev.triggered.connect(lambda: self.viewer.prev_page() if self.viewer else None)
        toolbar.addAction(btn_prev)

        self.spin_page = QSpinBox()
        self.spin_page.setMinimum(1)
        self.spin_page.setMaximum(1)
        self.spin_page.setFixedWidth(50)
        self.spin_page.valueChanged.connect(lambda val: self.viewer.go_to_page(val - 1) if self.viewer else None)
        toolbar.addWidget(self.spin_page)

        self.lbl_total_pages = QLabel(" / 0 ")
        self.lbl_total_pages.setStyleSheet("font-weight: bold; margin-right: 4px;")
        toolbar.addWidget(self.lbl_total_pages)

        btn_next = QAction("▶", self)
        btn_next.setToolTip("Próxima Página (PageDown)")
        btn_next.triggered.connect(lambda: self.viewer.next_page() if self.viewer else None)
        toolbar.addAction(btn_next)

        btn_last = QAction("⏭", self)
        btn_last.setToolTip("Última Página (End)")
        btn_last.triggered.connect(lambda: self.viewer.last_page() if self.viewer else None)
        toolbar.addAction(btn_last)

        toolbar.addSeparator()

        # Controles de Zoom
        btn_zoom_out = QAction("➖", self)
        btn_zoom_out.setToolTip("Reduzir Zoom (Ctrl+-)")
        btn_zoom_out.triggered.connect(lambda: self.viewer.zoom_out() if self.viewer else None)
        toolbar.addAction(btn_zoom_out)

        self.combo_zoom = QComboBox()
        self.combo_zoom.setEditable(True)
        self.combo_zoom.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.combo_zoom.setFixedWidth(96)
        self.combo_zoom.addItems([
            "50%", "75%", "100%", "125%", "150%", "200%", "300%",
            "Ajustar Largura", "Ajustar Página"
        ])
        self.combo_zoom.setCurrentText("100%")
        self.combo_zoom.textActivated.connect(self._on_combo_zoom_changed)
        if self.combo_zoom.lineEdit():
            self.combo_zoom.lineEdit().returnPressed.connect(
                lambda: self._on_combo_zoom_changed(self.combo_zoom.currentText())
            )
        toolbar.addWidget(self.combo_zoom)

        btn_zoom_in = QAction("➕", self)
        btn_zoom_in.setToolTip("Aumentar Zoom (Ctrl++)")
        btn_zoom_in.triggered.connect(lambda: self.viewer.zoom_in() if self.viewer else None)
        toolbar.addAction(btn_zoom_in)

        btn_fit_w = QAction("↔", self)
        btn_fit_w.setToolTip("Ajustar à Largura da Janela (Ctrl+1)")
        btn_fit_w.triggered.connect(lambda: self.viewer.fit_width() if self.viewer else None)
        toolbar.addAction(btn_fit_w)

        btn_fit_p = QAction("↕", self)
        btn_fit_p.setToolTip("Ajustar à Página Inteira (Ctrl+2)")
        btn_fit_p.triggered.connect(lambda: self.viewer.fit_page() if self.viewer else None)
        toolbar.addAction(btn_fit_p)

        toolbar.addSeparator()

        # Busca
        btn_search = QAction("🔍 Localizar", self)
        btn_search.setToolTip("Pesquisar no texto (Ctrl+F)")
        btn_search.triggered.connect(self.toggle_search)
        toolbar.addAction(btn_search)

        # Seletor Rápido de Tema
        self.combo_theme = QComboBox()
        self.combo_theme.setFixedWidth(98)
        self.combo_theme.addItems(["☀️ Claro", "🌙 Escuro", "📜 Sépia"])
        self.combo_theme.currentIndexChanged.connect(self._on_quick_theme_changed)
        toolbar.addWidget(self.combo_theme)

    def _create_edit_toolbar(self):
        """Barra de Ferramentas Dedicada à Edição do PDF e Gerenciamento de Páginas"""
        self.addToolBarBreak()
        edit_toolbar = QToolBar("Ferramentas de Edição e Páginas", self)
        edit_toolbar.setMovable(False)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, edit_toolbar)

        edit_toolbar.addAction(self.act_undo)
        edit_toolbar.addAction(self.act_redo)
        edit_toolbar.addSeparator()

        # Grupo exclusivo de ferramentas
        tool_group = QActionGroup(self)
        tool_group.setExclusive(True)

        self.act_tool_select = QAction("👆 Selecionar", self)
        self.act_tool_select.setToolTip("Modo Visualização / Seleção normal de texto (Alt+1)")
        self.act_tool_select.setShortcut(QKeySequence("Alt+1"))
        self.act_tool_select.setCheckable(True)
        self.act_tool_select.setChecked(True)
        self.act_tool_select.triggered.connect(lambda: self._set_active_tool("select"))
        tool_group.addAction(self.act_tool_select)
        edit_toolbar.addAction(self.act_tool_select)

        self.act_tool_edit_text = QAction("✏️ Editar", self)
        self.act_tool_edit_text.setToolTip("Editar texto: clique numa linha do PDF e escreva por cima (Alt+6)")
        self.act_tool_edit_text.setShortcut(QKeySequence("Alt+6"))
        self.act_tool_edit_text.setCheckable(True)
        self.act_tool_edit_text.triggered.connect(lambda: self._set_active_tool("edit_text"))
        tool_group.addAction(self.act_tool_edit_text)
        edit_toolbar.addAction(self.act_tool_edit_text)

        self.act_tool_add_text = QAction("✍️ Texto", self)
        self.act_tool_add_text.setToolTip("Adicionar texto: Clique em qualquer lugar da página para inserir texto (Alt+2)")
        self.act_tool_add_text.setShortcut(QKeySequence("Alt+2"))
        self.act_tool_add_text.setCheckable(True)
        self.act_tool_add_text.triggered.connect(lambda: self._set_active_tool("add_text"))
        tool_group.addAction(self.act_tool_add_text)
        edit_toolbar.addAction(self.act_tool_add_text)

        self.act_tool_eraser = QAction("🧹 Borracha", self)
        self.act_tool_eraser.setToolTip("Borracha: Arraste um retângulo sobre o conteúdo para apagá-lo (Alt+3)")
        self.act_tool_eraser.setShortcut(QKeySequence("Alt+3"))
        self.act_tool_eraser.setCheckable(True)
        self.act_tool_eraser.triggered.connect(lambda: self._set_active_tool("eraser"))
        tool_group.addAction(self.act_tool_eraser)
        edit_toolbar.addAction(self.act_tool_eraser)

        self.act_tool_highlight = QAction("🖍️ Realçar", self)
        self.act_tool_highlight.setToolTip("Marca-texto: Arraste sobre um trecho para destacar em amarelo (Alt+4)")
        self.act_tool_highlight.setShortcut(QKeySequence("Alt+4"))
        self.act_tool_highlight.setCheckable(True)
        self.act_tool_highlight.triggered.connect(lambda: self._set_active_tool("highlight"))
        tool_group.addAction(self.act_tool_highlight)
        edit_toolbar.addAction(self.act_tool_highlight)

        self.act_tool_sig = QAction("✒️ Assinatura", self)
        self.act_tool_sig.setToolTip("Assinatura: Clique na folha para inserir imagem ou carimbo de assinatura (Alt+5)")
        self.act_tool_sig.setShortcut(QKeySequence("Alt+5"))
        self.act_tool_sig.setCheckable(True)
        self.act_tool_sig.triggered.connect(lambda: self._set_active_tool("insert_image"))
        tool_group.addAction(self.act_tool_sig)
        edit_toolbar.addAction(self.act_tool_sig)

        edit_toolbar.addSeparator()

        # Operações de Página
        act_merge = QAction("🔗 Juntar", self)
        act_merge.setToolTip("Juntar vários PDFs e imagens num único arquivo (Ctrl+J)")
        act_merge.triggered.connect(self.prompt_merge_files)
        edit_toolbar.addAction(act_merge)

        split_menu = QMenu(self)
        act_split_all = split_menu.addAction("📂 Separar todas as folhas para uma pasta... (Ctrl+Shift+E)")
        act_split_all.triggered.connect(self.split_all_to_folder)
        act_split_page = split_menu.addAction("✂️ Escolher páginas e formato... (Ctrl+E)")
        act_split_page.triggered.connect(self.prompt_split_pages)

        self.btn_split_tool = QToolButton(self)
        self.btn_split_tool.setText("✂️ Separar")
        self.btn_split_tool.setToolTip("Separar as folhas do PDF em arquivos individuais")
        self.btn_split_tool.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.btn_split_tool.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.btn_split_tool.setMenu(split_menu)
        edit_toolbar.addWidget(self.btn_split_tool)

        # Exportar Página (Menu com PDF e Imagem)
        btn_export_menu = QMenu(self)
        act_exp_pdf = btn_export_menu.addAction("📄 Exportar Página Atual como PDF...")
        act_exp_pdf.triggered.connect(lambda: self.prompt_export_page_pdf())
        act_exp_img = btn_export_menu.addAction("🖼️ Exportar Página Atual como Imagem...")
        act_exp_img.triggered.connect(lambda: self.prompt_export_page_image())

        self.btn_export_tool = QToolButton(self)
        self.btn_export_tool.setText("📤 Exportar")
        self.btn_export_tool.setToolTip("Exportar página atual como PDF ou imagem")
        self.btn_export_tool.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.btn_export_tool.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.btn_export_tool.setMenu(btn_export_menu)
        edit_toolbar.addWidget(self.btn_export_tool)

        # Importar Páginas / Imagens (Menu com PDF e Imagem)
        btn_import_menu = QMenu(self)
        act_imp_pdf = btn_import_menu.addAction("📄 Importar Páginas de Arquivo PDF... (Ctrl+Shift+P)")
        act_imp_pdf.triggered.connect(lambda: self.prompt_import_pdf())
        act_imp_img = btn_import_menu.addAction("🖼️ Importar Imagens como Novas Páginas... (Ctrl+Shift+I)")
        act_imp_img.triggered.connect(lambda: self.prompt_import_image())
        act_new_text = btn_import_menu.addAction("✍️ Inserir Nova Página de Texto... (Ctrl+Shift+N)")
        act_new_text.triggered.connect(self.prompt_add_text_page)
        btn_import_menu.addSeparator()
        act_create_doc = btn_import_menu.addAction("📄 Criador Completo de PDF... (Ctrl+N)")
        act_create_doc.triggered.connect(self.prompt_create_pdf)

        self.btn_import_tool = QToolButton(self)
        self.btn_import_tool.setText("➕ Importar")
        self.btn_import_tool.setToolTip("Importar páginas de outro PDF ou arquivo de imagem")
        self.btn_import_tool.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.btn_import_tool.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.btn_import_tool.setMenu(btn_import_menu)
        edit_toolbar.addWidget(self.btn_import_tool)

        edit_toolbar.addSeparator()

        act_rot_perm = QAction("↻ Girar", self)
        act_rot_perm.setToolTip("Girar e salvar permanentemente a orientação da página no PDF")
        act_rot_perm.triggered.connect(self._prompt_rotate_page_perm)
        edit_toolbar.addAction(act_rot_perm)

        act_del_page = QAction("🗑️ Excluir", self)
        act_del_page.setToolTip("Excluir permanentemente a página atual do documento")
        act_del_page.triggered.connect(self._prompt_delete_page)
        edit_toolbar.addAction(act_del_page)

        edit_toolbar.addSeparator()

        self.act_ocr_page = QAction("🔎 OCR", self)
        self.act_ocr_page.setToolTip("Converter imagem/página digitalizada em texto com OCR (Ctrl+Shift+O)")
        self.act_ocr_page.triggered.connect(lambda: self.prompt_ocr_page())
        edit_toolbar.addAction(self.act_ocr_page)

        self.act_manage_images = QAction("🖼️ Imagens", self)
        self.act_manage_images.setToolTip("Listar, extrair, substituir ou remover imagens embutidas nesta página")
        self.act_manage_images.triggered.connect(lambda: self.prompt_manage_page_images())
        edit_toolbar.addAction(self.act_manage_images)

    def _set_active_tool(self, tool_name):
        self.active_tool_name = tool_name
        if self.viewer:
            self.viewer.set_tool(tool_name)
        # Mantém o botão certo marcado quando a ferramenta é escolhida pelo menu
        button = {
            "select": self.act_tool_select, "edit_text": self.act_tool_edit_text,
            "add_text": self.act_tool_add_text, "eraser": self.act_tool_eraser,
            "highlight": self.act_tool_highlight, "insert_image": self.act_tool_sig,
        }.get(tool_name)
        if button:
            button.setChecked(True)
        if tool_name == "add_text":
            self.statusBar().showMessage("Modo 'Adicionar Texto': Clique na folha onde deseja inserir o texto.", 6000)
        elif tool_name == "edit_text":
            self.statusBar().showMessage("Modo 'Editar Texto': clique numa linha de texto e escreva por cima. Enter aplica, Esc cancela.", 8000)
        elif tool_name == "eraser":
            self.statusBar().showMessage("Modo 'Borracha': Arraste um retângulo sobre o conteúdo a ser apagado.", 6000)
        elif tool_name == "highlight":
            self.statusBar().showMessage("Modo 'Marca-Texto': Arraste sobre o texto para destacar.", 6000)
        elif tool_name == "insert_image":
            self.statusBar().showMessage("Modo 'Assinatura/Imagem': Clique na folha onde deseja posicionar a assinatura.", 6000)
        else:
            self.statusBar().showMessage("Modo 'Visualização/Seleção' ativado.", 4000)

    def prompt_open_file(self):
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "Abrir Arquivos PDF", "", "Arquivos PDF (*.pdf);;Todos os Arquivos (*)"
        )
        if file_paths:
            for p in file_paths:
                self.open_pdf_file(p)

    def open_pdf_file(self, file_path, switch_to=True):
        if not os.path.exists(file_path):
            QMessageBox.critical(self, "Erro", f"O arquivo não foi encontrado:\n{file_path}")
            return False

        abs_path = os.path.abspath(file_path)
        # Verifica se o arquivo já está aberto em alguma aba
        for i in range(self.tab_widget.count()):
            tab = self.tab_widget.widget(i)
            if isinstance(tab, DocumentTab) and tab.file_path and os.path.abspath(tab.file_path) == abs_path:
                if switch_to:
                    self.tab_widget.setCurrentIndex(i)
                    self.statusBar().showMessage(f"O documento já está aberto na Aba {i + 1}.", 4000)
                return True

        tab = DocumentTab(self)
        try:
            tab.load_file(abs_path)
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Abrir Arquivo", f"Não foi possível abrir o PDF:\n{str(e)}")
            tab.close_tab()
            return False

        tab.pageChanged.connect(self._on_tab_page_changed)
        tab.zoomChanged.connect(self._on_tab_zoom_changed)
        tab.statusMessage.connect(self._on_tab_status_message)
        tab.documentModified.connect(self._on_tab_document_modified)
        tab.documentReplaced.connect(self._on_tab_document_replaced)
        tab.viewer.ocrImageRequested.connect(self._on_ocr_image_requested)
        tab.viewer.ocrPageRequested.connect(self.prompt_ocr_page)

        self._apply_theme_to_tab(tab)
        if hasattr(self, 'active_tool_name'):
            tab.viewer.set_tool(self.active_tool_name)

        last_pages = self.config.get("last_pages", {})
        saved_page = last_pages.get(abs_path, 0)
        if 0 < saved_page < len(tab.doc):
            tab.viewer.go_to_page(saved_page)

        idx = self.tab_widget.addTab(tab, tab.display_title)
        self.tab_widget.setTabToolTip(idx, abs_path)
        self._setup_tab_close_button(idx)
        if switch_to:
            self.tab_widget.setCurrentIndex(idx)
            self.stack.setCurrentWidget(self.tab_widget)

        self._add_to_recent(abs_path)
        self.status_label.setText(f"Arquivo carregado: {os.path.basename(abs_path)}")
        return True

    def create_new_tab_with_doc(self, doc, file_path=None, title="Sem Título"):
        tab = DocumentTab(self)
        tab.load_doc(doc, file_path)
        if file_path is None:
            tab.is_modified = True
            tab.viewer.mark_never_saved()

        tab.pageChanged.connect(self._on_tab_page_changed)
        tab.zoomChanged.connect(self._on_tab_zoom_changed)
        tab.statusMessage.connect(self._on_tab_status_message)
        tab.documentModified.connect(self._on_tab_document_modified)
        tab.documentReplaced.connect(self._on_tab_document_replaced)
        tab.viewer.ocrImageRequested.connect(self._on_ocr_image_requested)
        tab.viewer.ocrPageRequested.connect(self.prompt_ocr_page)

        self._apply_theme_to_tab(tab)
        if hasattr(self, 'active_tool_name'):
            tab.viewer.set_tool(self.active_tool_name)

        idx = self.tab_widget.addTab(tab, tab.display_title)
        self._setup_tab_close_button(idx)
        self.tab_widget.setCurrentIndex(idx)
        self.stack.setCurrentWidget(self.tab_widget)
        self._update_window_title()
        return tab

    def save_tab_document(self, tab):
        if not tab or not tab.doc:
            return False
        tab.viewer.canvas.finish_inline_edit()

        dest_path = tab.file_path
        if not dest_path:
            dest_path, _ = QFileDialog.getSaveFileName(
                self, "Salvar Documento Como", "", "Arquivos PDF (*.pdf)"
            )
            if not dest_path:
                return False

        curr_p = tab.viewer.current_page_idx
        tmp_path = dest_path + ".tmp"
        working_copy = None
        try:
            data = tab.viewer.compact_bytes()
            with open(tmp_path, "wb") as f:
                f.write(data)

            # O Windows não deixa substituir um arquivo aberto: fecha, troca e reabre
            working_copy = tab.doc.tobytes()
            tab.sidebar.thumbnail_list.pause()
            tab.doc.close()
            os.replace(tmp_path, dest_path)
            tab.load_file(dest_path)
        except Exception as e:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            if working_copy is not None:
                # Não perde o trabalho: continua com a versão em memória
                tab.load_doc(pymupdf.open(stream=working_copy, filetype="pdf"), tab.file_path)
                tab.viewer.go_to_page(curr_p)
                self._on_tab_document_replaced(tab)
            QMessageBox.critical(self, "Erro ao Salvar", f"Não foi possível salvar alterações:\n{e}")
            return False

        tab.viewer.go_to_page(curr_p)
        tab.viewer.mark_saved()
        tab.is_modified = False
        self._on_tab_document_replaced(tab)
        self._update_tab_title(tab)
        self._update_window_title()
        self._add_to_recent(dest_path)
        self.statusBar().showMessage(f"Documento salvo em '{os.path.basename(dest_path)}'!", 5000)
        return True

    def save_document(self):
        if self.current_tab:
            self.save_tab_document(self.current_tab)

    def save_copy_as(self):
        tab = self.current_tab
        if not tab or not tab.doc:
            return
        tab.viewer.canvas.finish_inline_edit()
        dest_path, _ = QFileDialog.getSaveFileName(
            self, "Salvar Cópia do PDF Como", "", "Arquivos PDF (*.pdf)"
        )
        if dest_path:
            try:
                data = tab.viewer.compact_bytes()
                with open(dest_path, "wb") as f:
                    f.write(data)
                self._add_to_recent(dest_path)
                QMessageBox.information(self, "Sucesso", "Cópia do arquivo salva com sucesso!")
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Falha ao salvar cópia:\n{e}")

    def close_tab(self, index):
        if index < 0 or index >= self.tab_widget.count():
            return
        tab = self.tab_widget.widget(index)
        if not isinstance(tab, DocumentTab):
            return

        tab.viewer.canvas.finish_inline_edit()
        if tab.is_modified and tab.doc:
            self.tab_widget.setCurrentIndex(index)
            fname = tab.tab_name
            reply = QMessageBox.question(
                self, "Alterações Não Salvas",
                f"O documento '{fname}' possui alterações não salvas.\nDeseja salvar as alterações antes de fechar a aba?",
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel
            )
            if reply == QMessageBox.StandardButton.Save:
                if not self.save_tab_document(tab):
                    return
            elif reply == QMessageBox.StandardButton.Cancel:
                return

        tab.close_tab()
        self.tab_widget.removeTab(index)

        if self.tab_widget.count() == 0:
            self._on_no_tabs_active()
        else:
            self._on_tab_changed(self.tab_widget.currentIndex())

    def close_current_tab(self):
        curr = self.tab_widget.currentIndex()
        if curr >= 0:
            self.close_tab(curr)

    def close_other_tabs(self, keep_index):
        for i in range(self.tab_widget.count() - 1, -1, -1):
            if i != keep_index:
                self.close_tab(i)

    def close_all_tabs(self):
        for i in range(self.tab_widget.count() - 1, -1, -1):
            self.close_tab(i)

    def close_document(self):
        self.close_current_tab()

    def next_tab(self):
        count = self.tab_widget.count()
        if count > 1:
            next_idx = (self.tab_widget.currentIndex() + 1) % count
            self.tab_widget.setCurrentIndex(next_idx)

    def prev_tab(self):
        count = self.tab_widget.count()
        if count > 1:
            prev_idx = (self.tab_widget.currentIndex() - 1 + count) % count
            self.tab_widget.setCurrentIndex(prev_idx)

    def _duplicate_tab(self, tab_idx):
        tab = self.tab_widget.widget(tab_idx)
        if isinstance(tab, DocumentTab) and tab.file_path and os.path.exists(tab.file_path):
            new_tab = DocumentTab(self)
            new_tab.load_file(tab.file_path)
            new_tab.pageChanged.connect(self._on_tab_page_changed)
            new_tab.zoomChanged.connect(self._on_tab_zoom_changed)
            new_tab.statusMessage.connect(self._on_tab_status_message)
            new_tab.documentModified.connect(self._on_tab_document_modified)
            new_tab.documentReplaced.connect(self._on_tab_document_replaced)
            self._apply_theme_to_tab(new_tab)
            new_tab.viewer.go_to_page(tab.viewer.current_page_idx)
            idx = self.tab_widget.addTab(new_tab, f"{new_tab.display_title} (Cópia)")
            self.tab_widget.setTabToolTip(idx, tab.file_path)
            self._setup_tab_close_button(idx)
            self.tab_widget.setCurrentIndex(idx)

    def _open_file_folder(self, file_path):
        if not file_path or not os.path.exists(file_path):
            return
        import subprocess
        try:
            subprocess.Popen(['explorer', '/select,', os.path.normpath(file_path)])
        except Exception:
            pass

    def _on_tab_bar_context_menu(self, pos):
        tab_idx = self.tab_widget.tabBar().tabAt(pos)
        if tab_idx < 0:
            return
        tab = self.tab_widget.widget(tab_idx)
        menu = QMenu(self)

        act_close = menu.addAction("✖ Fechar Esta Aba")
        act_close.triggered.connect(lambda: self.close_tab(tab_idx))

        act_close_others = menu.addAction("✖ Fechar Outras Abas")
        act_close_others.triggered.connect(lambda: self.close_other_tabs(tab_idx))

        act_close_all = menu.addAction("✖ Fechar Todas as Abas")
        act_close_all.triggered.connect(self.close_all_tabs)

        menu.addSeparator()

        if isinstance(tab, DocumentTab) and tab.file_path and os.path.exists(tab.file_path):
            act_dup = menu.addAction("📄 Duplicar em Nova Aba")
            act_dup.triggered.connect(lambda: self._duplicate_tab(tab_idx))

            act_folder = menu.addAction("📂 Abrir Pasta no Explorer")
            act_folder.triggered.connect(lambda: self._open_file_folder(tab.file_path))

        menu.exec(self.tab_widget.tabBar().mapToGlobal(pos))

    def _on_tab_changed(self, index):
        tab = self.current_tab
        if tab and tab.doc:
            self.stack.setCurrentWidget(self.tab_widget)
            self.search_bar.set_document(tab.doc)

            total = len(tab.doc)
            curr = tab.viewer.current_page_idx + 1
            self.spin_page.blockSignals(True)
            self.spin_page.setMaximum(max(1, total))
            self.spin_page.setValue(curr)
            self.spin_page.blockSignals(False)
            self.lbl_total_pages.setText(f" / {total} ")

            percent = int(tab.viewer.zoom * 100)
            self.combo_zoom.blockSignals(True)
            self.combo_zoom.setEditText(f"{percent}%")
            self.combo_zoom.blockSignals(False)

            self.btn_sidebar.blockSignals(True)
            self.btn_sidebar.setChecked(tab.sidebar.isVisible())
            self.btn_sidebar.blockSignals(False)

            self._update_window_title()
            self._update_undo_actions()
            self.status_label.setText(f"Aba ativa: {tab.tab_name}")
            self._set_controls_enabled(True)
        else:
            self._on_no_tabs_active()

    def _on_no_tabs_active(self):
        self.stack.setCurrentWidget(self.empty_widget)
        self.search_bar.clear_search()
        self.search_bar.hide()
        self.spin_page.blockSignals(True)
        self.spin_page.setMaximum(1)
        self.spin_page.setValue(1)
        self.spin_page.blockSignals(False)
        self.lbl_total_pages.setText(" / 0 ")
        self.setWindowTitle("Leitor e Editor de PDF")
        self.status_label.setText("Nenhum arquivo aberto")
        self._set_controls_enabled(False)
        self._update_undo_actions()

    def _on_tab_page_changed(self, tab, current_page, total_pages):
        if tab == self.current_tab:
            self.spin_page.blockSignals(True)
            self.spin_page.setValue(current_page)
            self.spin_page.blockSignals(False)
            if tab.file_path:
                if "last_pages" not in self.config:
                    self.config["last_pages"] = {}
                self.config["last_pages"][tab.file_path] = current_page - 1
                self._save_config()

    def _on_tab_zoom_changed(self, tab, zoom):
        if tab == self.current_tab:
            percent = int(zoom * 100)
            self.combo_zoom.blockSignals(True)
            self.combo_zoom.setEditText(f"{percent}%")
            self.combo_zoom.blockSignals(False)

    def _on_tab_status_message(self, tab, msg):
        if tab == self.current_tab:
            self.statusBar().showMessage(msg, 5000)

    def _on_tab_document_modified(self, tab):
        self._update_tab_title(tab)
        if tab == self.current_tab:
            self._update_window_title()
            self._update_undo_actions()

    def _on_tab_document_replaced(self, tab):
        """O documento da aba é outro objeto: atualiza a busca e o contador de páginas"""
        if tab != self.current_tab or not tab.doc:
            return
        self.search_bar.set_document(tab.doc)
        total = len(tab.doc)
        self.spin_page.blockSignals(True)
        self.spin_page.setMaximum(max(1, total))
        self.spin_page.setValue(tab.viewer.current_page_idx + 1)
        self.spin_page.blockSignals(False)
        self.lbl_total_pages.setText(f" / {total} ")

    def _update_undo_actions(self):
        viewer = self.viewer
        for action, name, label, keys in (
            (self.act_undo, "Desfazer", viewer.undo_label if viewer else None, "Ctrl+Z"),
            (self.act_redo, "Refazer", viewer.redo_label if viewer else None, "Ctrl+Y"),
        ):
            action.setEnabled(label is not None)
            action.setToolTip(f"{name}: {label} ({keys})" if label else f"{name} ({keys})")

    def _setup_tab_close_button(self, idx):
        bar = self.tab_widget.tabBar()
        btn = bar.tabButton(idx, QTabBar.ButtonPosition.RightSide)
        if btn:
            theme_name = self.config.get("theme", "light")
            icon_map = {
                "dark": "close_tab_dark.svg",
                "sepia": "close_tab_sepia.svg",
                "light": "close_tab_light.svg",
            }
            icon_file = icon_map.get(theme_name, "close_tab_light.svg")
            icon_path = get_resource_path(os.path.join("icons", icon_file))
            if os.path.exists(icon_path):
                btn.setIcon(QIcon(icon_path))
            btn.setToolTip("Fechar Aba (Ctrl+W)")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)

    def _update_tab_title(self, tab):
        idx = self.tab_widget.indexOf(tab)
        if idx >= 0:
            self.tab_widget.setTabText(idx, tab.display_title)
            if tab.file_path:
                self.tab_widget.setTabToolTip(idx, tab.file_path)

    def _update_window_title(self):
        tab = self.current_tab
        if tab and tab.doc:
            fname = tab.tab_name
            mod = "• " if tab.is_modified else ""
            self.setWindowTitle(f"{mod}{fname} - Leitor e Editor de PDF")
        else:
            self.setWindowTitle("Leitor e Editor de PDF")

    def _apply_theme_to_tab(self, tab):
        theme_name = self.config.get("theme", "light")
        is_dark = (theme_name == "dark")
        page_filter = "sepia" if theme_name == "sepia" else "normal"
        tab.viewer.set_ui_theme(is_dark)
        tab.viewer.set_page_filter(page_filter)

    def _set_controls_enabled(self, enabled):
        self.btn_save.setEnabled(enabled)
        self.spin_page.setEnabled(enabled)
        self.combo_zoom.setEnabled(enabled)
        self.btn_sidebar.setEnabled(enabled)
        if hasattr(self, "act_ocr_page"):
            self.act_ocr_page.setEnabled(enabled)
        if hasattr(self, "act_manage_images"):
            self.act_manage_images.setEnabled(enabled)

    def eventFilter(self, obj, event):
        """Fecha uma aba ao clicar com o botão do meio sobre ela."""
        if obj is self.tab_widget.tabBar() and event.type() == QEvent.Type.MouseButtonRelease:
            if event.button() == Qt.MouseButton.MiddleButton:
                idx = obj.tabAt(event.position().toPoint())
                if idx >= 0:
                    self.close_tab(idx)
                    return True
        return super().eventFilter(obj, event)

    def open_external_files(self, file_paths):
        """Recebe pedidos de outra instância do app e abre cada PDF numa aba."""
        opened = False
        for path in file_paths or []:
            if path and os.path.exists(path) and path.lower().endswith(".pdf"):
                if self.open_pdf_file(path, switch_to=True):
                    opened = True
        # Traz a janela existente para a frente (restaura se estiver minimizada)
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()
        if opened:
            self.statusBar().showMessage("Ficheiro aberto em aba na janela existente.", 4000)

    def closeEvent(self, event):
        for i in range(self.tab_widget.count()):
            tab = self.tab_widget.widget(i)
            if isinstance(tab, DocumentTab):
                tab.viewer.canvas.finish_inline_edit()
            if isinstance(tab, DocumentTab) and tab.is_modified and tab.doc:
                self.tab_widget.setCurrentIndex(i)
                fname = tab.tab_name
                reply = QMessageBox.question(
                    self, "Alterações Não Salvas",
                    f"O documento '{fname}' possui alterações não salvas.\nDeseja salvar antes de fechar o aplicativo?",
                    QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel
                )
                if reply == QMessageBox.StandardButton.Save:
                    if not self.save_tab_document(tab):
                        event.ignore()
                        return
                elif reply == QMessageBox.StandardButton.Cancel:
                    event.ignore()
                    return

        # Fecha recursos de todas as abas
        for i in range(self.tab_widget.count()):
            tab = self.tab_widget.widget(i)
            if isinstance(tab, DocumentTab):
                tab.close_tab()

        if self.instance_server:
            self.instance_server.close()

        event.accept()

    def prompt_export_page_pdf(self, page_idx=None):
        """Exporta uma página específica (ou a página atual) para um arquivo PDF independente"""
        if not self.doc or len(self.doc) == 0:
            QMessageBox.information(self, "Aviso", "Nenhum documento aberto para exportar.")
            return

        self.viewer.canvas.finish_inline_edit()
        target_idx = self.viewer.current_page_idx if page_idx is None else page_idx
        if target_idx < 0 or target_idx >= len(self.doc):
            return

        base_name = "documento"
        if self.current_file_path:
            base_name = os.path.splitext(os.path.basename(self.current_file_path))[0]
        suggested_name = f"{base_name}_pagina_{target_idx + 1}.pdf"

        dest_path, _ = QFileDialog.getSaveFileName(
            self, f"Exportar Página {target_idx + 1} como PDF", suggested_name, "Arquivos PDF (*.pdf)"
        )
        if dest_path:
            if self.viewer.export_page_as_pdf(target_idx, dest_path):
                self.statusBar().showMessage(f"Página {target_idx + 1} exportada para '{os.path.basename(dest_path)}'!", 5000)
                QMessageBox.information(self, "Sucesso", f"Página {target_idx + 1} exportada com sucesso como PDF!")

    def prompt_export_page_image(self, page_idx=None):
        """Exporta uma página específica (ou a página atual) como arquivo de imagem (PNG/JPG)"""
        if not self.doc or len(self.doc) == 0:
            QMessageBox.information(self, "Aviso", "Nenhum documento aberto para exportar.")
            return

        self.viewer.canvas.finish_inline_edit()
        target_idx = self.viewer.current_page_idx if page_idx is None else page_idx
        if target_idx < 0 or target_idx >= len(self.doc):
            return

        base_name = "documento"
        if self.current_file_path:
            base_name = os.path.splitext(os.path.basename(self.current_file_path))[0]
        suggested_name = f"{base_name}_pagina_{target_idx + 1}.png"

        dest_path, selected_filter = QFileDialog.getSaveFileName(
            self, f"Exportar Página {target_idx + 1} como Imagem", suggested_name,
            "Imagem PNG (*.png);;Imagem JPEG (*.jpg *.jpeg)"
        )
        if dest_path:
            if self.viewer.export_page_as_image(target_idx, dest_path, dpi=200):
                self.statusBar().showMessage(f"Página {target_idx + 1} exportada como imagem!", 5000)
                QMessageBox.information(self, "Sucesso", f"Página {target_idx + 1} exportada com sucesso como imagem!")

    def prompt_split_pages(self):
        """Abre o diálogo avançado para separar páginas, extrair intervalo ou exportar todas"""
        if not self.doc or len(self.doc) == 0:
            QMessageBox.information(self, "Aviso", "Nenhum documento aberto para separar páginas.")
            return

        self.viewer.canvas.finish_inline_edit()
        dlg = SplitPagesDialog(len(self.doc), self.viewer.current_page_idx, parent=self)
        if dlg.exec() == SplitPagesDialog.DialogCode.Accepted:
            pages = dlg.get_pages()
            mode = dlg.get_output_mode()
            base_name = "documento"
            if self.current_file_path:
                base_name = os.path.splitext(os.path.basename(self.current_file_path))[0]

            if mode == "single_pdf":
                suggested_name = f"{base_name}_extracao_{len(pages)}pags.pdf"
                dest_path, _ = QFileDialog.getSaveFileName(
                    self, "Salvar Páginas em Novo PDF", suggested_name, "Arquivos PDF (*.pdf)"
                )
                if dest_path:
                    if self.viewer.export_pages_as_pdf(pages, dest_path):
                        self.statusBar().showMessage("Páginas exportadas com sucesso!", 5000)
                        QMessageBox.information(
                            self, "Sucesso",
                            f"Foram exportadas {len(pages)} página(s) para o arquivo:\n{dest_path}"
                        )

            elif mode == "split_multiple":
                dest_dir = QFileDialog.getExistingDirectory(
                    self, "Selecione a Pasta de Destino para as Páginas Separadas"
                )
                if dest_dir:
                    count = self.viewer.split_pages_to_folder(pages, dest_dir, base_name=base_name)
                    self.statusBar().showMessage(f"{count} páginas separadas salvas com sucesso!", 5000)
                    QMessageBox.information(
                        self, "Sucesso",
                        f"{count} arquivo(s) PDF individual(is) gerado(s) com sucesso na pasta:\n{dest_dir}"
                    )

            elif mode == "images":
                img_fmt, dpi = dlg.get_image_options()
                if len(pages) == 1:
                    pno = pages[0]
                    suggested_name = f"{base_name}_pag_{pno + 1}.{img_fmt}"
                    dest_path, _ = QFileDialog.getSaveFileName(
                        self, "Salvar Imagem da Página", suggested_name,
                        f"Imagem {img_fmt.upper()} (*.{img_fmt})"
                    )
                    if dest_path:
                        if self.viewer.export_page_as_image(pno, dest_path, dpi=dpi):
                            self.statusBar().showMessage("Imagem exportada com sucesso!", 5000)
                            QMessageBox.information(self, "Sucesso", "Imagem da página exportada com sucesso!")
                else:
                    dest_dir = QFileDialog.getExistingDirectory(
                        self, "Selecione a Pasta de Destino para as Imagens"
                    )
                    if dest_dir:
                        count = self.viewer.export_pages_as_images(
                            pages, dest_dir, base_name=base_name, img_format=img_fmt, dpi=dpi
                        )
                        self.statusBar().showMessage(f"{count} imagens salvas com sucesso!", 5000)
                        QMessageBox.information(
                            self, "Sucesso",
                            f"{count} imagem(ns) exportada(s) com sucesso na pasta:\n{dest_dir}"
                        )

    def split_all_to_folder(self):
        """Separa todas as folhas, uma por arquivo, numa pasta nova"""
        if not self.doc or len(self.doc) == 0:
            path, _ = QFileDialog.getOpenFileName(
                self, "Escolha o PDF a Separar", "", "Arquivos PDF (*.pdf)"
            )
            if not path or not self.open_pdf_file(path):
                return
        self.viewer.canvas.finish_inline_edit()

        parent_dir = QFileDialog.getExistingDirectory(
            self, "Onde Guardar as Folhas Separadas?",
            os.path.dirname(self.current_file_path) if self.current_file_path else ""
        )
        if not parent_dir:
            return

        base_name = "documento"
        if self.current_file_path:
            base_name = os.path.splitext(os.path.basename(self.current_file_path))[0]

        # Pasta própria e nova, para nunca substituir arquivos existentes
        dest_dir = os.path.join(parent_dir, f"{base_name}_folhas")
        number = 2
        while os.path.exists(dest_dir):
            dest_dir = os.path.join(parent_dir, f"{base_name}_folhas_{number}")
            number += 1
        try:
            os.makedirs(dest_dir)
        except OSError as e:
            QMessageBox.critical(self, "Erro", f"Não foi possível criar a pasta:\n{e}")
            return

        total = len(self.doc)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            count = self.viewer.split_pages_to_folder(list(range(total)), dest_dir, base_name=base_name)
        finally:
            QApplication.restoreOverrideCursor()
        if count == total:
            self.statusBar().showMessage(f"{count} folhas separadas!", 5000)
            QMessageBox.information(
                self, "Folhas Separadas", f"{count} arquivo(s) PDF guardado(s) em:\n{dest_dir}"
            )
            os.startfile(dest_dir)

    def prompt_merge_files(self):
        """Junta vários PDFs e imagens num único arquivo e abre o resultado"""
        dlg = MergePdfDialog(self)
        if dlg.exec() != MergePdfDialog.DialogCode.Accepted:
            return
        paths = dlg.get_files()
        dest_path, _ = QFileDialog.getSaveFileName(
            self, "Salvar PDF Junto Como",
            os.path.join(os.path.dirname(paths[0]), "documento_junto.pdf"), "Arquivos PDF (*.pdf)"
        )
        if not dest_path:
            return
        for i in range(self.tab_widget.count()):
            tab = self.tab_widget.widget(i)
            open_path = tab.file_path if isinstance(tab, DocumentTab) else None
            if open_path and os.path.normcase(os.path.abspath(open_path)) == os.path.normcase(os.path.abspath(dest_path)):
                QMessageBox.warning(self, "Arquivo Aberto", "Esse arquivo está aberto numa aba. Escolha outro nome.")
                return

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            with merge_files(paths) as doc:
                doc.save(dest_path, garbage=3, deflate=True)
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "Erro ao Juntar", f"Não foi possível juntar os arquivos:\n{e}")
            return
        QApplication.restoreOverrideCursor()
        if self.open_pdf_file(dest_path):
            self.statusBar().showMessage(f"{len(paths)} arquivos juntos em '{os.path.basename(dest_path)}'!", 6000)

    def prompt_import_pdf(self, insert_at=None):
        """Abre diálogo para importar páginas de outro arquivo PDF"""
        curr_idx = self.viewer.current_page_idx if self.doc else 0
        total_p = len(self.doc) if self.doc else 0

        dlg = ImportPdfDialog(curr_idx, total_p, parent=self)
        if dlg.exec() == ImportPdfDialog.DialogCode.Accepted:
            src_file, pages_to_import, target_pos = dlg.get_data()
            if insert_at is not None:
                target_pos = insert_at

            if not self.doc:
                if pages_to_import is None:
                    self.open_pdf_file(src_file)
                    return
                else:
                    doc = pymupdf.open()
                    with pymupdf.open(src_file) as src:
                        for pno in pages_to_import:
                            doc.insert_pdf(src, from_page=pno, to_page=pno)
                    self.create_new_tab_with_doc(doc)
                    return

            success = self.viewer.insert_pdf_pages(src_file, target_pos, pages_to_import)
            if success:
                self._sync_ui_after_pages_changed()

    def prompt_import_image(self, insert_at=None):
        """Abre diálogo para importar uma ou mais imagens como novas páginas do documento"""
        curr_idx = self.viewer.current_page_idx if self.doc else 0
        total_p = len(self.doc) if self.doc else 0

        dlg = ImportImageDialog(curr_idx, total_p, parent=self)
        if dlg.exec() == ImportImageDialog.DialogCode.Accepted:
            images, target_pos, fit_to_a4 = dlg.get_data()
            if insert_at is not None:
                target_pos = insert_at

            if not self.doc:
                builder = PDFViewer()
                if builder.insert_image_pages(images, 0, fit_to_a4=fit_to_a4):
                    self.create_new_tab_with_doc(builder.doc)
                return

            success = self.viewer.insert_image_pages(images, target_pos, fit_to_a4=fit_to_a4)
            if success:
                self._sync_ui_after_pages_changed()

    def prompt_create_pdf(self):
        """Abre o diálogo avançado para criar um novo PDF a partir de PDFs, imagens e textos"""
        dlg = CreatePdfDialog(self)
        if dlg.exec() == CreatePdfDialog.DialogCode.Accepted:
            if dlg.created_file_path:
                self.open_pdf_file(dlg.created_file_path)
            elif dlg.created_doc:
                tab = self.create_new_tab_with_doc(dlg.created_doc, file_path=None, title=dlg.document_title)
                tab.is_modified = True
                self._update_tab_title(tab)
                self.statusBar().showMessage("Novo documento PDF criado com sucesso!", 5000)

    def prompt_add_text_page(self, insert_at=None):
        """Abre diálogo para criar e inserir uma nova página de texto no documento"""
        curr_idx = self.viewer.current_page_idx if self.doc else 0
        total_p = len(self.doc) if self.doc else 0

        dlg = AddTextPageDialog(curr_idx, total_p, show_position=(total_p > 0 and insert_at is None), parent=self)
        if dlg.exec() == AddTextPageDialog.DialogCode.Accepted:
            title, content, size, orient, color, bg_color, align_code, target_pos = dlg.get_data()
            if insert_at is not None:
                target_pos = insert_at

            if not self.doc:
                doc = pymupdf.open()
                from dialogs import add_text_pages_to_doc
                add_text_pages_to_doc(
                    doc, text=content, title=title, orientation=orient,
                    font_size=size, text_color=color, bg_color=bg_color,
                    align_code=align_code, insert_pos=0
                )
                tab = self.create_new_tab_with_doc(doc, file_path=None, title=title or "Novo Documento")
                tab.is_modified = True
                self._update_tab_title(tab)
                self.statusBar().showMessage("Novo documento com página de texto criado!", 5000)
                return

            success = self.viewer.insert_text_page(
                text=content, title=title, insert_at_idx=target_pos,
                orientation=orient, font_size=size, text_color=color,
                bg_color=bg_color, align_code=align_code
            )
            if success:
                self._sync_ui_after_pages_changed()

    def prompt_go_to_page(self):
        """Navega rapidamente até uma página indicada pelo usuário"""
        if not self.doc or len(self.doc) == 0:
            return
        from PyQt6.QtWidgets import QInputDialog
        total = len(self.doc)
        curr = self.viewer.current_page_idx + 1
        page_num, ok = QInputDialog.getInt(
            self, "Ir para Página", f"Digite o número da página (1 a {total}):",
            curr, 1, total, 1
        )
        if ok and 1 <= page_num <= total:
            self.viewer.go_to_page(page_num - 1)

    def _on_find_next_triggered(self):
        if not self.doc:
            return
        if not self.search_bar.isVisible():
            self.toggle_search()
        else:
            self.search_bar.find_next()

    def _on_find_prev_triggered(self):
        if not self.doc:
            return
        if not self.search_bar.isVisible():
            self.toggle_search()
        else:
            self.search_bar.find_prev()

    def _on_escape_pressed(self):
        if self.search_bar.isVisible():
            self.search_bar.close_search()
        elif self.active_tool_name != "select":
            self._set_active_tool("select")
            if hasattr(self, 'act_tool_select'):
                self.act_tool_select.setChecked(True)

    def _prompt_rotate_specific_page(self, page_idx):
        if not self.doc or page_idx < 0 or page_idx >= len(self.doc):
            return
        self.viewer.rotate_specific_page_permanent(page_idx, 90)

    def _prompt_delete_specific_page(self, page_idx):
        if not self.doc or page_idx < 0 or page_idx >= len(self.doc):
            return
        reply = QMessageBox.question(
            self, "Excluir Página",
            f"Deseja realmente excluir permanentemente a Página {page_idx + 1} do documento?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            if self.viewer.delete_specific_page(page_idx):
                self._sync_ui_after_pages_changed()

    def _prompt_delete_page(self):
        if self.viewer:
            self._prompt_delete_specific_page(self.viewer.current_page_idx)

    def _prompt_rotate_page_perm(self):
        if self.viewer:
            self._prompt_rotate_specific_page(self.viewer.current_page_idx)

    def prompt_ocr_page(self, page_idx=None):
        """Executa OCR na página atual (ou indicada) e permite aplicar texto pesquisável ou editável."""
        if not self.doc or not self.viewer or len(self.doc) == 0:
            QMessageBox.information(self, "Aviso", "Nenhum documento aberto para aplicar OCR.")
            return
        target_idx = self.viewer.current_page_idx if page_idx is None else page_idx
        if target_idx < 0 or target_idx >= len(self.doc):
            return
        img_bytes, dpi_size, target_rect = self.viewer.render_page_for_ocr(target_idx, dpi=220)
        if not img_bytes:
            return
        self._run_ocr_dialog(
            img_bytes, "png", target_idx, target_rect, dpi_size,
            title=f"OCR — Página {target_idx + 1}",
        )

    def _on_ocr_image_requested(self, image_info):
        """Executa OCR numa imagem embutida específica da página atual."""
        if not self.doc or not self.viewer:
            return
        page_idx = self.viewer.current_page_idx
        img_bytes, ext, size = self.viewer.extract_image_bytes(image_info, page_idx=page_idx)
        if not img_bytes:
            return
        self._run_ocr_dialog(
            img_bytes, ext, page_idx, image_info["rect"], size,
            title=f"OCR — Imagem (Página {page_idx + 1})",
        )

    def _run_ocr_dialog(self, img_bytes, ext, page_idx, target_rect, img_size, title):
        dlg = OcrResultDialog(img_bytes, ext=ext, title=title, can_replace_area=True, parent=self)
        if dlg.exec() != OcrResultDialog.DialogCode.Accepted:
            return
        text = dlg.get_text()
        action = dlg.chosen_action
        if action == "layer" and dlg.ocr_result:
            self.viewer.apply_ocr_text_layer(page_idx, dlg.ocr_result, target_rect, dpi_size=img_size)
        elif action == "replace":
            size, color, fill = dlg.get_style()
            self.viewer.replace_area_with_ocr_text(page_idx, target_rect, text, size, color, fill)
        elif action == "new_page":
            self.viewer.insert_text_page(text=text, title=title, insert_at_idx=page_idx + 1)
            self._sync_ui_after_pages_changed()

    def prompt_manage_page_images(self, page_idx=None):
        """Abre o gestor de imagens embutidas da página atual."""
        if not self.doc or not self.viewer or len(self.doc) == 0:
            QMessageBox.information(self, "Aviso", "Nenhum documento aberto.")
            return
        target_idx = self.viewer.current_page_idx if page_idx is None else page_idx
        if target_idx < 0 or target_idx >= len(self.doc):
            return
        self.viewer.go_to_page(target_idx)
        dlg = PageImagesDialog(self.doc, target_idx, parent=self)
        if dlg.exec() != PageImagesDialog.DialogCode.Accepted or not dlg.selected_image:
            return
        info = dlg.selected_image
        if dlg.selected_action == "ocr":
            self._on_ocr_image_requested(info)
        elif dlg.selected_action == "replace" and dlg.replacement_path:
            self.viewer.replace_image_in_rect(info["rect"], dlg.replacement_path)
        elif dlg.selected_action == "delete":
            self.viewer.delete_image_in_rect(info["rect"])

    def _sync_ui_after_pages_changed(self):
        """Sincroniza os contadores, sidebar e busca após adicionar ou remover páginas"""
        if not self.doc:
            return
        total = len(self.doc)
        curr = self.viewer.current_page_idx + 1
        self.spin_page.blockSignals(True)
        self.spin_page.setMaximum(max(1, total))
        self.spin_page.setValue(curr)
        self.spin_page.blockSignals(False)
        self.lbl_total_pages.setText(f" / {total} ")
        self.search_bar.set_document(self.doc)
        self._update_window_title()

    def print_document(self):
        if not self.doc:
            QMessageBox.information(self, "Aviso", "Nenhum documento aberto para imprimir.")
            return

        self.viewer.canvas.finish_inline_edit()
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        print_dialog = QPrintDialog(printer, self)
        print_dialog.setWindowTitle("Imprimir Documento PDF")

        if print_dialog.exec() == QPrintDialog.DialogCode.Accepted:
            painter = QPainter(printer)
            total = len(self.doc)
            from_page = 0
            to_page = total

            if printer.fromPage() > 0:
                from_page = max(0, printer.fromPage() - 1)
            if printer.toPage() > 0:
                to_page = min(total, printer.toPage())

            for i in range(from_page, to_page):
                if i > from_page:
                    printer.newPage()
                page = self.doc.load_page(i)
                matrix = pymupdf.Matrix(2.0, 2.0)
                pix = page.get_pixmap(matrix=matrix, alpha=False)
                qimg = QImage(
                    pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888
                )
                rect = printer.pageRect(QPrinter.Unit.DevicePixel)
                painter.drawImage(rect, qimg)

            painter.end()
            QMessageBox.information(self, "Imprimir", "Trabalho de impressão enviado com sucesso!")

    def show_properties(self):
        if not self.doc or not self.current_file_path:
            QMessageBox.information(self, "Aviso", "Nenhum arquivo aberto.")
            return
        dlg = PropertiesDialog(self.doc, self.current_file_path, self)
        dlg.exec()

    def show_about(self, initial_tab=0):
        dlg = AboutDialog(initial_tab=initial_tab, parent=self)
        dlg.exec()

    def toggle_sidebar(self):
        if not self.sidebar:
            return
        is_visible = self.sidebar.isVisible()
        self.sidebar.setVisible(not is_visible)
        self.btn_sidebar.setChecked(not is_visible)

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def toggle_search(self):
        if not self.doc:
            return
        if self.search_bar.isVisible():
            self.search_bar.close_search()
        else:
            self.search_bar.show_and_focus()

    def _on_search_match_selected(self, page_idx, match_idx_on_page, page_matches):
        if self.viewer:
            self.viewer.go_to_page(page_idx)
            self.viewer.set_search_matches(page_matches, match_idx_on_page)

    def _on_search_closed(self):
        if self.viewer:
            self.viewer.set_search_matches([])

    def _on_combo_zoom_changed(self, text):
        if not self.viewer:
            return
        if text == "Ajustar Largura":
            self.viewer.fit_width()
        elif text == "Ajustar Página":
            self.viewer.fit_page()
        else:
            try:
                val = float(text.replace("%", "").strip()) / 100.0
                self.viewer.set_zoom(val)
            except ValueError:
                pass

    def _on_quick_theme_changed(self, index):
        modes = ["light", "dark", "sepia"]
        if 0 <= index < len(modes):
            self._apply_theme(modes[index])

    def _apply_theme(self, theme_name):
        if theme_name not in ("light", "dark", "sepia"):
            theme_name = "light"
        self.config["theme"] = theme_name
        self._save_config()

        self.setStyleSheet(get_theme_stylesheet(theme_name))
        self.search_bar.setStyleSheet(get_search_bar_style(theme_name))

        idx_map = {"light": 0, "dark": 1, "sepia": 2}
        self.combo_theme.blockSignals(True)
        self.combo_theme.setCurrentIndex(idx_map[theme_name])
        self.combo_theme.blockSignals(False)

        # Atualiza todas as abas abertas e seus botões de fechar
        for i in range(self.tab_widget.count()):
            tab = self.tab_widget.widget(i)
            if isinstance(tab, DocumentTab):
                self._apply_theme_to_tab(tab)
            self._setup_tab_close_button(i)

    # Suporte a Arrastar e Soltar (Drag & Drop)
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith(".pdf"):
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event):
        opened_any = False
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if file_path.lower().endswith(".pdf") and os.path.exists(file_path):
                if self.open_pdf_file(file_path):
                    opened_any = True
        if opened_any:
            event.acceptProposedAction()

    # Gerenciamento de Histórico e Configurações
    def _load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"recent_files": [], "last_pages": {}, "theme": "light"}

    def _save_config(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def _add_to_recent(self, file_path):
        if "recent_files" not in self.config:
            self.config["recent_files"] = []
        recents = self.config["recent_files"]
        if file_path in recents:
            recents.remove(file_path)
        recents.insert(0, file_path)
        self.config["recent_files"] = recents[:10]
        self._save_config()
        self._update_recent_menu()

    def _update_recent_menu(self):
        self.recent_menu.clear()
        recents = self.config.get("recent_files", [])
        if not recents:
            empty_action = QAction("Nenhum arquivo recente", self)
            empty_action.setEnabled(False)
            self.recent_menu.addAction(empty_action)
            return

        for path in recents:
            if os.path.exists(path):
                action = QAction(f"{os.path.basename(path)} ({path})", self)
                action.triggered.connect(lambda checked, p=path: self.open_pdf_file(p))
                self.recent_menu.addAction(action)

        self.recent_menu.addSeparator()
        clear_action = QAction("Limpar Histórico Recente", self)
        clear_action.triggered.connect(self._clear_recent)
        self.recent_menu.addAction(clear_action)

    def _clear_recent(self):
        self.config["recent_files"] = []
        self._save_config()
        self._update_recent_menu()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Leitor e Editor de PDF")
    app.setStyle("Fusion")

    initial_files = []
    if len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            cleaned_arg = arg.strip("\"'")
            if os.path.isfile(cleaned_arg) or cleaned_arg.lower().endswith(".pdf"):
                initial_files.append(os.path.abspath(cleaned_arg))

    # Instância única: encaminha ficheiros para a janela já aberta em abas
    server_name = get_server_name()
    if send_to_existing_instance(initial_files, server_name=server_name):
        sys.exit(0)

    icon_path = get_resource_path("app_icon.ico")
    if os.path.exists(icon_path):
        app_icon = QIcon(icon_path)
        app.setWindowIcon(app_icon)
    else:
        app_icon = None

    window_holder = []
    instance_server = SingleInstanceServer(
        on_files_received=lambda files: window_holder[0].open_external_files(files) if window_holder else None,
        server_name=server_name,
        parent=app,
    )
    instance_server.start()

    window = PDFReaderMainWindow(
        initial_files if initial_files else None,
        instance_server=instance_server,
    )
    window_holder.append(window)
    if app_icon:
        window.setWindowIcon(app_icon)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
