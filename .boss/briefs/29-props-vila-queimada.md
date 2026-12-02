Contexto: branch feat/renascimento-na-caldeira. Há alterações não commitadas de outras tarefas e do usuário: NÃO toque nelas. Outro agente está editando Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py e FBX do vilarejo: não mexa neles. NÃO use unityMCP (o Claude roda o menu). Não commitar. A Unity está em Play agora: não peça refresh.

Goal: script de Editor com duas correções na Scene_World_02.

Files (só este):
- NOVO: Assets/Scripts/Editor/CorrigirVilaQueimada.cs

Interface:
- `[MenuItem("Tools/Brass Souls/Cena/Corrigir props da Vila Queimada")] static void Menu()` → `CorrigirQuebraveis(); AssentarPedra(...)` com os padrões abaixo; log final em português.
- Pré-condição: cena ativa = Assets/Scenes/Scene_World_02.unity e fora de Play (EditorApplication.isPlaying → LogError e sai). Tudo com Undo (grupo "Corrigir props da Vila Queimada"); MarkSceneDirty no fim; NÃO salvar.

1. `public static int CorrigirQuebraveis()`:
   - Alvos: filhos DIRETOS de "História da Demo/Vila Queimada" cujo nome começa com "SM_Gen_Prop_Crate" ou "SM_Gen_Prop_Barrel" e que não tenham BreakableObject. (Hoje: 5 SM_Gen_Prop_Crate_01 e 5 SM_Gen_Prop_Barrel_Wood_01, todos sem collider.)
   - Collider: caixa → Undo.AddComponent<BoxCollider>() (o tamanho automático do mesh serve); barril → Undo.AddComponent<MeshCollider>() com convex = true (igual ao barril de referência). Se já houver collider, mantém.
   - BreakableObject: Undo.AddComponent<BreakableObject>() e copie os valores serializados do quebrável de referência "Mapa Novo/Estruturas/Acampamento Orc/SM_Gen_Prop_Crate_01" (EditorUtility.CopySerialized do componente de referência para o novo — são campos privados [SerializeField]; CopySerialized resolve). Referência ausente → LogError e não adiciona BreakableObject.
   - Layer: igual à referência (Default). Não marcar static (o BreakableObject desliga collider/renderer em runtime; se o objeto for Batching Static, remova a flag BatchingStatic com GameObjectUtility.SetStaticEditorFlags preservando as demais, e logue).
   - Aviso de ID: BreakableObject calcula o ID pela posição (cm). Se dois alvos ficarem a <1 cm um do outro, LogWarning.
2. `public static void AssentarPedra(string caminho, float raioAmostra, float folga)` com padrão caminho = "Mapa Novo/Vila Steampunk/Distrito Queimado/SM_Pedras", raioAmostra = 0.9f, folga = 0.03f:
   - Problema medido: o terreno ("Terreno") desce para o rio no lado -Z; a base da pedra fica até 0,66 m acima do chão nesse lado, enquanto no lado +Z ela já está enterrada ~0,1–0,2 m.
   - Amostre a altura do chão (Physics.Raycast para baixo, ignorando o collider da própria pedra e triggers) numa grade de ~25 pontos dentro do contorno XZ dos bounds da pedra. Ajuste um plano por mínimos quadrados. Gire a pedra (em torno do centro dos bounds, Undo.RecordObject no Transform) para que o "para cima" dela fique alinhado com a normal do plano, preservando o yaw atual (10°); limite a inclinação a 25°.
   - Depois, para assentar: para cada ponto da grade, ache a base da pedra (raio de baixo para cima contra o MeshCollider dela — atenção: Physics só enxerga o collider depois de Physics.SyncTransforms() após mexer no Transform) e o chão; desça a pedra pelo MAIOR vão (base - chão) + folga, para que nenhum ponto fique no ar. Logue vão máximo antes/depois e a inclinação aplicada.
   - Se a pedra não tiver MeshCollider, LogError.

Rules: C# 9 Unity 6; comentários em português; nada além do arquivo listado.

Done when: arquivo escrito e revisado com cuidado (sem compilador disponível).
