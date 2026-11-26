# hera-01-gerador — hera de verdade nas paredes das casas do vilarejo

## Contexto e autorização
Projeto Unity em `D:\Programacao\BrassSouls`, branch `feat/otimizacao-de-desempenho` (NÃO troque de branch).
A árvore de trabalho tem muitas alterações locais de outra tarefa (otimização): são CONHECIDAS e AUTORIZADAS pelo usuário.
Preserve-as, não mexa nelas e não pare por causa delas. Nada de commit, push, `git add`, reset, checkout, stash.
Não abra nem use o Unity Editor (o usuário está em Play Mode). Só Blender headless.

Blender: `D:\Steam\steamapps\common\Blender\blender.exe` (5.3), sempre `-b --factory-startup`.
Gerador: `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`, uso `blender -b --factory-startup --python gerar_vilarejo.py -- <OUT>`
(OUT absoluto e DENTRO de `.../Assets/...`, porque o caminho da Synty é derivado dele; o .blend vai para `<OUT>/Fonte~`).

## Goal
O usuário acha a hera das casas um "musgo feio": hoje `ivy()` (linha ~273) empilha arbustos da Synty achatados contra a parede
a cada 0,3 m, virando uma coluna de bolotas facetadas. Trocar por uma hera de verdade: ramos finos subindo pela parede e folhas
em forma de coração/ponta, em camadas, com 3 tons de verde. Direção de arte: mundo colorido, low poly, linguagem anime; sombra fria,
nada de laranja/sépia.

## Files (só estes)
- `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py` — reescrever SÓ a função `ivy()` e acrescentar UMA linha de material (abaixo).
- Sobrescrever SÓ estes 6 FBX (os `.meta` NÃO mudam): `Assets/Art/Models/Vilarejo/SM_Casa_Pequena.fbx`, `SM_Casa_Grande.fbx`,
  `SM_Casa_Roda_Dagua.fbx`, `SM_Casa_Pequena_Destruida.fbx`, `SM_Casa_Grande_Destruida.fbx`, `SM_Casa_Roda_Dagua_Destruida.fbx`.
- Temporários: `Assets/Art/Models/Vilarejo/Fonte~/_hera_antes/` e `.../Fonte~/_hera_depois/` (apagar no fim) e scripts auxiliares
  em `.boss/hera/` (pode ficar).
- Renders: `.boss/renders/hera-*.png`.
NÃO substitua `Fonte~/Vilarejo_Steampunk.blend` nem nenhum outro FBX (estradas, poço, ponte etc.).

## Material novo
Logo após `mat("Folha2", ...)`: `mat("Hera", (0.13, 0.36, 0.20))` (verde escuro frio para as folhas de dentro/de baixo).

## Nova ivy(face, hw, hd, u, z0, z1, cx=0, cy=0) — mesma assinatura, mesmas chamadas
1. **Preservar o sorteio global** (obrigatório: o resto das casas — entulho, plantas da ala, lucarna — tem de sair idêntico).
   Antes de tudo, consuma `random` exatamente como o laço antigo, sem gerar geometria:
   ```
   z = z0
   while z < z1:
       random.random(); random.random(); random.random(); random.random()
       random.choice("abcd"); random.choice("abc")
       z += 0.3
   ```
   (o antigo fazia por passo: random() + uniform(sc) + uniform(u) + uniform(rot) + choice entre 4 folhas + choice entre 3 flores).
   Toda a geometria nova usa um RNG próprio: `rng = random.Random("hera|%s|%.2f|%.2f|%.2f|%.2f|%.2f" % (face, u, z0, z1, cx, cy))`
   (sem RUIN no seed: casa inteira e destruída ficam com a mesma hera quando os argumentos batem).
2. **Referencial da parede**: base = `face_pt(face, hw, hd, 0, 0, 0, cx, cy)`; normal para fora n: F(0,-1,0) B(0,1,0) R(1,0,0) L(-1,0,0);
   tangente t (sentido de +u): F(1,0,0) B(-1,0,0) R(0,1,0) L(0,-1,0). Ponto = base + t*a + Z*z + n*e.
   span = hw se face em "FB" senão hd. Faixa lateral: a ∈ [max(u-0.38, -span+0.15), min(u+0.38, span-0.15)] (mesma largura que
   as bolotas ocupavam; não pode invadir porta/janela). Altura: z0-0.05 até z1+0.1.
   Altura do embasamento de pedra (sai 0,05-0,09 m da parede): `bh` = base_h da entrada de `HOUSE_FP` com mesmos (cx, cy, hw, hd);
   0 se não achar. Abaixo de bh+0.05 tudo fica +0.06 m mais afastado da parede.
3. **Ramos** (material Tronco), fita plana virada para fora (2 tris por segmento), e = 0.06:
   - 2 ramos principais a partir de (u ± rng.uniform(0, 0.08), z0-0.05), passo 0.10 m; ângulo θ a partir da vertical,
     θ += rng.gauss(0, 0.35), |θ| ≤ 0.7, puxado de volta ao centro perto da borda da faixa. O 1º vai até z1, o 2º até z1 - uniform(0.2, 0.6).
   - Galhos laterais: em cada nó, chance 0.12 (mínimo 2 por hera), θ inicial ±uniform(0.6, 1.1), 0.3-0.8 m, passo 0.08,
     curvando para cima (θ *= 0.9 a cada passo); param na borda da faixa.
   - 1-2 gavinhas pendentes saindo do quarto superior dos principais, descendo 0.25-0.6 m com leve ondulação.
   - Largura 0.035 na base afinando até 0.015 na ponta (galhos/gavinhas 0.02 -> 0.01).
4. **Folhas** (6 tris cada, leque em volta do centro m): contorno local (x lateral, y ao longo do eixo, s = tamanho):
   b(0,0), L1(-0.45s,0.30s), L2(-0.22s,0.62s), T(0,s), R2(0.22s,0.62s), R1(0.45s,0.30s); m=(0,0.42s) levantado 0.12s na normal
   da folha (dobra da nervura). Triângulos (b,L1,m)(L1,L2,m)(L2,T,m)(T,R2,m)(R2,R1,m)(R1,b,m).
   - Em cada nó: 1-2 folhas nos principais (2 com chance 0.6) e galhos, 1 nas gavinhas; lados alternados, deslocadas
     uniform(0.03, 0.10) para o lado do ramo; e = uniform(0.07, 0.17). Densidade cai para ~50% no último terço de altura.
   - Tamanho: 0.13-0.20 perto da base, 0.09-0.13 nas pontas/topo (interpolar pelo progresso ao longo do ramo); gavinhas 0.07-0.11.
   - Orientação: eixo da folha no plano da parede, apontando para fora-e-para-cima do ramo: ângulo a partir de +Z =
     lado * uniform(25°, 80°) (gavinhas: lado * uniform(100°, 160°)); depois a ponta se afasta da parede inclinando uniform(15°, 40°).
   - Material por regra (não sorteio puro): progresso > 0.75 ou e > 0.15 -> Folha2 (70%) / Folha; e < 0.10 -> Hera;
     resto -> Folha (75%) / Hera.
   - Âncoras presas à faixa lateral (a folha pode passar dela no máximo pelo próprio tamanho).
5. **Faces**: um único objeto mesh (não use `mesh_obj`/`box`, que vão para CUR e levam boolean de dano), sombreamento flat,
   materiais [Tronco, Hera, Folha, Folha2] com material_index por face. Toda face com normal voltada para fora da parede
   (dot(normal, n) > 0; inverta a ordem dos vértices se não). Dê ao mesh uma camada UV com o MESMO nome da camada UV dos
   meshes da Synty (`veg_src`) para o join não perder UVs. `VEG.append(obj)` — ele entra no `SM_<Casa>_Vegetacao` como hoje.

## Passos
1. ANTES de editar: rodar o gerador original com OUT = `.../Fonte~/_hera_antes`.
2. Editar, rodar com OUT = `.../Fonte~/_hera_depois`.
3. Script de comparação em `.boss/hera/` (Blender headless, importa FBX e imprime por objeto: vértices, tris, bbox, materiais):
   a) para os 6 FBX das casas, `_hera_antes` == FBX versionados (prova que o gerador reproduz o que está no projeto);
   b) `_hera_antes` == `_hera_depois` em TODOS os objetos exceto `*_Vegetacao` (prova que só a hera mudou);
   c) tris de `*_Vegetacao` antes -> depois (relatório).
   Se (a) ou (b) falhar, NÃO copie nada para o projeto: pare e relate a diferença.
4. Renders (EEVEE, Standard, sol como o do gerador, fundo do céu do gerador): para cada uma das 6 casas, um close 3/4 de
   cada parede com hera, ANTES e DEPOIS lado a lado (mesma câmera), em `.boss/renders/hera-<casa>.png`, + um geral
   `.boss/renders/hera-geral.png`. As imagens têm de mostrar a hera de perto (ocupando boa parte do quadro).
5. Copiar os 6 FBX de `_hera_depois` sobre os do projeto; apagar `_hera_antes` e `_hera_depois`.

## Done when
- `git status --short -- Assets/Art/Models/Vilarejo` mostra só `gerar_vilarejo.py` e os 6 FBX modificados (nada novo, nenhum .meta).
- Checagens (a) e (b) passam; números de (c) no relatório; renders gerados.

## Relatório final (curto)
Arquivos alterados; resultado de (a), (b), (c); caminhos dos renders; o que não conseguiu fazer.
