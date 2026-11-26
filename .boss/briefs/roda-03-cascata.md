# roda-03 — a cascata tem de LER como água caindo (correção do roda-02)

Mesmas regras do `.boss/briefs/roda-02-unity.md` (leia: branch, alterações locais autorizadas, só `execute_code`, sair do Play,
C# 6). Seu relatório anterior está no fim de `.boss/logs/roda-02.log`.

## Problema (revisão do Claude nas capturas `UIReview/Visual/roda/depois_0..2.png`)
- A `Cascata da calha` some na frente da roda e, onde aparece, parece uma "rede" escura e parada. Causas: o shader usa a
  profundidade do que está atrás para a transparência (a roda a centímetros atrás = "água rasa" = invisível); o padrão do prefab
  de 5x20 m encolhido 10x vira ruído com a resolução reduzida do jogo; `_Speed` 2 numa malha com escala 0.217 = ~0.4 m/s (parada).
- A água da calha corre ao contrário (você mediu).
- Respingos/névoa não aparecem nas capturas.

## Fazer
1. `Assets/Art/Models/Vilarejo/Materiais/Cascata_Roda.mat` = cópia de `Addons/Stylized Water 3/Materials/StylizedWater3_Waterfall.mat`
   (não altere o original). Nele: `_DisableDepthTexture`=1 (keyword `_DISABLE_DEPTH_TEX`), `_FogSource`=1 (vertex color),
   `_RefractionOn`=0 (keyword `_REFRACTION` off), `_Speed` ≈ 9, `_FoamTiling` 0.08, `_NormalTiling` 0.2, `_FoamBaseAmount` ≈ 0.25,
   `_BaseColor` ≈ (0.20, 0.50, 0.75, 0.90), `_ShallowColor` ≈ (0.55, 0.85, 0.95, 0.6), `_FoamColor` branco. Use o `Shader`/
   `MaterialEditor` certo para os keywords (ex.: `material.EnableKeyword`/`DisableKeyword` + `SetFloat`). Aplique nas duas
   instâncias (`Cascata da calha`, `Bica da caixa`).
2. `Materiais/Agua_Calha_Casa_Roda.mat` = cópia de `Agua_Calha_Roda.mat` com `_Direction` invertido (0, +1) e `_Speed` para a espuma
   andar ~1 m/s rumo à boca. Troque o override de material do filho `SM_Casa_Roda_Dagua_Agua` para ele. NÃO altere
   `Agua_Calha_Roda.mat` (a cidadela usa).
3. `Espuma da queda`: instância SEPARADA (sem escala, filha da raiz) de `Prefabs/Particles/Waterfall Edge.prefab` na boca
   (`Socket_Cascata_01`): caixa de 0.45 de largura na direção da largura da calha, `startSize` 0.25-0.45, gravidade ~1, vida ~0.9 s,
   velocidade inicial ~0.6 m/s para a FRENTE (direção da queda), ~40/s, espaço Mundo. A nuvem tem de descer em parábola junto da
   lâmina e acabar na água do tanque, nunca fora dele.
4. Respingos/névoa/ondas existentes: se não aparecem numa captura a 6 m, aumente tamanho/taxa até aparecerem discretos.
5. Salve a cena; console sem erros novos.

## Files
`Materiais/Cascata_Roda.mat`(+.meta), `Materiais/Agua_Calha_Casa_Roda.mat`(+.meta), `Assets/Scenes/Scene_World_02.unity`. Mais nada.

## Done when
Capturas (mesmo método do roda-02, partículas simuladas 2 s) em `UIReview/Visual/roda/depois3_0..2.png` das 3 posições de antes +
`depois3_perto.png` de `(9.0, 2.8, 21.5)` olhando `(11.6, 2.6, 16.56)`. Faça também `depois3_perto_b.png` com `Simulate(2.5f)` para
comparar o movimento. Relatório curto: valores finais de cada material/sistema e o console.
