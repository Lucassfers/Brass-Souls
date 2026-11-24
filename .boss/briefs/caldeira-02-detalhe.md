Goal: Versão 2 da "Caldeira da Ordem": mais detalhe de modelagem, texturas pintadas (não mais cor chapada), peças móveis separadas para animar na Unity, e prévias dos estados LIGADA e DESLIGADA.

Contexto: v1 já existe e foi aprovada na forma geral — `ArtSource/Caldeira/build_caldeira.py` (leia inteiro). Prévias v1 em `.boss/renders/caldeira_*.png`. Mantenha silhueta, proporções, paleta e linguagem (latão + ferro + pedra + Éter ciano #2EE6F0, sem fogo/laranja; referência `docs/espada_eter.png`). O usuário achou "mais ou menos legal" e pediu: MAIS DETALHES e texturas menos "flat". Estilo do jogo: low poly anime colorido (Genshin) com acabamento pixelado — pintado à mão/estilizado, NÃO realista.

Files (só estes):
- ArtSource/Caldeira/build_caldeira.py (evoluir este script; ele continua gerando tudo)
- ArtSource/Caldeira/Caldeira_Ordem.blend (gerado)
- Assets/Art/Environment/Props/Caldeira/Models/Caldeira_Ordem.fbx (sobrescrever)
- Assets/Art/Environment/Props/Caldeira/Textures/Caldeira_Albedo.png e Caldeira_Emission.png (gerados, novos)
- .boss/renders/caldeira2_*.png (gerados)

1) Detalhes de modelagem (orçamento total <= 12000 triângulos, flat shading continua):
- Corpo: chapas de latão com costuras verticais rebitadas (painéis), além das cintas.
- Placa/emblema da Ordem do Vapor Arcano na frente, acima da escotilha: engrenagem com uma gota de Éter no centro (a gota usa o material Éter).
- Escotilha: dobradiça de um lado e trava/manopla do outro; pontas da moldura AFIADAS (estilo pomo da espada), não blocos.
- Manômetro maior (~0,16 m), com aro grosso, mostrador claro, marcações de escala (ticks) e uma faixa de zona máxima em ciano (não vermelho). Ponteiro é objeto separado (ver 3).
- Chaminé estilo locomotiva: boca alargada + chapéu/tampa cônica suspensa por 3 hastes.
- Válvula de alívio/apito pequena no topo (latão), de onde também sairá vapor.
- Canos: flanges com parafusos nas juntas, uma junta em T com mini válvula; anel de Éter (material Éter) em cada cano.
- Veios de Éter mais visíveis: tiras mais largas no corpo, visíveis de frente, lados e costas.
- 3 ou 4 pés de ferro curtos apoiando o tanque na base.
- Base: em vez de bloco único, blocos de pedra encaixados (alvenaria) com 2-3 pedras soltas no chão e 3-5 pequenos cristais de Éter crescendo nas frestas da base (material Éter).

2) Texturas (tudo assado pelo script, determinístico):
- Um único atlas UV para todo o mesh (unwrap + pack sem sobreposição, margem de 4 px), Caldeira_Albedo.png 1024x1024 e Caldeira_Emission.png 1024x1024.
- Albedo pintado estilizado: latão com gradiente (mais claro em cima, mais escuro embaixo), pátina verde-azulada (verdete) concentrada em frestas, ao redor de rebites e na parte de baixo; bordas gastas mais claras (use pointiness/bevel/AO); ferro escuro com bordas levemente mais claras (sem ferrugem laranja); pedra cinza-fria com variação de tom por bloco, frestas escuras e musgo verde nas faces de cima/frestas; AO assada multiplicada suave. Manchas grandes e suaves (estilo anime), não ruído miúdo.
- Emission.png: máscara branca onde é Éter (vidro, veios, anéis, gota, cristais, faixa do manômetro), preto no resto.
- Continue com 4 slots de material (Caldeira_Latao, Caldeira_Ferro, Caldeira_Pedra, Caldeira_Eter), todos usando o mesmo atlas (Image Texture) — assim a Unity pode trocar só o material do Éter.

3) Hierarquia para animação (exportar MESH + EMPTY no FBX):
- Caldeira_Ordem (raiz, mesh principal estático) com filhos:
  - Caldeira_Ponteiro: só o ponteiro do manômetro, origem no eixo do mostrador. Modelado apontando para o MÍNIMO da escala. Defina a escala do mostrador como arco de 270° (mín a máx).
  - Caldeira_Valvula: só a roda da válvula, origem no cubo, para girar.
  - Empties: Caldeira_Fumaca_Chamine (boca da chaminé, eixo para cima), Caldeira_Fumaca_Apito (saída do apito), Caldeira_Luz (centro do núcleo, ~0,15 m à frente do vidro).
- No fim, imprimir para cada objeto móvel: eixo LOCAL de rotação como ficará na Unity (após a conversão -Z forward / Y up) e o sentido (ângulo positivo vai do mín para o máx?). Valide isso de verdade: rotacione o ponteiro 270° em torno do eixo calculado no Blender e confira que chega ao máx.

4) Renders (1000 px, fundo cinza neutro, com as texturas aplicadas): caldeira2_on_34.png, caldeira2_on_front.png, caldeira2_on_back.png (Éter emitindo forte, ponteiro no máximo, um volume de vapor simples saindo da chaminé é opcional) e caldeira2_off_34.png (emissão desligada, vidro e cristais escuros/opacos ciano-acinzentado, ponteiro no mínimo), mais caldeira2_detail.png (close no manômetro e escotilha).

Rules: determinístico (seed fixa), parâmetros do artista como constantes no topo, só Blender 5.3 (`"D:\Steam\steamapps\common\Blender\blender.exe" -b --factory-startup --python-exit-code 1 --python ArtSource/Caldeira/build_caldeira.py`), opção `-- --no-render` preservada. Árvore git suja com alterações de outras tarefas: NÃO toque nelas, nenhum comando git que altere estado. Crie pastas que faltarem.

Done when: comando termina exit 0; FBX contém Caldeira_Ordem + Caldeira_Ponteiro + Caldeira_Valvula + 3 empties com esses nomes; os 2 PNGs de textura existem em 1024x1024; triângulos <= 12000; bbox ~1,0 x 1,0 x 1,4 m (±0,2); os 5 renders existem; relatório de eixos impresso.
