# det-04 — cortina DENTRO da janela (atrás de um vidro transparente)

Leia `.boss/briefs/det-00-contexto.md` (regras, RANDSTATE, onde gerar/copiar, hera e `OPEN` intocáveis). Memória do PC curta: um
Blender por vez, sem renders (o Claude confere na Unity).

## Problema
O usuário: "se a cortina é da parte de dentro da casa, tinha que estar dentro". Hoje, em `window()` (`gerar_vilarejo.py`), o vidro é um
bloco opaco emissivo (`Janela`, e 0.06, frente em e ≈ 0.11) e a cortina/varão/bandô ficam NA FRENTE dele (e 0.115-0.17), entre o vidro e
os caixilhos.

## Mudança (camadas, de trás para frente; "e" = distância da parede, como em `face_pt`)
1. **Fundo iluminado** (interior): mantenha o bloco `Janela` atual e o meio-cilindro `Janela` do arco como estão (frente em e ≈ 0.11).
2. **Cortina por dentro**: painéis com pregas e laço como estão (e 0.115-0.147); varão de latão em e 0.135; bandô em e 0.15 (hoje 0.16).
   Nada da cortina pode passar de e 0.155.
3. **Vidro**: material novo `mat("Vidro", (0.95, 0.90, 0.78))` (na Unity vira transparente). Placa fina (0.006) cobrindo a abertura
   retangular (w x h) e meio-disco fino no arco (cilindro de 16 lados, raio w/2), em e = 0.165.
4. **Caixilhos** (grade, raios do arco e trinco): passam para a frente do vidro, centrados em e = 0.175 (profundidade 0.03).
5. **Vão fechado**: tiras de Madeira em volta da abertura, do plano da moldura (e 0.08) até e 0.19, com 0.04 de espessura: 2 laterais,
   1 em baixo e, se `arched`, 9 segmentos acompanhando o arco (se não, 1 em cima). Assim, de lado, não se vê o "sanduíche".
6. Moldura de fora, aduelas de pedra, peitoril, mísulas e floreira: como estão (ajuste só o que encostar errado nas camadas novas).
7. **Ruína** (`RUIN`): sem vidro (quebrado), sem cortina (já é assim); o resto igual. O `SWAP` já apaga o `Janela`.
8. Garanta que toda face nova das cortinas, vidro e vão fique virada para fora da parede (normal · normal_da_face > 0), sem depender do
   recálculo do `mesh_obj` (foi isso que sumiu com a cortina nas paredes laterais).

Vale para todas as chamadas (casas e moinho; o moinho e a lucarna continuam `curtains=False`, mas ganham vidro e vão).

## Checagens
RANDSTATE igual nos 27 modelos. Copiar os 6 FBX das casas e `SM_Moinho_Vento.fbx`; apagar `_det_build` (se o shell bloquear, avise).
Relatório curto: tris antes -> depois dos 7 FBX, RANDSTATE, nome exato do material do vidro no FBX.
