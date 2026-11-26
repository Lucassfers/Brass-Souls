# luz-02 — noite mais escura com as luzes iluminando de verdade (Scene_World_02)

Projeto `D:\Programacao\BrassSouls`, branch `feat/otimizacao-de-desempenho` (NÃO troque). A árvore tem alterações locais de outras
tarefas: CONHECIDAS e AUTORIZADAS; não mexa nelas nem pare por causa delas. Nada de commit/push/add/reset/checkout/stash. Nunca
altere `Library/`, `Temp/`, `Logs/`, `obj/`. Não instale pacotes. Nada de scripts novos no projeto.
Unity: só `execute_code` funciona para você (C# 6: sem funções locais, `UnityEngine.Object`). Se estiver em Play, saia e espere.
A cena `Assets/Scenes/Scene_World_02.unity` já está aberta no Editor (confira; se não, abra).

## Pedido do usuário
"As luzes ou props que deveriam ser brilhantes não iluminam nada; quero testar o jogo um pouco mais escuro e as iluminações de fato
iluminando." Diagnóstico do Claude: a lua (`Atmosphere - Noite/Lua`, int 0.45) clareia tudo; as 47 luzes pontuais são fracas
(int 1.4-3, sem sombra, Forward+); janelas, `SM_Tanque_Cristal` e as runas do portão da arena brilham sem luz. O brief luz-01 já
fez a folhagem receber luzes pontuais e criou `foliageNight` no `WorldAtmosphere` (global `_BrassFoliageNight`).

## Regra: tem de dar para voltar
ANTES de mudar qualquer coisa, grave `.boss/luz/valores-originais.json`: Lua (intensidade, cor), todos os campos do
`WorldAtmosphere` de `Atmosphere - Noite`, o perfil do `Atmosphere - Noite/Global Volume`, e cada Light pontual (caminho completo,
intensidade, range, cor). Toda luz NOVA tem nome começando com `Luz da janela`, `Luz do tanque de cristal` ou `Luz das runas`.

## Fazer
1. Perfil: copie `Assets/Art/Environment/Atmosphere/Clear Day Profile.asset` para `.../Atmosphere/Noite Profile.asset`
   (`AssetDatabase.CopyAsset`; o original é usado de dia, NÃO altere) e ligue no `Atmosphere - Noite/Global Volume` desta cena.
   No novo: Bloom intensidade 0.25 -> ~0.7, threshold 1 -> ~0.85 (os emissivos têm de ganhar halo), demais iguais.
2. Noite mais escura (ponto de partida; ajuste olhando as capturas): Lua 0.45 -> ~0.2; `foliageNight` ~0.75; ambiente do
   `WorldAtmosphere` ×0.8. "Um pouco mais escuro": dá para ler o caminho e as silhuetas sem lanterna; nada de breu.
3. Luzes existentes (ponto de partida; ajuste olhando as capturas):
   `Luz do lampião` (11) 2.4 -> ~7, range 8 -> 10 · `Luz da porta` (6) 2.2 -> ~5 · `Luz da ponte (norte/sul)` 2.0 -> ~6, range 9 ·
   `Luz do braseiro` (8) 2.2 -> ~5, range 10 · `Luz do fogo 1..3` 1.7 -> ~4.5, range 6 · `Luz da lanterna` 1.4 -> ~3.5 ·
   `Éter*`, `Alma presa *`, `Point Light` (Fogo azul) ×2 na intensidade, ×1.3 no range. NÃO mexa em `Luz dos olhos do Guardiao`
   nem em `Luz Éter` (Caldeira_Luz; é animada por script).
   Critério: cada poste deixa uma poça de luz visível no chão de ~3-4 m de raio sem estourar em branco na base; a porta ilumina a
   fachada; a fogueira esquenta ~3 m em volta.
4. Luzes novas (pontuais, Realtime, `shadows = None`, range ≤ 6):
   - Janelas: para cada casa intacta com janelas acesas (`SM_Casa_Pequena`, `SM_Casa_Grande`, `SM_Casa_Roda_Dagua`,
     `SM_Moinho_Vento`), ache as janelas pelos vértices do submesh com `M_Vil_Janela` (mesh do FBX, legível em Edit mode),
     agrupe por fachada (normal para fora) e pegue as do térreo; por fachada com janela, UMA luz quente (1.0, 0.72, 0.40), int ~2.5,
     range ~5, 0.9 m para fora da fachada na altura do centro das janelas. Pule a fachada que já tem `Luz da porta` a < 2 m desse
     ponto. Máximo 14 luzes de janela. Filhas de `Mapa Novo/Vila Steampunk/Luzes da Noite`.
   - `SM_Tanque_Cristal` (2, perto de (-3.8, 1.5, 101.3)): uma luz ciano (0.30, 0.58, 1.0) int ~3, range 5 no centro do cristal.
   - Runas do portão da arena (`SM_Arena_Portao_Grande*`, ~(-26.5, 4, 147.5)): uma luz ciano int ~3, range 8, 1 m À FRENTE do portão
     do lado de quem chega da vila (z menor).
5. `EditorSceneManager.SaveScene`; console sem erros novos.

## Files
`Assets/Scenes/Scene_World_02.unity`, `Assets/Art/Environment/Atmosphere/Noite Profile.asset` (+ .meta), `.boss/luz/*`. Mais nada.

## Done when
1. `.boss/luz/valores-originais.json` existe e foi escrito ANTES das mudanças; tabela final antes -> depois de cada categoria.
2. Contagem de luzes pontuais ativas antes -> depois (todas novas sem sombra).
3. Capturas ANTES (antes de mexer) e DEPOIS em `UIReview/Visual/luz/antes_K.png` / `depois_K.png` (câmera temporária com
   `renderPostProcessing = true`, FOV 60, near 0.1, RenderTexture 1280x720; destrua câmera/RT; `rt.Release()` antes de destruir):
   0 poste perto da caldeira `(7.14,2.2,50.52)` -> `(2.19,0.6,49.81)` · 1 vila aberta `(8.0,4.0,40.0)` -> `(0.0,1.0,60.0)` ·
   2 fogueira `(12.4,2.6,90.8)` -> `(11.6,0.2,83.0)` · 3 frente de uma `SM_Casa_Grande` com porta e janelas a ~8 m (escolha a pose e
   escreva no relatório) · 4 portão da arena `(-26.5,2.5,138.0)` -> `(-26.5,4.0,147.6)` · 5 tanque de cristal a ~5 m (escolha).
   A grama só existe em Play (gerada em runtime): tudo bem ela não aparecer.
4. Relatório curto: valores finais, luzes novas (nome, posição), contagens, console.
