# props-01b — correção do props-01: um alvo não pode servir de apoio para outro

Mesmas regras e mesmo método de medição de `.boss/briefs/props-01-chao.md` (leia). Seu relatório anterior está no fim de
`.boss/logs/props-01.log`. NÃO chame `AssetDatabase.Refresh`/reimport (outro agente está regenerando FBX em paralelo; não mexa em
`Assets/Art/Models/`). O editor deve estar fora do Play; se estiver em Play, saia antes.

## Problema (revisão do Claude)
Vários alvos usaram OUTRO alvo como apoio e não desceram (ou desceram errado):
- `Corrente do Guardião 1.0..4.1` (8) apoiadas umas nas outras; `Rastro de correntes 1..4` idem; `Frasco abandonado 3` e `5`;
  conjunto em (5,116): `SM_Gen_Prop_Crate_01`, `SM_Gen_Prop_Barrel_Wood_01`, `SM_Gen_Prop_Plank_02` apoiados entre si;
  caixote (28,120) no `Plank_02`; `Fita de cabelo 1` (folga final +0.0195) na `Fita de cabelo 2`.
- `Pilha 2` (Tábuas queimadas 2.*) ficou em cima do `SM_Gen_Prop_Potion_01` e das fitas da `Nota - Casa`: a pilha cobre o item de
  história.
- Cerca (19.0, *, 27.1) desceu 0.23 m usando OUTRA `SM_Cerca_Madeira` como apoio: agora está enterrada.

## Fazer
1. Regra nova de apoio: ficam FORA dos colisores temporários (a) todos os alvos da lista do props-01 e seus grupos, e (b) todo objeto
   com o MESMO nome do alvo (ex.: as outras `SM_Cerca_Madeira`, as outras correntes). Apoio = terreno, estradas, casas, pedras etc.
2. Cerca (19.0, *, 27.1): volte `y` para 0.80677 e meça de novo com a regra nova.
3. Pilha 2: desloque o grupo inteiro (5 tábuas + `Fogo residual 2`, `Luz do fogo 2`, `Fumaça da casa 2`) no plano X/Z, a MENOR
   distância possível, para que a projeção das tábuas fique ≥ 0.15 m longe de `SM_Gen_Prop_Potion_01` (+ `Éter no frasco - casa`
   fica onde está) e das fitas de `Nota - Casa`; escolha a direção com chão livre (só terreno/estrada embaixo, sem invadir casa,
   cerca ou outro prop). Depois desça-a pela regra nova.
4. Rode a medição/descida de novo em TODOS os alvos do props-01 com a regra nova (quem já está no chão fica: queda ≤ 0.02).
5. Salve a cena.

## Files
`Assets/Scenes/Scene_World_02.unity`. Mais nada.

## Done when
1. Tabela só dos alvos que mudaram nesta rodada: y antes -> depois (e X/Z da pilha 2), queda, apoio.
2. Re-medição com a regra nova: TODO alvo com folga entre -0.05 e 0.01, exceto `SM_Gen_Prop_Table_01` (já enterrada; não mexa).
3. MeshColliders na cena: mesma contagem de antes; diff da cena só em Transform dos alvos.
4. Capturas `UIReview/Visual/props/depois2_K.png` nas poses 0,1,2,3,5,6 do props-01 + `depois2_7.png` de `(-30.0,2.5,166.0)` olhando
   `(-33.5,0.1,170.0)` (correntes da arena). Antes de renderizar, se existir `GrassComputeScript` na cena, atribua por reflexão o campo
   `m_MainCamera` à câmera temporária e chame `Update` (a grama tem de aparecer); restaure depois.
5. Console sem erros novos; editor fora do Play.
