# roda-01 — roda d'água com ciclo de água que se explica (gerador Blender)

Leia antes `.boss/briefs/det-00-contexto.md` (regras, RANDSTATE, onde gerar/copiar, hera intocável). Referência RANDSTATE:
`.boss/det/head-randstate.txt` (os 27 têm de bater, inclusive `SM_Casa_Roda_Dagua` e `_Destruida`).

## Reclamação do usuário (literal)
"Roda da água: a água cai de cima? Vem de onde? Essa água parece um vidro, é estático, mas se mexe. A roda mexe na água, é uma
pedra com um tapete azul em cima. Melhore, seja criativo."
Captura atual: `UIReview/Visual/roda/antes_0.png`, `antes_1.png`, `antes_2.png` (olhe as três).

## Diagnóstico (código atual em `build_casa_roda`)
- A calha é uma viga maciça escura com uma fita `Agua` por cima; não começa em lugar nenhum.
- A "cascata" é uma caixa `Agua` vertical em y=-1.85, FORA da roda (a roda vai até y=-1.35): cai do lado, sem tocar nas pás.
- O "canal" é um bloco de pedra maciço com uma placa `Agua` rente ao topo (o tapete). A roda atravessa a pedra.
- As "pás" (`box((0.85, 0.08, 0.5))` girado em X) ficam TANGENTES: formam um tambor com frestas, não pás.

## O que construir (coordenadas do Blender, Z para cima, casa centrada na origem, frente F = -Y)
Conceito: ciclo fechado e legível de qualquer ângulo — **bomba de éter** puxa água do tanque de pedra -> sobe por cano de cobre ->
**caixa d'água de madeira** numa torre -> registro -> **calha de tábuas** -> despeja na frente do topo da roda -> a água desce
pelas pás -> cai no **tanque**. Steampunk com função (cintas, rebites, registro, manômetro), madeira pintada, nada de bloco liso.

### Roda (lista `wheel`, mesmo pivô)
- Centro `WX, WY, WZ = -4.8, 0.9, 2.4` (WZ sobe de 2.2 para 2.4), `WR = 2.0`. Eixo de ferro em z=WZ até a parede (x=-3.0).
- Aros: em cada lado (x = WX ± 0.36) um anel de 16 segmentos de tábua retos (cambotas), faixa radial 1.80-2.02, espessura 0.08;
  plaquinha de latão rebitada em juntas alternadas.
- Raios: 8 por lado (como hoje), cubo/flanges de latão como hoje.
- Pás: 16 tábuas RADIAIS (0.80 em X entre os aros, de r=1.70 a r=2.22, espessura 0.06), inclinadas ~12° para formar caçamba com
  a tábua de fundo; + 16 tábuas de fundo tangentes em r=1.70 (tambor interno). Raio máximo 2.22 -> ponto mais baixo z=0.18.
- Madeira da roda: material `MadeiraVaso` (textura pintada) com `uv_box` (veio ao longo do comprimento de cada tábua). Latão igual.
- RUIN: mantenha EXATAMENTE as chamadas `random.random()` de hoje, na mesma ordem (16 dos raios, depois 16 das pás) e use o
  resultado para pular o mesmo item (a pá pulada leva junto a tábua de fundo dela). Inclinação de 9° da ruína como hoje.

### Tanque de pedra (substitui o bloco + placa)
- Contorno externo x∈[-6.2,-3.7], y∈[-1.9,3.7]; paredes 0.30 de espessura, topo da capa em z=0.82; fundo interno em z=0.12.
- Parede = 2 fiadas de blocos (comprimento 0.4-0.7, recuo ±1.5 cm, chanfro), capa de lajes (0.36 de largura, 0.10 de altura,
  saliência de 3 cm para os dois lados, lajes de 0.6-0.9 com fresta de 1 cm). RNG local `random.Random("roda:tanque")`.
- Material novo `PedraTanque` (textura pintada `Pedra_Tanque.png`, ver abaixo) com `uv_box` (tile 1.0 m, deslocamento de UV
  aleatório por bloco). Fundo interno `PedraEscura`.
- O pedestal do tanque de cristal (x∈[-4.25,-2.95], y∈[-2.65,-1.35]) fica no canto frente/casa: não gere blocos dentro dele.
- Água: plano em grade (~0.25 m), UV em metros, cobrindo o interior, z=0.62 (intacta) / 0.40 (ruína), material NOVO `AguaTanque`
  (mesma cor de `Agua`). Nada de caixa.

### Calha (aqueduto de tábuas)
- Ao longo de Y em x=WX, de y=4.45 (dentro da torre, sob a saída da caixa) até a boca em y=0.0 (à frente do topo da roda).
- Seção em U: fundo 0.06 + laterais de 2 tábuas, largura interna 0.50, profundidade interna 0.22; fundo interno z=4.86 no início e
  4.80 na boca (cai para a boca). Tampa traseira. Cintas de latão em U a cada ~1.0 m com rebites. Na boca, chapa de cobre curta
  inclinada 15° para baixo (bica) para a água sair em lâmina. `MadeiraVaso` + `uv_box`.
- Água da calha: faixa plana (NÃO caixa) 0.48 de largura, 0.13 acima do fundo interno, subdividida a cada 0.25 m, de y=4.4 até a
  ponta da bica; UV: u = 0..1 na largura, v = distância em metros desde o início (cresce rumo à boca). Material `Agua`.
- Apoio da boca: pórtico de madeira com 2 esteios sobre as paredes do tanque (lado de fora x≈-6.05 e lado da casa x≈-3.85) em
  y≈0.15, travessa sob a calha e mãos-francesas; a travessa e os esteios NÃO podem entrar no volume da roda (cilindro r=2.25 em
  volta do eixo, x∈[-5.27,-4.33]). Apoio do eixo do lado de fora: mancal de latão sobre um cavalete na parede externa do tanque
  (o eixo passa a ir de x≈-6.05 até a casa).
- Socket `Cascata` no centro da boca, sobre a linha d'água (para a Unity encaixar a queda). Só na intacta.

### Torre da caixa d'água (atrás, +Y)
- Centro (x=-4.8, y=4.95). 4 esteios 0.16 em (±0.7, ±0.7), z 0..4.9, sapatas de pedra; mãos-francesas/X nas faces -X e +Y;
  escada de mão na face -X; estrado de tábuas em z≈4.9-5.0.
- Caixa: r=0.78, z 5.0..6.25, 16 aduelas verticais separadas (fresta ~1 cm, veio vertical), 3 aros de latão, telhado cônico de
  `Telhado` (beiral r≈0.95, até z≈6.95) com ponteira de latão.
- Saída: cano de cobre da face -Y da caixa (z≈5.2) descendo até 0.15 acima da água no início da calha, com registro de latão de
  volante (aro + 4 raios). Socket `Bica` na boca desse cano (só intacta).

### Bomba de éter (chão, entre a torre e o canto de trás da casa)
- Base de pedra ~0.8 x 0.8 x 0.25 em torno de (x=-3.45, y=4.6). Corpo de latão vertical (r≈0.2, h≈0.7, 10 lados) com faixa de
  `Cristal` (o brilho do éter) e cintas de cobre, tampa em domo, manômetro (aro de latão + mostrador `Lona` + ponteiro `Escuro`).
- Volante: r≈0.38, plano vertical, aro + 6 raios de `Ferro`/`Latao`, num eixo saindo da lateral do corpo. É PEÇA MÓVEL: lista
  `bomba` com pivô no centro do volante -> filho `SM_<modelo>_Bomba`.
- Cano de sucção (cobre): do corpo, pelo chão, sobe por cima da capa da parede de trás do tanque e mergulha na água até z≈0.3 com
  ralo de latão na ponta. Cano de recalque (cobre): da tampa sobe pela face +X da torre (abraçadeiras de latão a cada ~1.2 m) e
  entra na caixa por baixo do beiral. Juntas com `pipe()` ou equivalente.

### Remover
Viga da calha antiga, fita `Agua` da calha, caixa `Agua` vertical, socket `Cascata` antigo, bloco do canal e placa `Agua` do canal,
os 2 esteios antigos (`"Madeira"`). ATENÇÃO: em RUIN, `_finish` chama `random.random()` para cada peça `"Madeira"`; os 2 esteios
consumiam 2 chamadas -> faça o "burn" dessas 2 chamadas no mesmo ponto. Peças novas: NUNCA material `"Madeira"` (use `MadeiraVaso`,
`MadeiraClara`, `Ferro`...), toda aleatoriedade nova com RNG local.

### Ruína (`_Destruida`)
Mesma estrutura, sem água na calha, sem sockets `Cascata`/`Bica`, água do tanque em 0.40; `cutter_sphere` quebrando a caixa d'água
de lado e um pedaço da calha; volante da bomba parado (continua filho `_Bomba`). Peças móveis fora do `apply_damage`.

### `finish_model` (genérico, não muda os outros modelos)
- Objetos com material `M_Vil_AguaTanque` -> filho `SM_<modelo>_AguaTanque` (como o `_Agua`).
- Parâmetro novo `extra_moving=[(objs, pivot, sufixo)]` -> cada grupo vira filho `SM_<modelo><sufixo>` com origem no pivô (como
  o `_Giratorio`), fora do mesh estático.

## Textura nova
Em `Fonte~/gerar_texturas_vaso.py`, função nova -> `Materiais/Pedra_Tanque.png` (256, repete nos 2 eixos): pedra cinza-areia
FRIA (nada de laranja), 2-3 manchas grandes e suaves de valor, lascas claras nas bordas, pontinhos escuros esparsos, 1-2 trincas
finas; pintado à mão, pouco ruído (mesmo estilo de `Vaso_Madeira`). No gerador, `PedraTanque` liga a textura como `MadeiraVaso`
(interpolação Closest). Não regere as outras texturas (rode só a função nova ou confira que as PNG antigas ficaram iguais).

## Files
- `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py` (`build_casa_roda`, `finish_model`, linhas `mat(...)`, ligação de textura)
- `Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vaso.py` (só a função nova + chamada) -> `Materiais/Pedra_Tanque.png` (novo)
- Copiar SÓ `SM_Casa_Roda_Dagua.fbx` e `SM_Casa_Roda_Dagua_Destruida.fbx`. Scripts/renders em `.boss/roda/`.
- NÃO mexa em `.meta`, cenas, materiais `.mat` nem no Editor (o próximo brief faz a Unity).

## Done when
1. RANDSTATE dos 27 = `.boss/det/head-randstate.txt`.
2. Script `.boss/roda/checar_folgas.py` (Blender, sobre o .blend/FBX gerado): nenhum vértice do mesh estático com x∈[-5.3,-4.3] a
   distância do eixo da roda entre 0.45 e 2.27 (fora o próprio eixo/mancal); o mesmo para o volante da bomba (raio dele + 2 cm).
   Imprime OK/FALHA com contagem.
3. Renders EEVEE ANTES|DEPOIS em `.boss/renders/roda01-*.png`: (a) de frente para a face da roda a 9 m, (b) 3/4 pela frente-
   esquerda mostrando torre + calha + roda + tanque, (c) de perto da boca da calha, (d) a bomba, (e) a ruína em 3/4. Olhe cada um
   com olho de diretor de arte: se algo parecer bloco liso, flutuar sem apoio ou atravessar outra peça, corrija antes de terminar.
4. Relatório curto: RANDSTATE, saída do `checar_folgas`, tris antes -> depois dos 2 FBX, nomes dos filhos do FBX novo, o que não fez.
