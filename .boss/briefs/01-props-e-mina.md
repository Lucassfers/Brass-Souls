Goal: Na Scene_World_02 (Assets/Scenes/Scene_World_02.unity), desfazer props sobrepostos e dar colisão + "interior" à mina do Acampamento Orc. Trabalhe pelo unityMCP (Editor da Unity já aberto).

Files: somente Assets/Scenes/Scene_World_02.unity (via Editor). NÃO crie scripts .cs, NÃO altere prefabs, materiais existentes, FBX ou ProjectSettings. Pode criar 1 material novo em Assets/Art/Environment/Materials/M_Mina_Escuridao.mat se precisar.

Passo 0: o Editor está em Play Mode. Pare o Play (manage_editor stop) antes de qualquer edição — edição em Play é perdida. Não force refresh/compilação.
Use execute_code (C# em memória) com Undo.RecordObject / Undo.RegisterCreatedObjectUndo. Antes de mover algo, ANOTE no seu relatório final nome/caminho + posição/rotação originais.

Tarefa A — props sobrepostos (caixas/barris/sacos):
- Clusters encontrados (bounds encolhidos 0.1 m ainda se cruzam), todos em "Mapa Novo/Estruturas/Acampamento Orc" salvo indicado:
  1. ~(-36.3, 0, 104.8): SM_Gen_Prop_Barrel_Wood_01, SM_Gen_Prop_Crate_02, Barrel/Barrel, SM_Gen_Prop_Crate_01 (perto do rio — é o que o usuário mostrou: caixa e barril enfiados um no outro)
  2. ~(-4.7, 0, 107): SM_Gen_Prop_Barrel_Wood_02, Barrel_Wood_01, Crate_02, Crate_03, Sack_01
  3. ~(-37.5, 0, 84.5): SM_Gen_Prop_Crate_01 (x2), Barrel, Barrel_Wood_02, Sack_01
  4. ~(-7.5, 0, 87.5): Barrel/Barrel, Crate_01, Crate_03, Barrel
  5. ~(-35.3, 0, 105.4) Crate_02 <> Crate_01 (vizinho do 1)
  6. "Mapa Novo/Vila Steampunk/Vila (spawn)" SM_Barril (17.5,20) e (18.3,20.7); "História da Demo/Vila Queimada" Crate_01 (28,120)<>Barrel_Wood_01 (27.2,120.7) e Crate_01 (5,116)<>Barrel_Wood_01 (4.2,116.7)
- Rearranje cada cluster como arrumação crível: itens lado a lado com 5–15 cm de folga, OU empilhado de verdade (um item apoiado no TOPO do outro, base = bounds.max.y do de baixo). Pode girar no Y para variar. Mantenha o cluster no mesmo lugar geral (desloque no máx ~1.5 m). Tudo apoiado no chão (raycast para baixo no terreno/collider, ignorando o próprio prop). Não pode cair na água nem entrar em parede/tenda.
- Verificação: refaça o teste de interseção (Renderer.bounds de todos os MeshRenderer cujo nome contém crate/barrel/barril/sack/caixa, bounds.Expand(-0.1f)) — deve dar ZERO pares, exceto empilhamento intencional (contato só no eixo Y). Se o prop tiver Collider, Physics.ComputePenetration entre colliders do cluster também deve dar sem penetração.

Tarefa B — mina "Mapa Novo/Estruturas/Acampamento Orc/Gold_Mine" (pos (-45.5,0.19,112), rotY 126.87, mesh Gold_Mine.fbx não-legível, 20k verts; hoje só tem BoxCollider isTrigger=true, nenhum script usa):
1. Colisão: adicione MeshCollider (não-convexo, mesh Gold_Mine) no Gold_Mine e remova o BoxCollider trigger (nada depende dele). Se o MeshCollider falhar por mesh não legível, em vez disso crie filhos "Colisao_*" com BoxColliders cobrindo o monte de pedras (sem cobrir a boca da entrada — ela é tratada no item 3).
2. Localize a ENTRADA: é a boca com moldura de madeira e trilhos entrando, virada para ~(-39.5, 2, 106.5) (lado do aparelho azul). Calcule centro, largura, altura e profundidade da abertura (raycasts/bounds/vértices via mesh.bounds no espaço local). Os trilhos terminam logo após a moldura e atrás há só nada.
3. Faça parecer que a mina continua e está interditada. Crie um filho "Entrada da Mina" no Gold_Mine com:
   a. "Fundo Escuro": Quad (sem collider) uns 1.5–2.5 m para dentro da boca, preenchendo a abertura, com material unlit preto→ fundo quase preto (URP/Unlit cor #050608) — dá a sensação de túnel profundo. Se der para fechar laterais/teto do túnel curto com 2–3 quads escuros, faça.
   b. "Tábuas Pregadas": 3–4 tábuas cruzadas/diagonais tapando a boca, usando meshes de tábua/planks/wood já existentes no projeto (procure SM_Gen_* / PolyNext com "Plank"/"Board"/"Wood"); se não houver, Cube escalonado (~0.15 x 0.25 x largura) com um material de madeira já existente. Tábuas entre a moldura e o fundo escuro, deixando frestas onde se vê o escuro.
   c. "Bloqueio": BoxCollider invisível (sem renderer, não-trigger) fechando a abertura no plano das tábuas — o player não entra.
   d. Opcional bem-vindo: um carrinho de mina/caixa de minério já existente no projeto parado sobre o fim dos trilhos do lado de fora (sem sobrepor nada), e uma luz pontual fraca azul-éter (#6FB8FF, intensidade baixa, range ~4, sem sombra) lá no fundo, para insinuar algo dentro. Nada de laranja dominante.
4. Verificação: Physics.Raycast horizontal de fora (~(-39.5,1,106.5)) mirando o centro da boca deve bater no Bloqueio; raycasts em 4 lados do monte batendo de fora para dentro devem atingir collider não-trigger do Gold_Mine.

Final: salve a cena (manage_scene save). Tire screenshots (manage_camera screenshot, output_folder Temp/Captures, include_image) de: cluster 1 de perto, cluster 2, e a entrada da mina de (-39.5,2.2,106.5) mirando a boca. Não entre em Play.

Done when: relatório com (1) tabela antes/depois das posições de cada prop movido, (2) resultado do teste de interseção = 0 pares, (3) colliders da mina e resultados dos raycasts, (4) caminhos dos screenshots, (5) objetos/material criados.
