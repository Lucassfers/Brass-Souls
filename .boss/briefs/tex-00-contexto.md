# Contexto comum — texturas do vilarejo (25/11/2026)

Projeto Unity `D:\Programacao\BrassSouls`, branch `feat/otimizacao-de-desempenho` (NÃO troque de branch). A árvore de trabalho tem
~200 alterações locais de outras tarefas: CONHECIDAS e AUTORIZADAS. Preserve, não mexa, não pare por causa delas. Nada de
commit/push/add/reset/checkout/stash/restore. Nunca altere Library/, Temp/, Logs/, obj/. Não use o Unity Editor nas tarefas 01 e 02.

## Pedido do usuário
"Faça textura para toda a vila, os objetos estão muito 'retos', precisamos de textura." Hoje quase todo material do vilarejo é cor
chapada (gerador Blender). Capturas atuais (noite): `UIReview/Visual/tex-antes-01.png` .. `tex-antes-04.png`.
Histórico: o usuário já rejeitou com raiva peças "retas, planas, sem vida, cor reta"; aprovou a floreira com textura pintada
(`Assets/Art/Models/Vilarejo/Materiais/Vaso_Madeira.png`, gerada por `Fonte~/gerar_texturas_vaso.py`).

## Direção de arte (design.md, seção do mundo; referência `Docs/vila_hub.png`)
Mundo colorido, low poly, linguagem anime (Genshin/BotW), acabamento levemente pixelado. Texturas: 128-512 px, filtro Point,
PINTADAS À MÃO (formas grandes legíveis + detalhe pintado), pouco ruído fotográfico, sombras coloridas (frias), nunca pretas.
Proibido dominante laranja/sépia. Detalhe pintado (musgo, desgaste, rebites, lascas) em vez de modelado.

## Pipeline
- Blender `D:\Steam\steamapps\common\Blender\blender.exe` (5.3), sempre `-b --factory-startup`.
- Gerador `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`: `blender -b --factory-startup --python gerar_vilarejo.py -- <OUT>`
  (OUT absoluto DENTRO de `.../Assets/...`; o .blend vai para `<OUT>/Fonte~`). `gerar_caminho.py` executa o prefixo do gerador
  (materiais + helpers) e gera `Estrada/SM_Caminho_Pedras*.fbx`.
- Texturas novas: PNG em `Assets/Art/Models/Vilarejo/Materiais/` com prefixo `Vil_`.
- Na Unity (tarefa 03) cada material `M_Vil_<Nome>` embutido nos FBX vira um .mat externo (URP Lit) com a textura, remapeado nos .meta.
  A escala da textura fica no material (tiling = 1 / tamanho do tile em metros), por isso a UV do FBX é em METROS (1 UV = 1 m).

## Tabela de materiais texturizados (a mesma nas 3 tarefas)
| Material (MATS) | PNG | px | tile (m) | cor média alvo (sRGB, cor atual na Unity) | veio |
|---|---|---|---|---|---|
| Reboco | Vil_Reboco.png | 512 | 3.0 | #EFE5CB | — |
| RebocoSujo | Vil_RebocoSujo.png | 512 | 3.0 | #CBC4B3 | — |
| Madeira | Vil_Madeira.png | 256 | 1.0 | #957655 | V |
| MadeiraClara | Vil_MadeiraClara.png | 256 | 1.0 | #C4A073 | V |
| MadeiraQueimada | Vil_MadeiraQueimada.png | 256 | 1.0 | #655950 | V |
| Porta | Vil_Porta.png | 256 | 1.0 | #61B8B8 | V |
| PortaEscura | Vil_PortaEscura.png | 256 | 1.0 | #55A6A8 | V |
| Tronco | Vil_Tronco.png | 256 | 1.0 | #9B8165 | V |
| Pedra | Vil_Pedra.png | 256 | 1.0 | #CEC5B5 | — |
| PedraEscura | Vil_PedraEscura.png | 256 | 1.0 | #ADAAA4 | — |
| Telhado | Vil_Telhado.png | 256 | especial (UV própria, tiling 1) | #7C95B5 | fileiras |
| Rejunte | Vil_Rejunte.png | 256 | 1.0 | #9C9487 | — |
| Terra | Vil_Terra.png | 256 | 1.5 | #B3A289 | — |
| Musgo | Vil_Musgo.png | 256 | 1.0 | #9BBF73 | — |
| Lona | Vil_Lona.png | 256 | 1.0 | #F6F0DF | — |
| Folha | Vil_Folha.png | 256 | 1.0 | #90C476 | — |
| Folha2 | Vil_Folha2.png | 256 | 1.0 | #B8DA81 | — |
| Latao | Vil_Latao.png | 128 | 0.5 | #EDCB89 | — |
| Cobre | Vil_Cobre.png | 128 | 0.5 | #E5AD81 | — |
| Ferro | Vil_Ferro.png | 128 | 0.5 | #76767C | — |

Veio "V": a fibra corre ao longo do eixo V da textura (vertical na imagem) e a UV põe V ao longo do comprimento da peça.
Telhado: 1 tile da textura = 4 fileiras de telhas na vertical (64 px cada) x 1.8 m na horizontal; V cresce em direção à cumeeira
(topo do PNG = lado da cumeeira); a borda exposta de cada telha fica na base da sua fileira no PNG.
Fora do escopo (continuam como estão): Janela, JanelaApagada, Vidro, Cristal*, Escuro, Agua*, Domo, Corda, Flor*, materiais que já
têm textura (MadeiraVaso, TerraVaso, PedraTanque, Cortina*, HeraFolhas, Flores, FolhasVaso) e tudo de `Marcos/`.
