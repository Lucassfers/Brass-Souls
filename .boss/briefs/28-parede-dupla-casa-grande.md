Contexto: branch feat/renascimento-na-caldeira. Há alterações não commitadas de outras tarefas e do usuário: NÃO toque nelas. NÃO use unityMCP (o Claude verifica na Unity). Não commitar.

Problema (medido na malha exportada): em build_casa_grande() (Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py, ~linha 1382) a casa principal `house(6.5, 7, ...)` ocupa x de -3.25 a 3.25 e a "ala lateral baixa" `house(4.0, 5.0, 1.2, 3.2, 2.2, cx=-5.0, cy=0.6, ...)` ocupa x de -7 a -3. A parede direita ("R") da ala é construída exatamente sobre a parede esquerda ("L") da casa principal (-3.25..-3.0): ~140 m² de reboco e ~50 m² de base de pedra coplanares e sobrepostos → z-fighting (no jogo os remendos de tijolo de cada parede "brigam" e piscam).

Goal: divisa com UMA parede só e, na versão destruída, uma passagem em arco entre os dois cômodos com a pedra exposta ao redor (reboco caído).

Files:
- Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py
- Reexportar SOMENTE: SM_Casa_Grande e SM_Casa_Grande_Destruida (use o modo existente `--so SM_Casa_Grande,SM_Casa_Grande_Destruida`; descubra como o script é rodado — Blender em modo background com -P; procure o executável do Blender na máquina). Os .fbx em Assets/Art/Models/Vilarejo/ e prévias que o próprio export gera. O export regrava Vilarejo_Steampunk.blend e cria um .blend1: APAGUE o .blend1.
- NÃO altere outros FBX. Antes de exportar, confirme (git status) que só esses dois FBX (e o .blend) mudaram depois do export; se outro FBX mudar, reverta-o com git checkout -- <arquivo> (só ele) e relate.

Mudanças:
1. house(...): novo parâmetro `skip_walls=()` (faces "F","B","L","R", mesmo vocabulário de window/face_pt). As faces listadas não constroem a parede (laje de reboco, base de pedra, enxaimel/timber, frisos e qualquer peça presa só àquela face). Telhado, piso e as outras paredes inalterados. Para todas as chamadas existentes o padrão () mantém o resultado idêntico (build determinístico) — confira que as outras casas não mudam: não reexporte outras casas.
2. build_casa_grande: a ala lateral chama house(..., skip_walls=("R",)). Confirme pela geometria que "R" da ala é a face em x=-3 (se a convenção do script for outra, use a face correta e explique).
3. Janelas da casa principal na face "L" que caiam dentro do volume da ala (y de cy-d/2 a cy+d/2 = -1.9..3.1 e z até o topo do telhado da ala ≈ 1.2+3.2+2.2): remova-as de side_windows (só as que ficam escondidas/encostadas na ala; a ("L", -2, 2.2) fica em y=-2, na borda: decida pela geometria — se a abertura invade a ala, remova). Liste quais removeu.
4. Só quando ruin=True: passagem em arco na parede "L" da casa principal, ligando os dois cômodos, centrada em y = 0.6 (centro da ala), chão no nível do assoalho, ~1.3 m de largura × ~2.3 m de altura com topo em arco, usando as funções/cortadores que o script já tem para portas/aberturas (veja _open/door/cutter_box). Em volta da passagem, nos DOIS lados da parede, um painel de pedra exposta (material "Pedra" ou "PedraEscura", irregular, ~0.4 m de margem, levemente saliente 0.01–0.02 m da face do reboco para não brigar com ela — nunca coplanar) simulando o reboco que caiu. Sem batente de madeira (é um rombo, não uma porta). Coerente com o estilo dos danos das ruínas (cutter_sphere/apply_damage).
5. Nenhuma face nova pode ficar coplanar e sobreposta a outra (regra do script: o batente da ruína já teve esse problema e foi resolvido com recuo e=0.035).

Verificação (obrigatória, dentro do Blender após o build e antes de exportar): script bmesh que, para cada um dos dois objetos exportados, procura pares de faces verticais com normais na MESMA direção (dot>0.999), distância de plano < 0.005 m e sobreposição real de área (projeção 2D com SAT, encolhendo 10% para ignorar vizinhas de aresta). Imprima o total de área sobreposta antes (rode também no build sem a mudança, ou estime) e depois; o depois na divisa x≈-3.0/-3.25 tem de ser 0. Gere também a prévia/render que o script já faz para essas casas, se fizer.

Done when: relatório com (a) janelas removidas, (b) área sobreposta antes/depois, (c) git status dos arquivos alterados, (d) caminho das prévias.
