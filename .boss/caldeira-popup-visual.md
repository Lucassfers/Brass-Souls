# Brief: visual do "Caldeira da Ordem Pop Up"

Use o unityMCP. O prefab `Assets/Prefabs/World Managers/Player UI Manager.prefab` está ABERTO no Prefab Stage (Auto Save ligado).
Edite pelo `PrefabStageUtility.GetCurrentPrefabStage().prefabContentsRoot` e salve o stage no fim.
Alvo: `Player UI Manager/Pop Up Manager/Caldeira da Ordem Pop Up`. NÃO toque em nenhum outro objeto (em especial o "Boss Defeated Pop Up").
NÃO crie nem edite scripts (.cs). Sem pacotes. Sem git.

## Estado atual (cópia do Boss Defeated; valores originais)
- Caldeira da Ordem Pop Up [inativo] — stretch, CanvasGroup alpha 0
  - BS Veil (CanvasGroup) / Band: Image sprite "Artwork", cor (0,0,0,0.8), anchors (0,0.5)-(1,0.5), altura 260
  - Background [inativo]: Image cor (0.008,0.009,0.011,0.88)
  - BS Epitaph (CanvasGroup) 1000x260
    - Boss Defeated Background Text: TMP "GRANDE INIMIGO DERROTADO", fs 80, cor (0.886,0.769,0.537,0), 1800x120, sp 7, mat "Cinzel - Regular Material"
    - Boss Defeated Pop Up Text: mesmo texto, alfa 1, 960x120

## Objetivo
Equivalente ao "LOST GRACE DISCOVERED" do Elden Ring, mas com a identidade da caldeira (éter ciano-turquesa, cor de brilho do vapor = (0.108,0.54,0.57)):
faixa escura mais fina e mais suave que a do boss, letreiro claro com halo luminoso de éter, dois filetes finos acima/abaixo.

1. Band: altura 200, cor (0.01,0.02,0.025,0.7). Se `Assets/Art/UI/BrassSouls/Sprites/Death/band.png` for um sprite de faixa com bordas suaves, use-o (sprite) no lugar de "Artwork"; senão mantenha.
2. Renomeie os textos: "Caldeira Background Text" e "Caldeira Pop Up Text". Texto dos dois: "CALDEIRA DA ORDEM ACESA".
   - Pop Up Text: fs 64, sp 10, cor (0.86,0.97,0.95,1), largura 1400.
   - Background Text (eco): fs 64, sp 10, cor (0.45,0.9,0.88,0), largura 1800.
3. Crie o material `Assets/Art/UI/BrassSouls/Fonts/Cinzel HUD Caldeira.mat` duplicando "Cinzel - Regular Material" (mesmo atlas/shader TMP SDF). Ligue Glow (GLOW_ON): _GlowColor (0.25,0.85,0.85,0.55), _GlowOuter 0.35, _GlowPower 0.6; Underlay (UNDERLAY_ON) preto alfa 0.6, softness 0.4. Aplique nos dois textos (fontSharedMaterial). Não altere o material original nem o font asset.
4. Dentro de BS Epitaph, adicione "Rule Top" e "Rule Bottom": Image com sprite `Assets/Art/UI/BrassSouls/Sprites/Death/rule.png` (se não estiver como Sprite, NÃO mude o import; use Image sem sprite), 620x2, cor (0.45,0.9,0.88,0.55), posições y +52 e -52. Coloque-os antes dos textos na hierarquia.
5. Adicione "Ether Mist" como primeiro filho de BS Epitaph: Image com sprite `ash-mist.png` (mesma regra), 1100x220, cor (0.2,0.75,0.75,0.18), raycastTarget false.
6. Todos os Images/TMP novos ou alterados: raycastTarget = false.
7. Mantenha o root inativo e o CanvasGroup do root com alfa 0, como estavam.

## Critérios de aceitação
- Só o subárvore "Caldeira da Ordem Pop Up" mudou no prefab, além do material novo.
- Console sem novos erros (já existe um erro CS1501 em CaldeiraDaOrdemInteractable.cs, que NÃO é seu: ignore e não mexa).
- Responda listando cada valor final aplicado e se os sprites band/rule/ash-mist puderam ser usados.
