# det-04c — esteio central da empena atrás da janelinha piscando (z-fighting)

Leia `.boss/briefs/det-00-contexto.md` (regras, RANDSTATE, onde gerar/copiar; Blender via `Start-Process -PassThru`, um por vez;
OUT dentro de `Fonte~/`; HEAD já gravado em `.boss/det/head-randstate.txt` se existir).

## Problema (print do usuário)
A madeira vertical que corta a janelinha da empena "fica flickando loucamente". Em `house()`, bloco "madeiramento da empena", o esteio
central `box(face_size(face, 0.16, 0.12, roof_h * 0.9), face_pt(face, hw, hd, 0, wall_h + roof_h * 0.45, 0.05, cx, cy), "Madeira")`
passa por trás da janela da empena (`window("F", hw, hd, 0, wall_h + roof_h * 0.35, w=0.6, h=0.7, ...)`); com o vidro agora
transparente, a frente dele (e = 0.11) fica no MESMO plano da frente do fundo `Janela` (e = 0.11) -> z-fighting.

## Mudança (só nesse esteio, só na face "F" quando `gable_window`)
Divida o esteio em dois trechos que contornam a janela, como na carpintaria real:
- de baixo: use a MESMA chamada `box(..., "Madeira")` de hoje (ela faz o sorteio global de madeira queimada nas ruínas), mas com altura
  de `wall_h` até a base do peitoril da janela: `zc - h/2 - 0.16`, com `zc = wall_h + roof_h*0.35`, `h = 0.7`;
- de cima: de `zc + h/2 + w/2 + 0.31` (acima das aduelas; `w = 0.6`) até `wall_h + roof_h*0.9`, criado com `box(..., None)` e com o
  material do trecho de baixo anexado (`o.data.materials.append(baixo.data.materials[0])`), SEM novo sorteio global. Se não couber
  (menos de 0.1 m), não crie.
Face "B" e casas sem `gable_window`: igual a hoje.

RANDSTATE igual nos 27 modelos. Copie os 6 FBX das casas, `SM_Floreira.fbx` e `SM_Moinho_Vento.fbx`. Deixe `_det_build` (o Claude
apaga). Relatório curto: RANDSTATE e tris dos 8 FBX.
