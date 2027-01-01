"""
Sistema visual e temas de alto contraste da interface (inspirado nas diretrizes Impeccable).

Princípios aplicados:
- Modo Operate / Read: estabilidade, escaneabilidade e hierarquia clara.
- Sem preto puro (#000) nem branco puro (#fff): todos os neutros são levemente
  matizados em direção ao matiz da paleta (slate-indigo / obsidian / papel sépia).
- Estratégia de cor contida (Restrained): um único acento funcional por tema (<= 10%).
- Contraste AA/AAA garantido em barras, abas, menus, campos e modais.
"""

import os
import sys
from typing import Dict


def get_icon_path(rel_path: str) -> str:
    """Resolve caminhos de ícones tanto em execução direta quanto empacotado (PyInstaller)."""
    if hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, rel_path).replace("\\", "/")


# ---------------------------------------------------------------------------
# Tokens de cor (derivados de escala perceptualmente uniforme / matizados)
# ---------------------------------------------------------------------------

PALETTES: Dict[str, Dict[str, str]] = {
    "light": {
        "name": "Claro",
        "close_icon": "icons/close_tab_light.svg",
        "bg_window": "#eef1f6",       # canvas externo
        "bg_surface": "#f8f9fc",      # barras, abas ativas, painéis
        "bg_elevated": "#f2f4f8",     # controles e cards sutis
        "bg_hover": "#e4e9f2",
        "bg_pressed": "#d6ddeb",
        "bg_input": "#fcfcfe",
        "bg_tab_idle": "#e7ebf2",
        "border_subtle": "#d7deea",
        "border_strong": "#adb9cd",
        "text_primary": "#161d2b",
        "text_secondary": "#3e4a5e",
        "text_muted": "#627086",
        "text_on_accent": "#f7f9fc",
        "accent": "#2457d6",
        "accent_hover": "#1d48b5",
        "accent_soft": "#e5ecfc",
        "accent_border": "#1b42a6",
        "heading_accent": "#1b3a82",
        "danger": "#c83232",
        "danger_soft": "#fce8e8",
        "scroll_track": "#edf0f5",
        "scroll_thumb": "#b5c0d1",
        "scroll_thumb_hover": "#8b99b0",
        "card_sig_start": "#193572",
        "card_sig_end": "#2457d6",
        "card_sig_border": "#1d48b5",
        "card_sig_text": "#f7f9fc",
        "card_sig_sub": "#d9e3fa",
        "focus_ring": "#2457d6",
    },
    "dark": {
        "name": "Escuro",
        "close_icon": "icons/close_tab_dark.svg",
        "bg_window": "#0f141f",
        "bg_surface": "#161d2c",
        "bg_elevated": "#1d2638",
        "bg_hover": "#263147",
        "bg_pressed": "#121826",
        "bg_input": "#111724",
        "bg_tab_idle": "#1b2333",
        "border_subtle": "#2a354b",
        "border_strong": "#43526e",
        "text_primary": "#e7ecf5",
        "text_secondary": "#b7c2d6",
        "text_muted": "#8796b0",
        "text_on_accent": "#0d1320",
        "accent": "#5aa2ff",
        "accent_hover": "#7ab5ff",
        "accent_soft": "#1b2d4d",
        "accent_border": "#4a8ef0",
        "heading_accent": "#7ab5ff",
        "danger": "#e05252",
        "danger_soft": "#3a1e24",
        "scroll_track": "#101622",
        "scroll_thumb": "#33415c",
        "scroll_thumb_hover": "#4b5c7d",
        "card_sig_start": "#13213c",
        "card_sig_end": "#1e3a6e",
        "card_sig_border": "#4a8ef0",
        "card_sig_text": "#e7ecf5",
        "card_sig_sub": "#b7c2d6",
        "focus_ring": "#5aa2ff",
    },
    "sepia": {
        "name": "Sépia",
        "close_icon": "icons/close_tab_sepia.svg",
        "bg_window": "#e8dfcd",
        "bg_surface": "#f4ede0",
        "bg_elevated": "#ece3d2",
        "bg_hover": "#dfd3bc",
        "bg_pressed": "#d1c2a7",
        "bg_input": "#f7f2e8",
        "bg_tab_idle": "#e2d7c2",
        "border_subtle": "#cfc1a8",
        "border_strong": "#a89578",
        "text_primary": "#2b2116",
        "text_secondary": "#544331",
        "text_muted": "#746049",
        "text_on_accent": "#f8f3ea",
        "accent": "#8f4f1d",
        "accent_hover": "#753f16",
        "accent_soft": "#ead9c3",
        "accent_border": "#6e3b14",
        "heading_accent": "#663612",
        "danger": "#b03227",
        "danger_soft": "#f2dcd6",
        "scroll_track": "#e6dcc8",
        "scroll_thumb": "#b5a488",
        "scroll_thumb_hover": "#8f7d60",
        "card_sig_start": "#5c3314",
        "card_sig_end": "#8f4f1d",
        "card_sig_border": "#6e3b14",
        "card_sig_text": "#f8f3ea",
        "card_sig_sub": "#ead9c3",
        "focus_ring": "#8f4f1d",
    },
}


def _build_theme_qss(p: Dict[str, str]) -> str:
    icon_close = get_icon_path(p["close_icon"])
    icon_white = get_icon_path("icons/close_tab_white.svg")
    return f"""
/* === TEMA: {p["name"].upper()} (Impeccable Design Tokens) === */

QWidget {{
    color: {p["text_primary"]};
    font-family: "Segoe UI Variable Text", "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
}}

QMainWindow {{
    background-color: {p["bg_window"]};
}}

/* Barra de Menus */
QMenuBar {{
    background-color: {p["bg_surface"]};
    color: {p["text_primary"]};
    border-bottom: 1px solid {p["border_subtle"]};
    padding: 2px 8px;
    font-size: 12.5px;
    font-weight: 500;
}}

QMenuBar::item {{
    background-color: transparent;
    color: {p["text_primary"]};
    padding: 5px 10px;
    border-radius: 5px;
}}

QMenuBar::item:selected {{
    background-color: {p["bg_hover"]};
    color: {p["accent"]};
}}

/* Menus Suspensos */
QMenu {{
    background-color: {p["bg_surface"]};
    color: {p["text_primary"]};
    border: 1px solid {p["border_subtle"]};
    border-radius: 8px;
    padding: 5px;
}}

QMenu::item {{
    padding: 6px 26px 6px 12px;
    border-radius: 5px;
    color: {p["text_primary"]};
}}

QMenu::item:selected {{
    background-color: {p["accent"]};
    color: {p["text_on_accent"]};
}}

QMenu::item:disabled {{
    color: {p["text_muted"]};
}}

QMenu::separator {{
    height: 1px;
    background-color: {p["border_subtle"]};
    margin: 5px 8px;
}}

/* Barras de Ferramentas */
QToolBar {{
    background-color: {p["bg_surface"]};
    border-bottom: 1px solid {p["border_subtle"]};
    spacing: 4px;
    padding: 5px 8px;
}}

QToolBar::separator {{
    width: 1px;
    background-color: {p["border_subtle"]};
    margin: 4px 6px;
}}

/* Botões da Barra de Ferramentas */
QToolButton {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 5px 9px;
    color: {p["text_primary"]};
    font-weight: 600;
    font-size: 12px;
}}

QToolButton:hover {{
    background-color: {p["bg_hover"]};
    border-color: {p["border_subtle"]};
    color: {p["accent"]};
}}

QToolButton:pressed {{
    background-color: {p["bg_pressed"]};
}}

QToolButton:checked {{
    background-color: {p["accent"]};
    border: 1px solid {p["accent_border"]};
    color: {p["text_on_accent"]};
}}

QToolButton:disabled {{
    color: {p["text_muted"]};
    background-color: transparent;
    border-color: transparent;
}}

QToolButton::menu-indicator {{
    subcontrol-origin: padding;
    subcontrol-position: center right;
    right: 3px;
}}

/* Entradas: ComboBox, LineEdit, SpinBox, TextEdit */
QComboBox, QLineEdit, QSpinBox, QTextEdit, QPlainTextEdit {{
    background-color: {p["bg_input"]};
    border: 1px solid {p["border_strong"]};
    border-radius: 6px;
    padding: 4px 9px;
    color: {p["text_primary"]};
    font-size: 12.5px;
    selection-background-color: {p["accent"]};
    selection-color: {p["text_on_accent"]};
}}

QComboBox:hover, QLineEdit:hover, QSpinBox:hover, QTextEdit:hover, QPlainTextEdit:hover {{
    border-color: {p["accent"]};
}}

QComboBox:focus, QLineEdit:focus, QSpinBox:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border: 1.5px solid {p["focus_ring"]};
}}

QComboBox::drop-down {{
    border: none;
    width: 20px;
}}

QComboBox QAbstractItemView {{
    background-color: {p["bg_surface"]};
    color: {p["text_primary"]};
    border: 1px solid {p["border_subtle"]};
    border-radius: 6px;
    padding: 3px;
    selection-background-color: {p["accent"]};
    selection-color: {p["text_on_accent"]};
}}

/* Barra de Status */
QStatusBar {{
    background-color: {p["bg_surface"]};
    border-top: 1px solid {p["border_subtle"]};
    color: {p["text_secondary"]};
    font-size: 12px;
    font-weight: 500;
    padding: 2px 8px;
}}

QStatusBar::item {{
    border: none;
}}

QLabel {{
    color: {p["text_primary"]};
}}

/* Abas e Painel Lateral */
QTabWidget::pane {{
    border: 1px solid {p["border_subtle"]};
    background-color: {p["bg_surface"]};
    top: -1px;
}}

QTabBar {{
    background-color: {p["bg_window"]};
}}

QTabBar::tab {{
    background-color: {p["bg_tab_idle"]};
    border: 1px solid {p["border_subtle"]};
    border-bottom: none;
    padding: 7px 14px;
    margin-right: 2px;
    margin-top: 2px;
    border-top-left-radius: 7px;
    border-top-right-radius: 7px;
    color: {p["text_secondary"]};
    font-weight: 600;
    font-size: 12.5px;
}}

QTabBar::tab:hover {{
    background-color: {p["bg_hover"]};
    color: {p["text_primary"]};
}}

QTabBar::tab:selected {{
    background-color: {p["bg_surface"]};
    border-color: {p["border_subtle"]};
    border-top: 2px solid {p["accent"]};
    color: {p["accent"]};
    font-weight: 700;
    margin-top: 0px;
}}

QTabBar::close-button {{
    image: url("{icon_close}");
    subcontrol-position: right;
    subcontrol-origin: padding;
    margin-left: 6px;
    padding: 3px;
    border-radius: 4px;
}}

QTabBar::close-button:hover {{
    image: url("{icon_white}");
    background-color: {p["danger"]};
}}

QTabWidget QToolButton {{
    background-color: {p["bg_elevated"]};
    border: 1px solid {p["border_subtle"]};
    border-radius: 6px;
    padding: 3px 6px;
    color: {p["text_primary"]};
    font-weight: 700;
}}

QTabWidget QToolButton:hover {{
    background-color: {p["bg_hover"]};
    color: {p["accent"]};
}}

QTreeWidget, QListWidget, QTableWidget {{
    background-color: {p["bg_surface"]};
    border: none;
    outline: none;
    color: {p["text_primary"]};
}}

QTreeWidget::item, QListWidget::item {{
    padding: 6px 8px;
    border-radius: 6px;
    color: {p["text_primary"]};
}}

QTreeWidget::item:hover, QListWidget::item:hover {{
    background-color: {p["bg_hover"]};
}}

QTreeWidget::item:selected, QListWidget::item:selected {{
    background-color: {p["accent_soft"]};
    color: {p["accent"]};
    font-weight: 600;
    border: 1px solid {p["accent"]};
}}

/* Botões */
QPushButton {{
    background-color: {p["bg_elevated"]};
    border: 1px solid {p["border_subtle"]};
    border-radius: 6px;
    padding: 7px 14px;
    color: {p["text_primary"]};
    font-weight: 600;
    font-size: 12.5px;
}}

QPushButton:hover {{
    background-color: {p["bg_hover"]};
    border-color: {p["border_strong"]};
}}

QPushButton:pressed {{
    background-color: {p["bg_pressed"]};
}}

QPushButton:disabled {{
    color: {p["text_muted"]};
    background-color: {p["bg_elevated"]};
    border-color: {p["border_subtle"]};
}}

QPushButton#primaryButton {{
    background-color: {p["accent"]};
    color: {p["text_on_accent"]};
    font-weight: 700;
    border: 1px solid {p["accent_border"]};
    padding: 8px 18px;
    border-radius: 7px;
}}

QPushButton#primaryButton:hover {{
    background-color: {p["accent_hover"]};
}}

QPushButton#secondaryButton {{
    background-color: {p["bg_surface"]};
    color: {p["text_primary"]};
    border: 1px solid {p["border_strong"]};
    font-weight: 600;
    padding: 8px 16px;
    border-radius: 7px;
}}

QPushButton#secondaryButton:hover {{
    background-color: {p["bg_hover"]};
    border-color: {p["accent"]};
    color: {p["accent"]};
}}

QPushButton#dangerButton {{
    background-color: {p["danger_soft"]};
    color: {p["danger"]};
    border: 1px solid {p["danger"]};
    font-weight: 600;
    padding: 7px 14px;
    border-radius: 6px;
}}

QPushButton#dangerButton:hover {{
    background-color: {p["danger"]};
    color: {p["text_on_accent"]};
}}

/* Diálogos e Modais */
QDialog {{
    background-color: {p["bg_window"]};
    color: {p["text_primary"]};
}}

QGroupBox {{
    border: 1px solid {p["border_subtle"]};
    border-radius: 8px;
    margin-top: 14px;
    padding: 16px 12px 12px 12px;
    font-weight: 700;
    color: {p["heading_accent"]};
    background-color: {p["bg_surface"]};
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    color: {p["heading_accent"]};
    background-color: {p["bg_surface"]};
    border-radius: 4px;
}}

QRadioButton, QCheckBox {{
    color: {p["text_primary"]};
    font-size: 13px;
    spacing: 8px;
}}

QRadioButton::indicator {{
    width: 15px;
    height: 15px;
    border: 1.5px solid {p["border_strong"]};
    border-radius: 8px;
    background-color: {p["bg_input"]};
}}

QRadioButton::indicator:hover {{
    border-color: {p["accent"]};
}}

QRadioButton::indicator:checked {{
    border-color: {p["accent"]};
    background-color: {p["accent"]};
}}

QLabel#dialogHeader {{
    color: {p["heading_accent"]};
    font-size: 17px;
    font-weight: 700;
    margin-bottom: 2px;
}}

QLabel#dialogSubHeader {{
    color: {p["text_primary"]};
    font-size: 13px;
    font-weight: 500;
}}

QLabel#dialogHint {{
    color: {p["text_muted"]};
    font-size: 11.5px;
}}

QLabel#dialogFieldLabel {{
    font-weight: 700;
    color: {p["text_secondary"]};
}}

QLabel#dialogCard {{
    background-color: {p["bg_surface"]};
    padding: 10px 12px;
    border-radius: 8px;
    border: 1px solid {p["border_subtle"]};
    color: {p["text_primary"]};
}}

QProgressBar {{
    background-color: {p["bg_elevated"]};
    border: 1px solid {p["border_subtle"]};
    border-radius: 5px;
    text-align: center;
    color: {p["text_primary"]};
    font-size: 11.5px;
    font-weight: 600;
}}

QProgressBar::chunk {{
    background-color: {p["accent"]};
    border-radius: 4px;
}}

QScrollArea {{
    border: none;
    background-color: transparent;
}}

QScrollArea > QWidget > QWidget {{
    background-color: transparent;
}}

/* Cards de Conteúdo e Boas-Vindas */
QFrame#aboutCard {{
    background-color: {p["bg_surface"]};
    border: 1px solid {p["border_subtle"]};
    border-radius: 8px;
    padding: 12px;
}}

QFrame#signatureCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {p["card_sig_start"]}, stop:1 {p["card_sig_end"]});
    border: 1px solid {p["card_sig_border"]};
    border-radius: 10px;
    padding: 14px;
}}

QLabel#signatureText {{
    color: {p["card_sig_text"]};
    font-size: 15px;
    font-weight: 700;
}}

QLabel#signatureSub {{
    color: {p["card_sig_sub"]};
    font-size: 12px;
}}

QListWidget#queueList {{
    background-color: {p["bg_input"]};
    border: 1px solid {p["border_strong"]};
    border-radius: 8px;
    padding: 6px;
}}

QListWidget#queueList::item {{
    background-color: {p["bg_surface"]};
    border: 1px solid {p["border_subtle"]};
    border-radius: 6px;
    padding: 8px 10px;
    margin-bottom: 4px;
    color: {p["text_primary"]};
}}

QListWidget#queueList::item:selected {{
    background-color: {p["accent"]};
    color: {p["text_on_accent"]};
    border-color: {p["accent_border"]};
}}

/* Tela de Boas-Vindas */
QFrame#welcomeSurface {{
    background-color: {p["bg_surface"]};
    border: 1px solid {p["border_subtle"]};
    border-radius: 12px;
}}

QLabel#welcomeEyebrow {{
    color: {p["accent"]};
    font-size: 11.5px;
    font-weight: 700;
    letter-spacing: 1px;
}}

QLabel#welcomeTitle {{
    font-size: 28px;
    font-weight: 700;
    color: {p["text_primary"]};
}}

QLabel#welcomeSubtitle {{
    font-size: 14px;
    color: {p["text_secondary"]};
}}

QLabel#welcomeHint {{
    font-size: 12px;
    color: {p["text_muted"]};
}}

QLabel#welcomeSectionLabel {{
    font-size: 11.5px;
    font-weight: 700;
    color: {p["text_muted"]};
}}

QLabel#statusBadge {{
    background-color: {p["accent_soft"]};
    color: {p["accent"]};
    border: 1px solid {p["border_subtle"]};
    border-radius: 10px;
    padding: 2px 9px;
    font-size: 11px;
    font-weight: 700;
}}

/* Barras de Rolagem */
QScrollBar:vertical, QScrollBar:horizontal {{
    border: none;
    background: {p["scroll_track"]};
    width: 11px;
    height: 11px;
    margin: 0px;
}}

QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
    background: {p["scroll_thumb"]};
    min-height: 28px;
    min-width: 28px;
    border-radius: 5px;
    margin: 2px;
}}

QScrollBar::handle:hover {{
    background: {p["scroll_thumb_hover"]};
}}

QScrollBar::add-line, QScrollBar::sub-line {{
    height: 0px;
    width: 0px;
}}

/* Divisores */
QSplitter::handle {{
    background-color: {p["border_subtle"]};
    width: 2px;
}}

QSplitter::handle:hover {{
    background-color: {p["accent"]};
}}
"""


def _build_search_bar_qss(p: Dict[str, str]) -> str:
    return f"""
QFrame#search_bar_frame {{
    background-color: {p["bg_surface"]};
    border-bottom: 1px solid {p["border_subtle"]};
    padding: 4px 10px;
}}
QLabel {{
    color: {p["text_primary"]};
    font-weight: 600;
}}
QPushButton#searchCloseBtn {{
    background-color: transparent;
    border: none;
    border-radius: 4px;
    color: {p["text_secondary"]};
    font-weight: 700;
    font-size: 13px;
    padding: 2px;
}}
QPushButton#searchCloseBtn:hover {{
    background-color: {p["danger_soft"]};
    color: {p["danger"]};
}}
"""


def get_light_theme() -> str:
    return _build_theme_qss(PALETTES["light"])


def get_dark_theme() -> str:
    return _build_theme_qss(PALETTES["dark"])


def get_sepia_theme() -> str:
    return _build_theme_qss(PALETTES["sepia"])


def get_theme_stylesheet(theme_name: str) -> str:
    return _build_theme_qss(PALETTES.get(theme_name, PALETTES["light"]))


def get_search_bar_style(theme_name: str) -> str:
    return _build_search_bar_qss(PALETTES.get(theme_name, PALETTES["light"]))


LIGHT_THEME = get_light_theme()
DARK_THEME = get_dark_theme()
SEPIA_THEME = get_sepia_theme()

SEARCH_BAR_STYLE = get_search_bar_style("light")
SEARCH_BAR_DARK_STYLE = get_search_bar_style("dark")
SEARCH_BAR_SEPIA_STYLE = get_search_bar_style("sepia")
