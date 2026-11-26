# hera-01b — hera mais cheia, verde e voltada para a luz (correção do hera-01)

Mesmo contexto, autorização e regras do `.boss/briefs/hera-01-gerador.md` (leia-o; Files, passos 1-5, checagens (a)/(b)/(c) e
"Done when" continuam valendo, inclusive preservar o sorteio global e só copiar os 6 FBX das casas). O "antes" das checagens
continua sendo o gerador ORIGINAL do git (`git show HEAD:Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py` salvo em `.boss/hera/`),
e (a) compara com os FBX do HEAD (`git show HEAD:<fbx>` para um arquivo temporário), porque os FBX do projeto já foram trocados.

## Problema visto na Unity (cena noturna, câmera a ~6 m)
`UIReview/Visual/hera-unity-perto.png` e `hera-unity-print.png`: folhas quase pretas/marrons, em forma de espeto (pirâmide),
poucas e pequenas (parece planta seca), ramos nus no topo, e a hera à esquerda da porta da Casa Grande cobre a porta.
Causa: folhas apontam para cima com a ponta afastada da parede -> a normal fica virada para o chão e não recebe luz; a dobra
da nervura (0.12s) vira pirâmide.

## Mudanças em `ivy()` (só nela) e na cor do material Hera
1. **Normal da folha para fora e para cima**: N = normalize(n + Z*uniform(0.35, 0.7) + t*uniform(-0.15, 0.15)). Monte a folha no
   plano perpendicular a N; o eixo da folha é a direção no plano da parede (ângulo a partir de +Z como hoje) projetada nesse plano.
   Remova a inclinação "ponta se afasta da parede". Garanta que nenhum vértice fique a menos de 0.03 m da parede (e do embasamento).
2. **Dobra suave**: m levantado 0.04s ao longo de N (não 0.12s).
3. **Folhas maiores**: 0.17-0.26 perto da base, 0.13-0.18 nas pontas/topo; gavinhas 0.10-0.14.
4. **Mais cheia**: cerca do dobro de folhas. Na faixa, nos 2/3 de baixo, a parede deve ficar quase toda coberta; no topo a
   densidade não cai abaixo de 70%. Toda ponta de ramo/galho/gavinha termina num cacho de 2-3 folhas; nenhum trecho de ramo
   visível sem folha maior que 0.15 m. No máximo 1 gavinha por hera.
5. **Cores**: `mat("Hera", (0.22, 0.48, 0.25))`. Distribuição: Folha ~55%, Folha2 ~25% (pontas, topo, e maior), Hera ~20%
   (mais perto da parede, parte de baixo).
6. **Faixa mais estreita e folha inteira dentro dela**: meia-largura 0.30 (antes 0.38), com borda irregular (meia-largura por
   altura variando 0.18-0.30 por ruído suave do rng). A FOLHA INTEIRA (todos os vértices) tem de ficar dentro da faixa
   (âncora presa à faixa menos a extensão da folha). Isso tira as folhas de cima da porta da Casa Grande (porta em |u| ≤ 0.65,
   hera em u = -1.0).
7. Mantenha: assinatura, RNG próprio com o mesmo seed, consumo do `random` global igual ao laço antigo, fitas dos ramos,
   materiais [Tronco, Hera, Folha, Folha2], UV com o nome da Synty, `VEG.append`.

## Verificação extra (além das do brief original)
- Imprima por casa: nº de folhas, tris de `*_Vegetacao`, menor distância de vértice de folha à parede, e o maior |u| de vértice
  de folha da hera u=-1.0 da Casa Grande (tem de ser ≤ 1.30 e ≥ 0.70 em módulo, ou seja, fora da porta).
- Renders antes/depois como no brief original (sobrescreva `.boss/renders/hera-*.png`), MAIS um render "noite" da frente da
  Casa Grande com luz baixa azulada e uma luz pontual quente no lugar do lampião (u=1.2, z=2.4, 0.5 m à frente da parede),
  câmera a 6 m, altura 1.7 m: `.boss/renders/hera-noite-casa-grande.png`.
