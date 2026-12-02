Contexto: branch feat/renascimento-na-caldeira. Há alterações não commitadas de outras tarefas e do usuário: NÃO toque nelas. NÃO use unityMCP (o Claude roda o menu). Não commitar.

Problema: na Scene_World_02, "História da Demo/Vila Queimada/SM_Gen_Prop_Table_01" (pos (5.40,0.52,99.40), rot (0,25,92), 0,56 m enterrada) e "História da Demo/Vila Queimada/SM_Gen_Prop_Chair_01" (pos (7.50,0.35,100.70), rot (85,38,0), equilibrada num ponto) estão em poses absurdas e sem collider.

Goal: script de Editor que assenta as duas com simulação de física, para pousarem de forma natural: mesa EM PÉ (levemente girada) e cadeira TOMBADA ao lado, caída naturalmente.

Files (só este):
- NOVO: Assets/Scripts/Editor/AssentarMoveisVilaQueimada.cs

Interface:
- `[MenuItem("Tools/Brass Souls/Cena/Assentar mesa e cadeira da Vila Queimada")] static void Menu()` → `Assentar(seed: 7)`.
- `public static void Assentar(int seed)`: pré-condição cena ativa Scene_World_02 e fora de Play (senão LogError). Undo (grupo "Assentar mesa e cadeira"); MarkSceneDirty; NÃO salvar.
  1. Poses iniciais (antes da queda), mantendo X/Z próximos dos atuais:
     - Mesa: rotação (0, 25, 0); posição X/Z atuais (5.40, 99.40); Y = altura do chão nesse ponto (raycast para baixo ignorando a própria mesa/cadeira) + 0.05.
     - Cadeira: posicionada a ~0.9 m do centro da mesa, do lado de (7.5,100.7) (direção atual), Y = chão + 0.6, rotação inicial (55, 38+random(-15,15) com a seed, 10) — inclinada para cair de costas/de lado.
  2. Simulação: guarde Physics.simulationMode e mude para SimulationMode.Script. Em cada móvel adicione TEMPORARIAMENTE Rigidbody (massa mesa 15, cadeira 4, interpolation none) e MeshCollider convex com a malha do próprio MeshFilter (o convex hull é só para simular). Os demais colliders da cena ficam como estão (estáticos). Rode Physics.Simulate(0.01f) até 600 passos ou até os dois Rigidbody ficarem com velocity e angularVelocity < 0.02 por 30 passos seguidos. Se algum cair abaixo do chão > 0.3 m ou sair > 3 m da posição inicial, restaure as poses originais e LogError.
  3. Depois: remova os Rigidbody e os MeshCollider temporários (DestroyImmediate). Restaure Physics.simulationMode. Physics.SyncTransforms.
  4. Collider permanente: BoxCollider em cada um (tamanho automático), via Undo.AddComponent, se ainda não houver collider.
  5. Log: poses finais (pos/rot) e o vão/penetração mínima medida com raycasts sob 5 pontos de cada móvel.
- Registre as mudanças de Transform com Undo.RecordObject ANTES de mexer e PrefabUtility.RecordPrefabInstancePropertyModifications depois (são instâncias de prefab Synty).

Rules: C# 9 Unity 6; comentários em português; nada além do arquivo listado. Garanta no finally que simulationMode é restaurado e os componentes temporários removidos mesmo com exceção.

Done when: arquivo escrito e revisado com cuidado.
