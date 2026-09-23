# AI-Memory no Brass Souls

Instalação nativa no Windows do AI-Memory **2.0.0**, validada com Codex CLI
**0.153.4** em 7 de setembro de 2026 (horário de São Paulo).

## Primeiro uso: aprovação dos hooks

Abra um terminal novo na raiz do projeto, execute `codex` e abra `/hooks`.
Revise e confie nos seis hooks do AI-Memory. O Codex exige confiança no hash
da definição; hooks novos ou alterados ficam sem executar até essa aprovação.
Reinicie a sessão depois de aprovar, para executar também SessionStart.
Não é necessário desabilitar sandbox ou verificações de confiança.

## Uso diário

```powershell
cd D:\Programacao\BrassSouls
codex
```

MCP e hooks são configurações do usuário. A captura usa allowlist: somente
repositórios com `.ai-memory.toml` participam. O marcador deste checkout fixa
workspace e projeto em `brass-souls`, incluindo subdiretórios. O briefing de
início está habilitado com limite de 4.000 caracteres.

Peça "consulte a memória sobre multiplayer" ou "onde paramos?". As skills
oficiais ensinam consulta, handoffs e escrita de conhecimento durável.

O instalador da versão 2.0.0 configura SessionStart, UserPromptSubmit,
PreToolUse, PostToolUse, PreCompact e Stop. Ele não instala SessionEnd no
Codex: Stop é fim de turno, não fim de sessão. Ao terminar uma sessão,
execute na raiz do projeto:

```powershell
ai-memory finalize-session
```

Com sessões concorrentes, use `--session-id <uuid>` para finalizar somente a
sessão desejada. Não use `--all` como rotina.

`ai-memory run codex` é opcional: adiciona workstreams gerenciados, importação
do histórico visível e retomada nativa. Não é requisito de MCP/hooks nem foi
validado nesta instalação. Não equivale a abrir sempre uma conversa nova.

## Instalação e dados

| Item | Local |
| --- | --- |
| Executável 2.0.0 | `D:\Tools\ai-memory\v2.0.0\bin\ai-memory.exe` |
| ZIP, SHA256 e documentação consultada | `D:\Tools\ai-memory\v2.0.0` |
| WinSW 2.12.0 e XML do serviço | `D:\Tools\ai-memory\service` |
| Configuração do servidor | `D:\Tools\ai-memory\data\config.toml` |
| Wiki Markdown e seu Git próprio | `D:\Tools\ai-memory\data\wiki` |
| SQLite e índices derivados | `D:\Tools\ai-memory\data\db` |
| Transcrições gerenciadas, quando usadas | `D:\Tools\ai-memory\data\raw` |
| Modelo local de embeddings | `D:\Tools\ai-memory\data\models` |
| Hooks, spool e logs locais | `D:\Tools\ai-memory\data` |
| Configuração MCP | `C:\Users\Rick\.codex\config.toml` |
| Definições dos hooks | `C:\Users\Rick\.codex\hooks.json` |

O PATH do usuário inclui o diretório do executável. A variável de usuário
`AI_MEMORY_DATA_DIR` aponta para `D:\Tools\ai-memory\data`; abra um terminal
novo para receber essas variáveis. Os hooks já contêm caminhos absolutos.

O serviço Windows `ai-memory` usa início Automatic, conta LocalSystem e
reinício em falha após cinco segundos, via WinSW. Escuta somente
`http://127.0.0.1:49374`; o MCP usa `/mcp`. A propriedade da pasta dedicada
`data\wiki` foi ajustada para SYSTEM para permitir checkpoints do serviço,
preservando as permissões de acesso. Não foi alterado o Git do jogo.

Git e .NET Framework já estavam instalados. O servidor baixou seu modelo
local padrão all-MiniLM-L6-v2 (aproximadamente 87 MiB), ativado após reinício.
Busca textual e embeddings locais funcionam sem chaves. Não foi configurado
um provedor LLM: resumos usam heurísticas e podem abreviar prompts. A busca
MCP inclui fallback nas observações originais; `memory_read_session_observations`
recupera seu conteúdo. `bootstrap` depende de LLM e não foi executado.

## Git e organização

Versionar neste projeto: `.ai-memory.toml`, este documento e os cinco arquivos
`.agents/skills/ai-memory-*/SKILL.md`. Nada foi colocado em `Assets/`.

`AGENTS.md` já era ignorado pelo projeto e continua local; recebeu o bloco
oficial com backup. Em outra máquina, execute
`ai-memory install-instructions --target AGENTS.md` depois de instalar a ferramenta.
O único padrão adicionado ao `.gitignore` foi `/AGENTS.md.bak-*`.

A wiki é Markdown versionado pelo próprio AI-Memory, em um repositório Git
separado. Não copiar seu banco/cache para o Git do jogo. Nenhum remoto foi
configurado para a wiki: ela e seu histórico estão locais. Compartilhar entre
máquinas exige backup/restauração ou um servidor compartilhado; clonar somente
o Brass Souls não transfere a memória. O backup oficial inclui wiki e banco:
consulte `ai-memory backup --help` antes de escolher o arquivo de destino.

O índice fixado `notes/memory-topics.md` documenta as tags nativas:
`architecture`, `player`, `combat`, `multiplayer`, `animation`, `camera`,
`ui-hud`, `world`, `enemies`, `items`, `lore`, `bugs`, `technical-decisions`.
São convenções de classificação, sem inventar decisões ou alterar os caminhos
automáticos de sessões. ADRs usam `decisions/<slug>.md`, conforme a skill oficial.

## Validação e estado

- Binário confirmou 2.0.0; ZIP conferido com SHA256 oficial
  `abfccc8cbb53108201614921196e069fc16f0b07bb55aa6c22bcafedb13295b3`.
- Configurações anteriores do Codex foram comparadas com o backup e preservadas.
- Serviço respondeu, foi reiniciado e recuperou o índice de tópicos persistido.
- Nova sessão `codex exec` chamou `memory_status` com sucesso.
- Hooks nativos invocados diretamente registraram quatro observações e uma sessão.
- Outra sessão independente do Codex recuperou **Ether** por `memory_query`,
  confirmando o conteúdo por `memory_read_session_observations`, sem receber
  a resposta no prompt.
- Página temporária removida por `delete-page`; sessão temporária removida por
  `purge-session`. Foi necessário também `delete-page` no Markdown residual da
  sessão após reiniciar o servidor. Busca ativa deixou de retornar o teste.
- Exclusão lógica não apaga histórico Git, logs de auditoria ou bytes livres do
  SQLite. Não foi reescrito histórico nem feita limpeza destrutiva.
- **Pendente:** aprovação inicial em `/hooks` e teste da captura automática
  disparada pelo próprio Codex. As sessões automatizadas anteriores executaram
  MCP, mas não capturaram eventos enquanto os hooks não estavam confiados.
- Início automático está configurado; não foi reiniciado o Windows para testá-lo.

Para conferir a instalação:

```powershell
ai-memory --version
Get-Service ai-memory
ai-memory status
codex mcp get ai-memory
```

Depois da aprovação dos hooks, compare sessões/observações em `ai-memory status`
antes e depois de uma conversa e sua finalização. Busca CLI pesquisa páginas;
para informações presentes só nas observações, use as ferramentas MCP.

## Desativação e remoção

Desative hooks individualmente em `/hooks`. Para retirar a integração oficial,
rode primeiro `ai-memory uninstall` para revisar o plano; depois
`ai-memory uninstall --apply`. O comando preserva configurações de terceiros;
não passe `--purge-data` se quiser conservar a memória. O uninstall pode localizar
integrações em outros clientes, portanto revise o plano antes de aplicar.

Em PowerShell como administrador, pare e remova o serviço:

```powershell
& D:\Tools\ai-memory\service\ai-memory-service.exe stop
& D:\Tools\ai-memory\service\ai-memory-service.exe uninstall
```

Remova somente a entrada do AI-Memory do PATH e a variável `AI_MEMORY_DATA_DIR`
nas variáveis de ambiente do usuário. O marcador, este guia e as skills podem
ser removidos numa alteração específica do projeto. Guarde a pasta de dados
se quiser reinstalar depois; não é necessário apagar a memória para desativar.

## Fontes

- [AI-Memory v2.0.0](https://github.com/akitaonrails/ai-memory/tree/v2.0.0)
- [Windows: binário nativo e serviço](https://github.com/akitaonrails/ai-memory/blob/v2.0.0/docs/windows.md)
- [Instalação e finalização no Codex](https://github.com/akitaonrails/ai-memory/blob/v2.0.0/docs/install.md)
- [Workstreams opcionais](https://github.com/akitaonrails/ai-memory/blob/v2.0.0/docs/managed-workstreams.md)
- [Marcador do projeto](https://github.com/akitaonrails/ai-memory/blob/v2.0.0/docs/marker-file.md)
- [Uso e skills](https://github.com/akitaonrails/ai-memory/blob/v2.0.0/docs/usage.md)
- [Exclusão lógica e checkpoints](https://github.com/akitaonrails/ai-memory/blob/v2.0.0/docs/lifecycle-ops.md)
- [Hooks e confiança no Codex](https://learn.chatgpt.com/docs/hooks)
