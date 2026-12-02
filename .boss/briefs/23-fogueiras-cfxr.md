Contexto: branch feat/renascimento-na-caldeira. Há alterações não commitadas de outras tarefas e do usuário: NÃO toque nelas. NÃO use o unityMCP (está bloqueado para você); só escreva o script. O Claude vai rodar o menu.

Goal: script de Editor que troca as chamas laranja da Scene_World_02 pelo "CFXR Fire" (Cartoon FX Remaster) e acende os dois braseiros apagados do portão da arena.

Files (só este):
- NOVO: Assets/Scripts/Editor/TrocarFogoPorCFXR.cs

Interface:
- `[MenuItem("Tools/Brass Souls/VFX/Trocar fogos da Scene_World_02 por CFXR")] static void Trocar()`
- Público e estático também: `public static void Aplicar(float escalaBraseiro, float escalaFogueira, float escalaResidual)` (o menu chama com 0.35f, 0.6f, 0.3f). Escalas ficam em constantes no topo para ajuste.
- Pré-condição: a cena ativa tem de ser Assets/Scenes/Scene_World_02.unity; senão LogError e sai. Não abre cena.
- Prefab: `Assets/Addons/JMO Assets/Cartoon FX Remaster/CFXR Prefabs/Fire/CFXR Fire.prefab` (PrefabUtility.InstantiatePrefab; nunca editar o prefab do addon).
- Idempotente: se o alvo já tiver um filho/irmão "Fogo CFXR", apenas reaplica escala/posição, não duplica.
- Undo: registre tudo com Undo (Undo.RegisterCreatedObjectUndo, Undo.RecordObject, Undo.SetTransformParent) sob o nome "Trocar fogos por CFXR"; no fim, EditorSceneManager.MarkSceneDirty (NÃO salvar; o Claude revisa e salva).

Alvos (achar por caminho com GameObject.Find nos roots / Transform.Find; se não achar, LogWarning e segue):
1. Braseiros: todo Transform cujo nome começa com "Socket_Fogo" e que esteja sob "Mapa Novo/Vila Steampunk/Arena" (inclui SM_Arena_Guardiao/Socket_Fogo_01.001, _02.001, _03, _04, _05, _06 e SM_Arena_Portao_Grande/Socket_Fogo_01, _02).
   - Se tiver filho "FX_Fire_01": SetActive(false) e renomear "FX_Fire_01 (antigo)".
   - Criar filho "Fogo CFXR" em localPosition (0,0,0), rotação identidade, localScale = escalaBraseiro.
   - Manter o filho "Luz do braseiro" como está.
2. Fogueira do acampamento: "Mapa Novo/Estruturas/Acampamento Orc/Fogueira".
   - Filho "Fogo" (FX_Fire_01 da Synty): SetActive(false), renomear "Fogo (antigo)".
   - Criar filho "Fogo CFXR" em localPosition (0,0,0), escala escalaFogueira. Manter "Brasas", "Fumaca", "Point Light". Não tocar no "Fire_Yellow" já inativo.
3. Vila Queimada: "História da Demo/Vila Queimada/Fogo residual 1", "2", "3" (são o próprio ParticleSystem raiz).
   - Criar IRMÃO "Fogo CFXR" com mesmo parent, mesma posição/rotação mundo do Fogo residual, escala escalaResidual (mundo).
   - SetActive(false) o "Fogo residual N" e renomear "Fogo residual N (antigo)" — o filho "Luz do fogo N" é irmão, não filho; confirme por código: só desative o objeto do fogo; se alguma Light estiver como filha dele, re-parent a luz para o parent antes de desativar.
4. Em cada instância nova: em todos os ParticleSystem filhos, main.loop = true e playOnAwake = true (é instância; ok usar override). Em componentes do tipo CFXR_Effect (achar pelo nome do tipo, por reflexão, sem referenciar o assembly diretamente se não precisar), garantir clearBehavior que não destrua/desative: se o enum tiver "None", usar None.
5. Log final em português com a lista de alvos alterados e os pulados.

Rules: comentários em português; nada além do arquivo listado; não commitar.

Done when: o arquivo compila (verifique sintaxe com cuidado: Unity 6, C# 9; using UnityEditor, UnityEditor.SceneManagement, UnityEngine). Não precisa rodar.
