# det-03c — topo das floreiras cheio + risco no atlas de folhas

Leia `.boss/briefs/det-00-contexto.md` (regras, RANDSTATE, onde gerar/copiar). Memória do PC curta: um Blender por vez, SEM renders.

Visto na Unity (`UIReview/Visual/det7-floreira-janela.png`, `det7-floreira-solta.png`):
1. **Risco no atlas** `Materiais/Folha_Vaso.png`: nas células de raminho (coluna da direita), o caule horizontal do topo atravessa a
   célula de ponta a ponta e aparece como risco fino em cada raminho pendente. Em `Fonte~/gerar_texturas_vaso.py`, faça o caule desses
   raminhos ficar inteiro DENTRO da célula (margem de 8 px de todas as bordas, nada encostando na borda) e regenere SÓ `Folha_Vaso.png`.
2. **Topo ralo** em `planter()` (`Fonte~/gerar_vilarejo.py`): em cima parecem mudinhas com poucas flores isoladas em hastes compridas.
   - folhas das touceiras do topo: ~2x mais cartões, touceiras encostadas umas nas outras cobrindo a caixa de ponta a ponta (a terra
     só aparece em frestas);
   - flores do topo: ~2,5x mais, em grupos de 4-8, hastes CURTAS (0.01-0.05 acima das folhas, não 0.12), tamanho 0.12-0.16;
     metade dos grupos na borda da frente, caindo levemente para fora (como floreira transbordando);
   - pendentes: mantenha.
   Mesmas regras em RUIN (metade/30%).

RANDSTATE igual nos 27 modelos; copie os 6 FBX das casas e `SM_Floreira.fbx`; apague `_det_build`. Relatório curto: tris dos 7 FBX,
RANDSTATE, e confirmação de que nenhum pixel com alpha > 0 toca a borda das células do `Folha_Vaso.png`.
