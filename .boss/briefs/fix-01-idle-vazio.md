Goal: Corrigir o player que aparece enterrado ~0,8 m ao ficar parado (inclusive ao nascer): o estado "Idle (1h Weapon)" do Animator não tem nenhum clipe.

Diagnóstico (já confirmado pelo chefe em Play Mode): Assets/Data/Animator Controllers/Humanoid.controller, camada 0 (Base Layer). Transições Locomation (1h Weapon) -> Idle (1h Weapon) quando isMoving == false. O estado "Idle (1h Weapon)" usa um BlendTree Simple1D (parâmetro Horizontal) com ZERO filhos -> nenhum clipe toca -> o Humanoid fica na pose neutra com o quadril na altura do pivô e as pernas atravessando o chão (pés em y=-0,72 com o pivô em 0).

Files: só Assets/Data/Animator Controllers/Humanoid.controller (via API do Editor). Não altere override controllers, cenas, prefabs, scripts. Nenhum comando git que altere estado. Use o unityMCP (execute_code no Editor, fora do Play Mode).

Mudança exata:
- No BlendTree do estado "Idle (1h Weapon)" (camada 0), adicione UM filho: o AnimationClip "core_main_idle_01" de "Assets/Addons/Nephilite Studios/Straight Sword Animation Set/Animations/core/core_main_idle_01.fbx" (é o mesmo clipe que o BlendTree "Locomation (1h Weapon) 0" usa na posição parada), threshold 0, timeScale 1. Use BlendTree.AddChild(clip, 0f).
- Antes de alterar, registre no seu relatório o estado original (tipo do BlendTree, parâmetro, número de filhos = 0).
- Depois: EditorUtility.SetDirty no controller e AssetDatabase.SaveAssets().
- NÃO mexa em "Idle (2h Weapon)" nem em outros estados/transições.

Done when (cole as saídas):
1) Via execute_code: o BlendTree de "Idle (1h Weapon)" tem 1 filho = core_main_idle_01.
2) Teste em Play Mode, SEM criar save: NetworkManager.Singleton.StartHost(); depois WorldSaveGameManager.instance.currentCharacterData = new CharacterSaveData(); WorldSaveGameManager.instance.LoadWorldScene(2); espere a cena Scene_World_02 ficar ativa e ~3 s; meça no PlayerManager: transform.position.y, Animator.GetBoneTransform(HumanBodyBones.LeftFoot).position.y e o clipe atual da camada 0 (GetCurrentAnimatorClipInfo(0)). Esperado: pé esquerdo perto de y=0 (entre -0,1 e +0,2) e clipe core_main_idle_01. NÃO clique em Novo Jogo e NÃO chame SaveGame. Saia do Play Mode no fim.
3) git diff --stat mostra só o Humanoid.controller (além das alterações que já existiam antes: Cinzel HUD SDF.asset, Caldeira da Ordem.prefab, WorldSaveGameManager.cs — não toque nelas).
