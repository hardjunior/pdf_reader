# Leitor e Editor de PDF

Aplicação desktop para Windows construída em **Python**, **PyQt6** e **PyMuPDF (MuPDF)**, focada em leitura confortável, edição direta de texto e imagens, OCR local e gestão ágil de múltiplos documentos em abas.

> Interface e documentação refinadas seguindo os princípios de [`pbakaus/impeccable`](https://github.com/pbakaus/impeccable) (modo *Operate / Read*: neutros matizados, contraste elevado, hierarquia limpa e acento contido).

---

## Principais Funcionalidades

| Área | O que oferece |
| --- | --- |
| **Instância Única e Abas** | Abrir vários ficheiros `.pdf` abre sempre numa **nova aba da mesma janela** (ou foca a aba existente). Reordenação por arrasto, menu contextual e fecho com botão do meio. |
| **Edição Direta de Texto** | Edite linhas nativas do PDF diretamente por cima (`Alt+6`), adicione caixas de texto (`Alt+2`), substitua seleções ou apague áreas com a borracha (`Alt+3`). |
| **OCR Local (Imagem → Texto)** | Converta páginas digitalizadas ou imagens dentro do PDF em texto usando **Windows OCR nativo** (`Windows.Media.Ocr`, sem instalar nada) ou Tesseract como fallback. Copie o texto, torne o PDF pesquisável (`Ctrl+F`) ou substitua a área por texto editável. |
| **Imagens Embutidas** | Clique direito sobre qualquer imagem da página (ou botão **Imagens**) para **extrair**, **substituir no mesmo local**, **remover** ou **executar OCR**. |
| **Composição e Páginas** | Crie novos PDFs (`Ctrl+N`), junte vários PDFs e imagens (`Ctrl+J`), separe todas as folhas (`Ctrl+Shift+E`), importe/exporte páginas, gire e exclua. |
| **Desfazer / Refazer** | Histórico independente por aba (`Ctrl+Z` / `Ctrl+Y`, até 50 passos ou 300 MB) cobrindo texto, borracha, imagens, OCR e páginas. |
| **Desempenho** | Cache LRU de páginas renderizadas (navegação instantânea), miniaturas geradas em segundo plano e OCR assíncrono em thread. |
| **Temas de Leitura** | Três temas completos e coerentes — **Claro**, **Escuro** e **Sépia** — com neutros matizados (sem `#000`/`#fff` puros) e contraste AA/AAA. |

---

## Como Iniciar

### Executar a partir do código-fonte
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\iniciar_leitor.bat
```

### Gerar executável Windows (`LeitorPDF.exe`)
```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean LeitorPDF.spec
```
O binário final é gerado em `dist\LeitorPDF.exe`.

### Abrir ficheiros pelo terminal
```powershell
.\dist\LeitorPDF.exe "caminho\para\documento.pdf"
```
Se a aplicação já estiver aberta, o ficheiro será encaminhado automaticamente para uma nova aba da janela ativa.

---

## Documentação e Especificações

- **Documentação**
  - [Arquitetura (`docs/ARCHITECTURE.md`)](docs/ARCHITECTURE.md) — mapa de módulos, diagrama, cache LRU, salvamento atómico e concorrência.
  - [Sistema Visual (`docs/DESIGN_SYSTEM.md`)](docs/DESIGN_SYSTEM.md) — tokens de cor Claro/Escuro/Sépia, tipografia e checklist Impeccable.
  - [Guia do Utilizador (`docs/USER_GUIDE.md`)](docs/USER_GUIDE.md) — fluxos práticos para abas, edição, OCR e imagens embutidas.
- **Especificações Técnicas**
  - [Especificação da Aplicação (`specs/APP_SPEC.md`)](specs/APP_SPEC.md) — requisitos funcionais, não funcionais e critérios de aceitação.
  - [OCR e Imagens Embutidas (`specs/OCR_AND_IMAGES_SPEC.md`)](specs/OCR_AND_IMAGES_SPEC.md) — backends, mapeamento geométrico e modos de aplicação.
  - [Instância Única via IPC (`specs/SINGLE_INSTANCE_SPEC.md`)](specs/SINGLE_INSTANCE_SPEC.md) — protocolo `QLocalServer`/`QLocalSocket` e casos de borda.

---

## Atalhos de Teclado

| Categoria | Atalho | Ação |
| --- | --- | --- |
| **Arquivo & Abas** | `Ctrl + N` | Criar novo arquivo PDF |
| | `Ctrl + T` / `Ctrl + O` | Abrir PDF(s) em nova(s) aba(s) |
| | `Ctrl + S` / `Ctrl + Shift + S` | Salvar / Salvar cópia como |
| | `Ctrl + W` / `Ctrl + Shift + W` | Fechar aba atual / todas as abas |
| | `Ctrl + Tab` / `Ctrl + Shift + Tab` | Próxima aba / aba anterior |
| | `Ctrl + P` / `Ctrl + D` / `Ctrl + Q` | Imprimir / Propriedades / Sair |
| **Edição, OCR & Busca** | `Alt + 1` | Ferramenta Selecionar / Visualizar |
| | `Alt + 2` | Adicionar Caixa de Texto |
| | `Alt + 3` | Borracha (Apagar Área) |
| | `Alt + 4` | Marca-Texto |
| | `Alt + 5` | Inserir Assinatura / Imagem |
| | `Alt + 6` | Editar Texto Existente (em linha) |
| | `Ctrl + Shift + O` | Reconhecer texto (OCR) na página atual |
| | `Ctrl + Z` / `Ctrl + Y` | Desfazer / Refazer |
| | `Ctrl + F` / `F3` / `Shift + F3` | Buscar / Próxima / Anterior |
| | `Esc` | Fechar busca ou voltar à seleção |
| **Páginas** | `Ctrl + J` | Juntar vários ficheiros num só PDF |
| | `Ctrl + Shift + E` | Separar todas as folhas para uma pasta |
| | `Ctrl + E` | Separar / dividir páginas ou exportar imagem |
| | `Ctrl + Shift + N` | Inserir nova página de texto |
| | `Ctrl + Shift + P` / `Ctrl + Shift + I` | Importar PDF / Importar imagens |
| | `Ctrl + R` / `Ctrl + Shift + R` | Girar visualização 90° |
| | `Delete` | Excluir página atual |
| **Visualização & Temas** | `Ctrl + +` / `Ctrl + -` / `Ctrl + 0` | Mais zoom / Menos zoom / 100% |
| | `Ctrl + 1` / `Ctrl + 2` | Ajustar à largura / página inteira |
| | `Ctrl + G` | Ir para página específica |
| | `F4` / `F11` / `F1` | Painel lateral / Tela cheia / Sobre e atalhos |
| | `Ctrl + Alt + 1` / `2` / `3` | Tema Claro / Escuro / Sépia |

---

## Verificação e Testes

Os módulos de lógica pura (`single_instance.py`, `ocr_engine.py`, `styles.py`) possuem testes unitários sem dependência de GUI:

```powershell
python -m unittest discover -s tests -v
```

---

Feito por **hardjunior**.
