Leia antes: `.boss/briefs/otim-00-contexto.md`.

Goal: cada Player e cada Enemy desenha uma única SkinnedMeshRenderer em vez de 15 a 17. As partes modulares ativas da Synty são
mescladas em runtime, com o mesmo esqueleto, o mesmo Animator e o mesmo visual.

Fatos (medidos pelo Claude): `Assets/Prefabs/Characters/Player.prefab` e `Enemy.prefab` têm 719 SMRs cada (Synty modular; só 17 e 15 ativas),
todas com o material `FantasyHero` (Synty/POLYGON_CustomCharacters), até 12 bones por parte e rootBones diferentes por parte.
Nenhum script em `Assets/Scripts` mexe em Renderer ou material de personagem. Na cena há 64 SMRs visíveis.

Files (só estes):
- criar `Assets/Scripts/Character/SkinnedMeshMerger.cs` (+ .meta)
- `Assets/Prefabs/Characters/Player.prefab` e `Assets/Prefabs/Characters/Enemy.prefab` (só para adicionar o componente)

Componente `SkinnedMeshMerger` (MonoBehaviour comum, sem rede; roda igual em host e clientes porque é só visual):
- Vai no GameObject que agrupa as partes do modelo (não na raiz com NetworkObject, se houver um filho de modelo; justifique a escolha).
- Em `Awake`: junta as SMRs filhas ATIVAS e habilitadas que tenham exatamente um material e o mesmo material.
  União de bones por Transform; bindposes de cada bone tirados da malha de origem; remapeia pesos (use `GetBonesPerVertex`/`GetAllBoneWeights`
  e `SetBoneWeights`, não só `boneWeights`); copia posição, normal, tangente, UV0..UV3 e cor quando existirem; `IndexFormat.UInt32` se passar de 65535 vértices.
  Sem blendshapes: se alguma parte tiver blendshape, ela fica fora da mescla.
- Cria uma SMR nova filha (`Merged Body`), com rootBone = Hips (ou o ancestral comum dos bones) e bounds que cobrem as partes,
  copiando shadowCastingMode, receiveShadows, layer, `updateWhenOffscreen` e `skinnedMotionVectors` da primeira parte.
  Desabilita (`enabled = false`) as SMRs de origem; não destrói nada.
- Se sobrar menos de 2 partes elegíveis, não faz nada. Uma linha de comentário avisando que trocar partes depois do Awake exige chamar a mescla de novo.
- Antes de adicionar aos prefabs: procure no YAML dos dois prefabs referências de OUTROS componentes (Feel/MMF, Animator, scripts) aos
  fileIDs das SMRs ativas. Se houver, deixe essas partes fora da mescla e diga quais no relatório.

Done when (`execute_code`, sem Play Mode, sem salvar cena):
- Compila (`EditorUtility.scriptCompilationFailed == false`).
- Teste em cena temporária (`EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive)`): instancie cada prefab, chame o
  método de mesclar diretamente e confira: 1 SMR ativa nova; vértices = soma das partes; bones > 0; nenhuma bindpose degenerada; e a
  posição de skin de 50 vértices amostrados (`BakeMesh` da nova vs. das originais, na pose padrão) com diferença < 1 mm.
  Feche a cena temporária sem salvar.
- `git status --short` mostra só os arquivos de Files.
