Goal: o céu `Clear Day Minions Sky` ficou cinza/lavado; deixá-lo colorido (azul saturado de anime, estilo Genshin), como o céu anterior era (ver `UIReview/Visual/sky_before.png`), mantendo as nuvens recortadas atuais.

Autorização: há alterações locais preexistentes (inclusive as do brief sky-01, ainda sem commit). Trabalhe sobre elas. Sem commit, sem trocar branch.

Files (só este): `Assets/Art/Environment/Atmosphere/Clear Day Minions Sky.mat` (editar pelo unityMCP / Material API).

Causa provável: o gradiente usa `saturate(uv.y)`, então perto do horizonte quase todo o céu visível é `_DayBottomColor` (0.70,0.82,0.94, pálido), e o miolo das nuvens `_CloudColorDayMain` (1.05,1.15,1.3) com ColorStretch/Offset vira cinza-azulado.

Ponto de partida (ajuste olhando a captura):
- `_DayTopColor` (0.08, 0.33, 0.95); `_DayBottomColor` (0.28, 0.58, 1.0);
- `_HorizonColorDay` fica (0.70,0.82,0.94) (= névoa, obrigatório), mas faixa fina: `_HorizonWidth` ~8;
- nuvens: `_CloudColorDayEdge` (1.4,1.4,1.4) branco puro; `_CloudColorDayMain` levemente azul claro, não cinza, ex. (0.80,0.90,1.15); se o miolo ainda escurecer, reduza o peso do miolo via `_ColorStretch`/`_ColorOffset`.
Critério visual: azul do céu claramente saturado (não acinzentado) entre as nuvens; nuvens brancas com sombra azul clara; horizonte ainda casa com a névoa; sem laranja.

Rules: não alterar o shader, o prefab, cenas nem ProjectSettings (se sujar `ProjectSettings/EditorSettings.asset`, restaure). Abrir Scene_World_02 sem salvar.

Done when: capturas `UIReview/Visual/sky_color.png` (mesma câmera de sky_after.png) e `sky_color_up.png` (mesma de sky_after_up.png), câmera temporária com renderPostProcessing removida depois; console sem erros; `git status` sem novos arquivos alterados além do .mat.
