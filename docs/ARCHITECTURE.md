# Arquitetura do Leitor e Editor de PDF

Este documento descreve a organização modular, os fluxos principais e as decisões técnicas do projeto.

## Visão Geral dos Módulos

| Módulo | Responsabilidade |
| --- | --- |
| `main.py` | Janela principal, menus, barras de ferramentas, gestão de abas, persistência (`config.json`), impressão e ponto de entrada com instância única. |
| `single_instance.py` | IPC local (`QLocalServer` / `QLocalSocket`) para encaminhar novos ficheiros PDF à janela já aberta. |
| `document_tab.py` | Unidade de aba independente (`DocumentTab`) e ecrã inicial (`WelcomePlaceholderWidget`). |
| `pdf_viewer.py` | Visualizador (`PDFViewer`), canvas interativo (`PageCanvas`), editor em linha (`InlineLineEditor`), cache LRU de renderização, histórico Undo/Redo e CRUD de texto/anotações/imagens/OCR. |
| `text_editing.py` | Algoritmo de edição direta de texto original linha a linha (sem dependência da UI). |
| `ocr_engine.py` | Pipeline de OCR (Windows OCR nativo + fallback Tesseract), parsing de linhas/palavras e mapeamento geométrico para PDF. |
| `image_tools_dialog.py` | `OcrWorker` (`QThread`), `OcrResultDialog` e `PageImagesDialog` para OCR e gestão de imagens embutidas. |
| `thumbnails.py` | Painel lateral com miniaturas geradas em segundo plano (`ThumbnailWorker`) e árvore de marcadores (TOC). |
| `search_widget.py` | Barra retrátil de pesquisa com contagem de ocorrências e validação real de `Aa`. |
| `dialogs.py` | Propriedades, Sobre/Atalhos, Editor de Texto, Divisão, Importação, Adição de Página, Criador de PDF e Juntar Ficheiros. |
| `styles.py` | Design tokens (`PALETTES`) e geradores QSS para os temas Claro, Escuro e Sépia. |

## Diagrama de Arquitetura

```mermaid
flowchart TD
    Entry["main() / OS Double-Click"] --> IPC{"Instância já aberta?"}
    IPC -->|Sim| Client["QLocalSocket envia caminhos"]
    Client --> Server["SingleInstanceServer na janela ativa"]
    IPC -->|Não| Server
    Server --> Win["PDFReaderMainWindow"]

    Win --> Tabs["QTabWidget (DocumentTab[])"]
    Win --> Search["SearchBar (Ctrl+F)"]
    Win --> Styles["styles.py (Light / Dark / Sepia)"]

    Tabs --> Side["SidebarWidget (Miniaturas + TOC)"]
    Tabs --> Viewer["PDFViewer + PageCanvas"]

    Viewer --> Cache["Cache LRU (16 páginas)"]
    Viewer --> Undo["Pilha Undo / Redo (50 passos / 300 MB)"]
    Viewer --> TextEdit["text_editing.py"]
    Viewer --> Engine["PyMuPDF / MuPDF C"]
    Viewer --> ImgDlg["image_tools_dialog.py"]
    ImgDlg --> OCR["ocr_engine.py (WinRT OCR / Tesseract)"]
```

## Decisões Técnicas Chave

### 1. Histórico Undo / Redo em Memória
Cada aba mantém duas pilhas (`_undo_stack`, `_redo_stack`) com instantâneos `doc.tobytes()`, limitadas a **50 passos** ou **300 MB**. Antes de qualquer mutação, `_undoable()` pausa a thread de miniaturas (`aboutToModify`) para evitar acessos concorrentes ao mesmo objeto `pymupdf.Document`. Em caso de exceção, o documento anterior é reposto automaticamente.

### 2. Cache LRU de Renderização
`PDFViewer._render_cache` (`OrderedDict`, máximo de 16 entradas) armazena `(QPixmap, QSize)` indexados por:
`(page_idx, round(zoom, 4), rotation, page_filter, round(dpr, 2))`

Qualquer alteração ao documento ou troca via Undo/Redo invalida o cache imediatamente. Navegar entre páginas já visitadas no mesmo zoom é praticamente instantâneo.

### 3. Salvamento Atómico no Windows
Como o Windows bloqueia a substituição de um ficheiro aberto, `save_tab_document()`:
1. Compacta o PDF numa cópia (`garbage=3, deflate=True`) e escreve em `<dest>.tmp`;
2. Guarda cópia de segurança em memória (`working_copy`);
3. Pausa miniaturas, fecha o handle e executa `os.replace(tmp_path, dest_path)`;
4. Reabre o ficheiro no disco e restaura a página atual; em caso de falha, recupera `working_copy` sem perda de trabalho.

### 4. Concorrência Segura
- **Miniaturas (`ThumbnailWorker`):** pausadas antes de mutações via sinal `aboutToModify`, com `.copy()` no `QImage` para evitar partilha de buffers com o PyMuPDF.
- **OCR (`OcrWorker`):** executado sobre bytes de imagem independentes (`PNG`/`JPEG`), nunca partilhando o objeto `pymupdf.Document` entre threads.

## Documentos Relacionados
- [Sistema Visual (`DESIGN_SYSTEM.md`)](DESIGN_SYSTEM.md)
- [Guia do Utilizador (`USER_GUIDE.md`)](USER_GUIDE.md)
- [Especificação da Aplicação (`../specs/APP_SPEC.md`)](../specs/APP_SPEC.md)
- [Especificação de OCR e Imagens (`../specs/OCR_AND_IMAGES_SPEC.md`)](../specs/OCR_AND_IMAGES_SPEC.md)
- [Especificação de Instância Única (`../specs/SINGLE_INSTANCE_SPEC.md`)](../specs/SINGLE_INSTANCE_SPEC.md)
