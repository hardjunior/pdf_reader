# 📄 Leitor e Editor de PDF em Python (Estilo Adobe Acrobat Pro)

Um visualizador e editor de documentos PDF desktop moderno, fluido e de alto desempenho construído com **Python**, **PyQt6** e o motor **PyMuPDF (fitz)**.

---

## 🚀 Como Iniciar

### 1. Início Rápido (Executável Direto no Windows)
Basta dar um duplo clique no arquivo:
```
LeitorPDF.exe
```
*(Ele é 100% autônomo, não precisa de terminal e abre qualquer PDF com duplo clique).*

### 2. Pelo Terminal (PowerShell / CMD)
```powershell
D:\Projetos\python\pdf_reader\LeitorPDF.exe "caminho\para\seu_arquivo.pdf"
```

### 3. A Partir do Código-Fonte
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\iniciar_leitor.bat
```

### 4. Gerar um Novo Executável
```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean LeitorPDF.spec
```
O resultado fica em `dist\LeitorPDF.exe`.

---

## 🛠️ Recursos de Edição e CRUD de Texto

### 1. ✍️ Adicionar Texto (Create)
* Ative o botão **✍️ Texto** na barra superior e clique em qualquer lugar da folha.
* Um diálogo intuitivo permite definir o texto, tamanho da fonte (pt), cor do texto e cor de fundo.
* O texto inserido torna-se uma caixa interativa padrão PDF.

### 2. ✏️ Editar Texto Existente (Update)
* **Texto Adicionado:** Clique com o botão direito sobre qualquer texto adicionado anteriormente e escolha **"✏️ Editar este Texto..."** para alterar seu conteúdo, fonte ou cor.
* **Texto Original do Documento (edição direta):** Ative **✏️ Editar** (`Alt + 6`), clique na linha e escreva por cima. `Enter` aplica, `Esc` cancela e deixar vazio apaga a linha. Mantém tamanho e cor; quando a fonte original não tem as letras novas, usa uma parecida. A edição é linha a linha: o texto não passa sozinho para a linha seguinte.
* **Substituir com outro tamanho/cor:** Selecione qualquer trecho de texto com o mouse, clique com o botão direito e escolha **"✏️ Substituir Texto Selecionado..."**. O sistema remove o texto antigo de forma limpa e insere o novo texto no mesmo local!

### ↩ Desfazer e Refazer
* **`Ctrl + Z`** ou **↩ Desfazer** volta atrás em qualquer alteração (texto, borracha, imagens, páginas excluídas, giradas ou importadas). **`Ctrl + Y`** ou **↪ Refazer** volta a aplicá-la.
* Cada aba tem o seu histórico (até 50 passos), que continua disponível depois de salvar e termina ao fechar a aba.

### 3. 🧹 Apagar / Deletar Texto (Delete)
* **Apagar Caixa de Texto:** Clique com o botão direito sobre o texto adicionado e selecione **"🗑️ Apagar este Texto"**.
* **Borracha de Conteúdo Original:** Ative a ferramenta **🧹 Borracha / Apagar** na barra e arraste um retângulo sobre qualquer texto, imagem ou elemento original do PDF. O conteúdo é removido permanentemente!
* **Apagar Seleção:** Selecione texto com o mouse, clique com botão direito e escolha **"🧹 Apagar Texto Selecionado (Borracha)"**.

### 4. 🖍️ Marca-Texto (Highlighter)
* Selecione a ferramenta **🖍️ Marca-Texto** e arraste sobre o trecho que deseja realçar em amarelo, ou selecione o texto com o mouse e clique com o botão direito > **"Destacar com Marca-Texto"**.

### 5. ✒️ Inserir Assinatura ou Carimbo
* Ative a ferramenta **✒️ Inserir Assinatura/Imagem** e clique no local da folha onde deseja aplicá-la.
* Selecione uma imagem (PNG, JPG, BMP) com fundo transparente ou carimbo digitalizado. Ela será ajustada e gravada no PDF.

### 6. 📄 Criação e Composição de Novos Documentos PDF

* **✨ Criador Completo de Arquivos PDF (`Ctrl + N`):**
  * Acesse via **Menu Arquivo > Criar Novo Arquivo PDF...**, botão **📄 Novo** na barra de ferramentas ou na tela inicial.
  * Permite combinar múltiplos elementos em um novo arquivo PDF consolidado:
    * **Páginas de outros PDFs:** selecione todas as páginas ou intervalos personalizados (`1-3, 5`).
    * **Coleções de imagens:** formatos PNG, JPG, JPEG, BMP e WebP com opção de ajuste inteligente à folha A4 ou proporção original 1:1.
    * **Novas páginas com texto personalizado:** insira páginas completas com títulos diagramados, formatação de fonte (pt), alinhamento (esquerda, centralizado, direita, justificado), cores do texto e fundo da folha.
  * Reordene os elementos da fila livremente com botões **⬆️ Subir** e **⬇️ Descer**, remova itens ou limpe a fila.
  * Escolha entre **Salvar em Disco Como...** ou **Criar e Abrir no Editor** imediatamente em uma nova aba.

* **✍️ Inserir Nova Página de Texto no Documento Atual (`Ctrl + Shift + N`):**
  * Acesse via **Menu Páginas > Inserir Nova Página de Texto...** ou pelo menu suspenso de importação.
  * Cria e insere uma página formatada com texto, título e diagramação A4 diretamente na posição desejada (após a página atual, antes, no início ou no final do documento).

### 7. 📑 Gerenciamento, Importação e Exportação de Páginas

* **🔗 Juntar Arquivos num Só PDF (`Ctrl + J`):** adicione vários PDFs e imagens de uma vez, arraste para ordenar e salve num único arquivo.

* **📂 Separar Todas as Folhas para uma Pasta (`Ctrl + Shift + E`):** guarda cada folha do PDF num arquivo próprio, dentro de uma pasta nova `<nome>_folhas`.

* **✂️ Separar / Dividir Páginas (Split PDF - `Ctrl + E`):**
  * Acesse via **Menu Páginas > Separar / Dividir Páginas**, ou pelo botão **✂️ Separar** na barra de ferramentas, ou clicando com botão direito na miniatura.
  * Permite:
    * **Separar cada página em um arquivo individual** (1 PDF por página) salvando todos em uma pasta escolhida.
    * **Extrair intervalo específico de páginas** (ex: `1-3, 5, 8-10`) em um novo arquivo PDF consolidado.
    * **Exportar páginas como imagens** (PNG ou JPEG) em alta resolução (150 DPI ou 300 DPI).

* **📤 Exportar Página Atual:**
  * **Como PDF:** Salva a página exibida no momento como um arquivo PDF independente em apenas um clique.
  * **Como Imagem:** Salva a página atual em alta definição como arquivo `.png` ou `.jpg`.

* **➕ Importar Páginas de Arquivo PDF (Ficheiro):**
  * Acesse via **Menu Páginas > Importar Páginas de Arquivo PDF...** ou pelo botão **➕ Importar**.
  * Permite importar todas as páginas ou um intervalo específico (`1-5`, `2, 4`) de outro PDF.
  * Escolha a posição de inserção: antes da página atual, depois da página atual, no início ou no fim do documento.

* **🖼️ Importar Imagem como Nova Página:**
  * Acesse via **Menu Páginas > Importar Imagem como Nova Página...** ou pelo botão **➕ Importar**.
  * Suporta formatos PNG, JPG, JPEG, BMP e WebP, inclusive com **seleção múltipla** de fotos/documentos escaneados simultaneamente.
  * Escolha entre ajustar automaticamente para **folha A4** (com detecção inteligente de orientação retrato/paisagem) ou manter as **dimensões originais 1:1**.

* **📑 Menu de Contexto nas Miniaturas:**
  * Clique com o **botão direito do mouse em qualquer miniatura** no painel lateral esquerdo para acessar rapidamente ações como: exportar aquela página em PDF/imagem, inserir outro PDF ou imagem naquele ponto, girar ou excluir.

* **🗑️ Excluir e Girar Páginas:**
  * **Excluir Página:** Clique em **🗑️ Excluir Página** para remover permanentemente a folha selecionada.
  * **Girar Permanente:** Clique em **↻ Girar** para salvar a nova orientação (90°, 180°, 270°).

### 8. 📑 Múltiplas Abas de Documentos (Interface Multi-Tab)

O leitor conta com suporte nativo a **múltiplas abas**, permitindo abrir, visualizar e editar vários documentos simultaneamente na mesma janela:

* **➕ Abrir em Nova Aba (`Ctrl + T`):** Selecione um ou vários arquivos PDF simultaneamente para abri-los em abas separadas, ou clique no botão `＋` no canto direito da barra de abas.
* **✖ Fechar Aba Atual (`Ctrl + W`):** Fecha a aba ativa com proteção contra perda de dados (aviso para salvar se houver alterações não salvas).
* **✖✖ Fechar Todas as Abas (`Ctrl + Shift + W`):** Fecha todas as abas abertas de forma segura.
* **⇆ Alternância Rápida:** Navegue entre abas com `Ctrl + Tab` e `Ctrl + Shift + Tab`, ou reordene as abas livremente arrastando com o mouse.
* **🖱️ Menu de Contexto na Barra de Abas (Botão Direito):**
  * *Fechar Aba*
  * *Fechar Outras Abas*
  * *Duplicar em Nova Aba* (ótimo para comparar partes diferentes do mesmo documento)
  * *Abrir Pasta do Arquivo* (destaca o arquivo diretamente no Explorador do Windows)
* **Independência Total de Estado:** Cada aba gerencia seu próprio arquivo, miniaturas, sumário, nível de zoom, rotação e controle de modificação (`•`).
* **Tela de Boas-Vindas Dinâmica:** Ao fechar todas as abas, uma tela moderna com atalhos rápidos ("Criar Novo Arquivo PDF", "Abrir Arquivo PDF", "Criar a partir de Imagens", "Juntar Vários Arquivos" e "Separar Todas as Folhas") é exibida automaticamente.

### 9. 💾 Salvar Alterações
* Pressione **`Ctrl + S`** para salvar diretamente no arquivo aberto (salvamento atômico e seguro).
* Pressione **`Ctrl + Shift + S`** para salvar uma nova cópia do PDF modificado.
* O aplicativo detecta alterações pendentes e exibe um ponto (`•`) no título, além de avisar caso tente fechar sem salvar.

---

## ⌨️ Tabela Completa de Atalhos de Teclado

| Categoria | Atalho | Ação |
| :--- | :--- | :--- |
| **Arquivo** | `Ctrl + N` | Criar Novo Arquivo PDF (Construtor completo) |
| **Arquivo** | `Ctrl + T` | Abrir nova aba de documento |
| **Arquivo** | `Ctrl + O` | Abrir arquivo(s) PDF existente(s) |
| **Arquivo** | `Ctrl + S` | Salvar alterações no documento |
| **Arquivo** | `Ctrl + Shift + S` | Salvar cópia do arquivo como... |
| **Arquivo** | `Ctrl + P` | Imprimir documento |
| **Arquivo** | `Ctrl + D` | Exibir propriedades e metadados |
| **Arquivo** | `Ctrl + W` | Fechar aba atual |
| **Arquivo** | `Ctrl + Shift + W` | Fechar todas as abas |
| **Arquivo** | `Ctrl + Q` | Sair do aplicativo |
| **Páginas** | `Ctrl + Shift + N` | Inserir nova página de texto no documento |
| **Páginas** | `Ctrl + Shift + P` | Importar páginas de outro arquivo PDF |
| **Páginas** | `Ctrl + Shift + I` | Importar imagens como novas páginas |
| **Páginas** | `Ctrl + J` | Juntar vários arquivos num só PDF |
| **Páginas** | `Ctrl + Shift + E` | Separar todas as folhas para uma pasta |
| **Páginas** | `Ctrl + E` | Separar / dividir páginas ou exportar como imagem |
| **Páginas** | `Delete` | Excluir permanentemente a página atual |
| **Páginas** | `Ctrl + R` | Girar visualização 90° (Horário) |
| **Páginas** | `Ctrl + Shift + R` | Girar visualização 90° (Anti-Horário) |
| **Navegação** | `Page Down` / `Seta ↓` | Avançar para a próxima página |
| **Navegação** | `Page Up` / `Seta ↑` | Retornar para a página anterior |
| **Navegação** | `Home` | Ir para a primeira página |
| **Navegação** | `End` | Ir para a última página |
| **Navegação** | `Ctrl + G` | Ir diretamente para página específica |
| **Navegação** | `Ctrl + Tab` | Próxima aba de documento |
| **Navegação** | `Ctrl + Shift + Tab` | Aba de documento anterior |
| **Visualização** | `Ctrl + +` / `Ctrl + -` | Aumentar / Reduzir zoom |
| **Visualização** | `Ctrl + 0` | Zoom em 100% (tamanho real) |
| **Visualização** | `Ctrl + 1` | Ajustar à largura da janela |
| **Visualização** | `Ctrl + 2` | Ajustar à página inteira |
| **Visualização** | `F4` | Alternar painel lateral (miniaturas) |
| **Visualização** | `F11` | Alternar tela cheia (Fullscreen) |
| **Ferramentas** | `Ctrl + F` | Abrir barra de pesquisa de texto |
| **Ferramentas** | `F3` / `Shift + F3` | Próxima / anterior ocorrência na busca |
| **Ferramentas** | `Ctrl + C` | Copiar texto selecionado |
| **Ferramentas** | `Alt + 1` | Ferramenta Selecionar / Visualizar |
| **Ferramentas** | `Alt + 2` | Ferramenta Adicionar Caixa de Texto |
| **Ferramentas** | `Alt + 3` | Ferramenta Borracha (Apagar) |
| **Ferramentas** | `Alt + 4` | Ferramenta Marca-Texto |
| **Ferramentas** | `Alt + 5` | Ferramenta Assinatura / Imagem |
| **Ferramentas** | `Alt + 6` | Ferramenta Editar Texto existente |
| **Ferramentas** | `Ctrl + Z` / `Ctrl + Y` | Desfazer / Refazer |
| **Ferramentas** | `Esc` | Cancelar ferramenta / Fechar busca |
| **Temas** | `Ctrl + Alt + 1` | Ativar Modo Claro |
| **Temas** | `Ctrl + Alt + 2` | Ativar Modo Escuro (Noturno de Alto Contraste) |
| **Temas** | `Ctrl + Alt + 3` | Ativar Modo Sépia (Conforto de Leitura) |
| **Ajuda** | `F1` | Janela Sobre por Abas e Atalhos |

---

## ℹ️ Sobre o Aplicativo
Acesse a janela completa de informações através do menu **Ajuda > Sobre o Leitor e Editor de PDF...** (`F1`) ou pela aba de atalhos rápidos. A janela conta com navegação por abas com visão geral de recursos, guia completo de atalhos e especificações técnicas.

> ❤️ **feito pelo hardjunior com carinho**
