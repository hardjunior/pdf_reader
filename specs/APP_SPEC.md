# Especificação da Aplicação (`APP_SPEC`)

- **Versão:** 2.6
- **Plataforma alvo:** Microsoft Windows 10/11 (64-bit)
- **Stack:** Python 3.11+, PyQt6 >= 6.6, PyMuPDF >= 1.23

## Requisitos Funcionais

| ID | Requisito | Estado |
| --- | --- | --- |
| RF-01 | Abrir um ou múltiplos ficheiros PDF em abas independentes. | Implementado |
| RF-02 | Controlo de instância única: novos PDFs abrem em aba na janela ativa. | Implementado |
| RF-03 | Visualização com zoom (20%–500%), ajuste à largura/página, rotação temporária e permanente. | Implementado |
| RF-04 | Painel lateral com miniaturas em background e árvore de marcadores (TOC). | Implementado |
| RF-05 | Pesquisa textual com contagem, navegação `F3`/`Shift+F3` e diferenciação `Aa`. | Implementado |
| RF-06 | CRUD completo de texto: adicionar caixa, editar em linha, substituir seleção e apagar/redigir. | Implementado |
| RF-07 | Marca-texto e inserção de assinatura/imagem (PNG, JPG, BMP, WEBP). | Implementado |
| RF-08 | Gestão de imagens embutidas: listar, extrair, substituir no local e remover. | Implementado |
| RF-09 | OCR em páginas ou imagens embutidas com saída copiável, camada pesquisável, substituição editável ou nova página. | Implementado |
| RF-10 | Operações de página: criar PDF, juntar ficheiros, separar/exportar, importar PDF/imagem/texto, girar e excluir. | Implementado |
| RF-11 | Histórico Undo/Redo por aba (até 50 passos ou 300 MB). | Implementado |
| RF-12 | Salvamento atómico com proteção contra perda de alterações não salvas (`•`). | Implementado |
| RF-13 | Três temas completos e coerentes: Claro, Escuro e Sépia. | Implementado |
| RF-14 | Impressão com intervalo de páginas. | Implementado |

## Requisitos Não Funcionais

| ID | Requisito | Critério |
| --- | --- | --- |
| RNF-01 | Desempenho de navegação | Cache LRU de até 16 páginas renderizadas por aba; miniaturas em `QThread`. |
| RNF-02 | Responsividade em OCR | Execução assíncrona em `OcrWorker` (`QThread`) com barra de progresso indeterminada. |
| RNF-03 | Segurança de dados | Salvamento via ficheiro temporário `.tmp` + `os.replace()` + cópia de recuperação em memória. |
| RNF-04 | Acessibilidade visual | Contraste AA/AAA, neutros matizados sem `#000`/`#fff` puros, foco visível. |
| RNF-05 | Portabilidade local | Sem dependência de serviços externos ou APIs cloud (OCR 100% local). |

## Critérios de Aceitação Principais
1. Ao abrir `a.pdf` e depois `b.pdf` via CLI ou Explorer, existe **apenas uma janela** com duas abas (`a.pdf`, `b.pdf`).
2. Reabrir `a.pdf` foca a aba já existente sem criar cópia duplicada.
3. Ativar `Aa` na barra de pesquisa diferencia corretamente `PDF` de `pdf`.
4. Executar OCR numa página/imagem digitalizada permite pesquisar o texto com `Ctrl+F` após aplicar a camada pesquisável, e desfazer com `Ctrl+Z`.
5. Substituir ou remover uma imagem embutida preserva a integridade do PDF e pode ser revertido com `Ctrl+Z`.
6. Selecionar o tema Sépia altera menus, barras, abas, diálogos e papel de forma consistente.
