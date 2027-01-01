# Guia do Utilizador

## Abrir vários ficheiros em abas
- Sempre que abrir um novo ficheiro PDF (duplo clique no Explorer, `Ctrl+O` ou arrastar para a janela), ele abre numa **nova aba da mesma janela**.
- Se o mesmo ficheiro já estiver aberto, a aplicação ativa a aba existente em vez de duplicá-la.
- Clique com o **botão do meio** numa aba (ou `Ctrl+W`) para a fechar.
- Clique com o **botão direito** na barra de abas para fechar outras abas, duplicar uma aba ou abrir a pasta do ficheiro no Explorer.

## Editar texto no PDF
- **Edição direta (`Alt+6`):** clique numa linha de texto nativa do PDF e escreva por cima. `Enter` aplica, `Esc` cancela e deixar vazio apaga a linha.
- **Nova caixa de texto (`Alt+2`):** clique na folha para definir texto, tamanho (pt), cor e fundo.
- **Substituir seleção:** selecione texto no modo Seleção (`Alt+1`), clique com o botão direito e escolha **Substituir Texto Selecionado...**.
- **Borracha (`Alt+3`):** arraste sobre qualquer área para remover permanentemente o conteúdo.
- **Desfazer / Refazer:** `Ctrl+Z` e `Ctrl+Y` funcionam para todas as edições (incluindo OCR e substituição de imagens).

## Converter imagens e digitalizações em texto (OCR)
1. Para a **página inteira**: prima `Ctrl+Shift+O` ou clique em **OCR** na barra de edição (ou clique direito numa miniatura).
2. Para uma **imagem específica dentro do PDF**: clique com o botão direito sobre a imagem e escolha **Converter Imagem em Texto (OCR)...**.
3. No diálogo de OCR, pode editar o texto reconhecido e escolher:
   - **Copiar Texto** para a área de transferência;
   - **Tornar Pesquisável (OCR)**: insere uma camada invisível sobre a imagem para permitir `Ctrl+F` e cópia;
   - **Substituir por Texto Editável**: apaga a imagem da área e insere o texto com fonte, cor e fundo escolhidos;
   - **Nova Página de Texto**: adiciona o texto reconhecido numa nova folha a seguir.

> No Windows 10/11 o OCR usa o motor nativo `Windows.Media.Ocr` (sem necessidade de instalar nada). Se o Tesseract estiver instalado no PATH, também funciona como fallback automático.

## Gerir imagens dentro do PDF
- Clique com o **botão direito** diretamente sobre qualquer imagem da página ou abra **Imagens** na barra de edição.
- Ações disponíveis: **Extrair** para disco, **Substituir** por outra imagem no mesmo retângulo, **Remover** da página ou **Converter em Texto (OCR)**.
- Todas as alterações de imagem podem ser desfeitas com `Ctrl+Z`.

## Modos de leitura
Alterne a qualquer momento pela barra superior ou pelos atalhos:
- `Ctrl+Alt+1` — Modo Claro
- `Ctrl+Alt+2` — Modo Escuro
- `Ctrl+Alt+3` — Modo Sépia (interface e papel quentes para leitura prolongada)
