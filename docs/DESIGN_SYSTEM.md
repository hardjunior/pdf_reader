# Sistema Visual — Diretrizes Impeccable

A interface segue os princípios do guia [`pbakaus/impeccable`](https://github.com/pbakaus/impeccable) adaptados para aplicações desktop em modo **Operate / Read**.

## Princípios Aplicados

1. **Superfície de trabalho calma (Operate / Read):** ferramentas estáveis, hierarquia tipográfica clara e contraste elevado para longas sessões de leitura e edição.
2. **Sem preto puro (`#000000`) nem branco puro (`#FFFFFF`):** todos os neutros são subtilmente matizados em direção ao tom base de cada tema.
3. **Estratégia de cor contida (Restrained):** um único acento funcional por tema (~5–10% da área visual), reservado para a aba ativa, foco, ferramenta selecionada e ação primária.
4. **Agrupamento por proximidade:** controlos relacionados ficam compactos; secções distintas recebem espaçamento respirável.
5. **Zero decoração gratuita:** botões de barra de ferramentas limpos em repouso (sem caixas aninhadas ruidosas), ganhando superfície apenas no `hover`, foco ou estado `checked`.

## Paletas e Tokens (`styles.py`)

### Claro (`light`)
| Token | Valor | Uso |
| --- | --- | --- |
| `bg_window` | `#eef1f6` | Fundo da janela e barra de abas inativa |
| `bg_surface` | `#f8f9fc` | Menus, barras, painéis e aba selecionada |
| `bg_elevated` | `#f2f4f8` | Botões secundários e cards discretos |
| `border_subtle` | `#d7deea` | Linhas divisórias |
| `text_primary` | `#161d2b` | Texto principal |
| `text_secondary` | `#3e4a5e` | Subtítulos e barra de estado |
| `accent` | `#2457d6` | Ação primária, foco, aba ativa |
| `danger` | `#c83232` | Ações destrutivas e fecho de aba em hover |

### Escuro (`dark`)
| Token | Valor | Uso |
| --- | --- | --- |
| `bg_window` | `#0f141f` | Fundo da janela e canvas |
| `bg_surface` | `#161d2c` | Barras, menus e painéis |
| `bg_elevated` | `#1d2638` | Controlos e agrupamentos |
| `border_subtle` | `#2a354b` | Linhas divisórias |
| `text_primary` | `#e7ecf5` | Texto principal |
| `text_secondary` | `#b7c2d6` | Texto de apoio |
| `accent` | `#5aa2ff` | Acento principal de alto contraste |
| `danger` | `#e05252` | Ações destrutivas |

### Sépia (`sepia`)
| Token | Valor | Uso |
| --- | --- | --- |
| `bg_window` | `#e8dfcd` | Fundo quente de leitura |
| `bg_surface` | `#f4ede0` | Barras, painéis e papel |
| `bg_elevated` | `#ece3d2` | Controlos e agrupamentos |
| `border_subtle` | `#cfc1a8` | Divisórias suaves |
| `text_primary` | `#2b2116` | Tinta sépia profunda |
| `text_secondary` | `#544331` | Texto de apoio |
| `accent` | `#8f4f1d` | Acento terracota |
| `danger` | `#b03227` | Ações destrutivas |

## Tipografia

- **Pilha:** `"Segoe UI Variable Text", "Segoe UI", "Helvetica Neue", Arial, sans-serif`
- **Escala:**
  - Eyebrow / badge: `11px – 11.5px`, `700`
  - Corpo e controlos: `12px – 13px`, `500 / 600`
  - Cabeçalhos de diálogo: `17px`, `700`
  - Título de boas-vindas: `28px`, `700`

## Ícones de Fecho de Aba

Cada tema possui o seu próprio SVG minimalista em `icons/`:
- `close_tab_light.svg`
- `close_tab_dark.svg`
- `close_tab_sepia.svg`
- `close_tab_white.svg` (hover destrutivo)

## Checklist de Revisão Visual
- [ ] Nenhum texto com contraste inferior a 4.5:1 sobre a sua superfície.
- [ ] Nenhuma superfície `#000000` ou `#ffffff` pura no tema.
- [ ] Acento único por tema respeitado em botões primários, foco e aba ativa.
- [ ] Botão de fecho da aba legível nos 3 temas.
- [ ] Tela inicial focada, com uma única ação primária evidente (`Abrir PDF...`).
