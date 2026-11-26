# det-05 — remover calhas e condutor de cobre

Leia `.boss/briefs/det-00-contexto.md` (regras, RANDSTATE, onde gerar/copiar; Blender via `Start-Process -PassThru` acompanhado com
comandos curtos, um por vez, OUT dentro de `Fonte~/`; HEAD já gravado em `.boss/det/head-randstate.txt`).

O usuário: "você adicionou essa barra de cobre sem sentido nenhum, sem propósito, e tá atravessando algumas coisas das casas". É a
calha sob o beiral: como o telhado desce abaixo do topo da parede, ela fica na altura das janelas e atravessa a cobertura da porta.

Em `house()` (`Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`), apague o bloco INTEIRO `if not RUIN:` que começa em
`oh = 0.35` / `gz = wall_h - oh * roof_h / hw - 0.12` e vai até as abraçadeiras do condutor (`half_channel`, `gutter_sides`, tampas,
suportes, condutor e abraçadeiras). Mais nada (cantoneiras de latão ficam). Esse bloco não sorteia nada do `random` global.

RANDSTATE igual nos 27 modelos. Copie os 6 FBX das casas (moinho e floreira não mudam). Deixe `_det_build` (o Claude apaga).
Relatório curto: RANDSTATE e tris antes -> depois dos 6 FBX.
