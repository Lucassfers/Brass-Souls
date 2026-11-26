# poco-01 — balde de verdade e corda que parece corda (gerador Blender, só o poço)

Leia antes `.boss/briefs/det-00-contexto.md` (regras, Blender, OUT temporário, RANDSTATE, hera intocável). Referência RANDSTATE:
`.boss/det/head-randstate.txt`. NÃO use o Unity Editor (outro agente está nele). Não mexa em cena, `.meta`, `.mat`.
ATENÇÃO: `gerar_vilarejo.py` tem uma mudança em andamento no ramo RUIN de `door_at` (de outra tarefa, interrompida): NÃO mexa nela
e não a reverta.

## Reclamação do usuário (captura do poço no jogo)
"A corda se liga no meio do balde ao invés de estar enrolada no pegador do balde; o balde não tem fundo, é só um bloco; a corda não
parece uma corda, é só um cilindro ligado num cilindro maior."
Código atual (`gerar_vilarejo.py`, seção `# 5) Poço`, ~linhas 1720-1740): sarilho = eixo `Madeira` r=0.08 em X, z=2.3; "corda
enrolada" = `cyl(0.16, 0.6, ..., "Corda")` liso; corda = `cyl(0.02, 0.9, (0,-0.1,1.75), "Corda", verts=6)` terminando no centro do
balde; balde = `cyl(0.22, 0.32, (0,-0.1,1.15), "MadeiraClara", r2=0.26)` MACIÇO; alça = toro inteiro meio enterrado no balde.

## Fazer (só esse trecho do poço; casa centrada na origem, Z para cima)
1. Corda enrolada no sarilho: em vez do cilindro liso, 10-12 voltas de corda (toros `Corda`, raio menor ~0.025, em torno do eixo X,
   encostadas, x de -0.27 a +0.27) com leve irregularidade de raio/posição por volta (RNG LOCAL `random.Random("poco:corda")`).
   O eixo de madeira aparece dos dois lados.
2. Corda pendurada: sai TANGENTE da última volta, do lado da frente (y = -(raio do rolo)), e desce VERTICAL até o topo da alça.
   Visual de corda torcida: 2 ou 3 fios em hélice (cada fio um tubo fino de 5-6 lados; passo ~0.07 m; diâmetro total ~0.045),
   material `Corda`. Na alça: laço/nó (um toro pequeno abraçando a alça + um nó um pouco mais grosso).
3. Balde (centro em planta = ponto onde a corda desce; fundo ~z 1.0, borda ~z 1.32, como hoje): balde de tanoeiro ABERTO —
   12 aduelas (`MadeiraClara`, levemente afuniladas, 0.03 de espessura, fresta mínima), fundo interno de tábua `Madeira` ~4 cm acima
   da base (dá para ver o fundo de cima), 2 aros de `Ferro` (toros) por fora, 2 orelhas de `Ferro` em lados opostos perto da borda,
   alça = MEIO arco de `Ferro` (semicírculo) de orelha a orelha subindo ~0.22 acima da borda. A corda se prende no topo do arco.
   Nada de cilindro fechado.
4. Remova o cilindro liso do sarilho, a corda antiga, o balde antigo e os 2 toros antigos da alça. NÃO mexa nas 25 pedras
   (`random` global), na estrutura do poço, no telhado nem na manivela. Toda aleatoriedade nova só com o RNG local.

## Como gerar (rápido)
O poço é o 5º modelo. Faça uma cópia TEMPORÁRIA do gerador em `.boss/poco/gerar_ate_poco.py` cortada logo após
`finish_model("Poco")` (o que vem depois não influencia o poço) e rode com OUT temporário
`Assets/Art/Models/Vilarejo/Fonte~/_poco_build/`. Copie para `Assets/Art/Models/Vilarejo/` SÓ `SM_Poco.fbx`. Apague o OUT temporário
no fim (se a remoção recursiva for bloqueada, remova arquivo por arquivo).

## Files
`Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py` (só a seção do poço), `Assets/Art/Models/Vilarejo/SM_Poco.fbx`,
`.boss/poco/*`.

## Done when
1. RANDSTATE de todos os modelos gerados até `SM_Poco` (inclusive) = `.boss/det/head-randstate.txt`.
2. Nomes dos objetos/filhos do FBX novo iguais aos do atual (os remaps do `.meta` têm de continuar valendo) e só materiais que já
   existem no FBX atual; imprima a lista antes/depois. Tris antes -> depois.
3. Renders EEVEE ANTES|DEPOIS em `.boss/poco/`: (a) 3/4 do poço inteiro a 4 m, (b) close do balde de cima (dá para ver o fundo e a
   alça), (c) close do sarilho com a corda enrolada e descendo. Olhe com olho de diretor de arte: nada atravessando, corda tocando o
   rolo e a alça, balde pendurado reto.
4. Relatório curto.
