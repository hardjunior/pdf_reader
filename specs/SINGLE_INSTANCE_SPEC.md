# Especificação de Instância Única (`SINGLE_INSTANCE_SPEC`)

## Objetivo
Garantir que abrir ficheiros `.pdf` adicionais no Windows (duplo clique, menu "Abrir com" ou linha de comandos) reutilize a janela já aberta, adicionando cada ficheiro numa aba (ou focando a aba existente).

## Transporte
- **Mecanismo:** `PyQt6.QtNetwork.QLocalServer` / `QLocalSocket` (Named Pipe no Windows).
- **Nome do servidor:** `LeitorPDF_SingleInstance_v1_<usuario>` — isolado por utilizador para evitar colisões em sessões distintas.

## Protocolo (JSON delimitado por `\n`, UTF-8)

```json
{"v": 1, "action": "open", "files": ["C:\\Docs\\a.pdf", "C:\\Docs\\b.pdf"]}
```

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `v` | `int` | Versão do protocolo (`1`). Mensagens com outra versão são ignoradas. |
| `action` | `"open" \| "activate"` | `"open"` quando há ficheiros; `"activate"` quando só se quer trazer a janela para a frente. |
| `files` | `string[]` | Caminhos absolutos, deduplicados com `os.path.normcase`. |

## Fluxo de Arranque
1. O novo processo normaliza os argumentos `.pdf`.
2. Tenta ligar ao servidor existente com timeout de `800 ms`.
3. Se ligar com sucesso, escreve a mensagem JSON, faz `flush()`, fecha a ligação e termina com código `0`.
4. Se não existir servidor ativo, inicia `SingleInstanceServer.start()`. Se o pipe ficou órfão de uma falha anterior, chama `QLocalServer.removeServer(name)` e volta a escutar.
5. Ao receber uma mensagem válida, a janela principal:
   - abre cada ficheiro existente com `open_pdf_file(path, switch_to=True)` (que já evita duplicados);
   - restaura a janela se estiver minimizada (`showNormal()`), chama `raise_()` e `activateWindow()`.

## Casos de Borda
- **Múltiplas linhas ou leitura parcial:** `SingleInstanceServer` acumula bytes por socket até encontrar `\n` e também processa sobras no `disconnected`.
- **Dados inválidos / versão desconhecida:** `decode_ipc_message()` devolve `("", [])` sem lançar exceções.
- **Encerramento limpo:** `closeEvent` invoca `instance_server.close()` para libertar o pipe imediatamente.
