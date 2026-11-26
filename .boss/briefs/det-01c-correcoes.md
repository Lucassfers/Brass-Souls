# det-01c — duas correções do det-01 (fazer ANTES do det-02, na mesma execução)

Visto na Unity (`UIReview/Visual/det1-print.png`, `det1-porta.png`, `det1-janela.png`):

1. **Cobertura da porta parece uma prateleira**: de frente é só uma prancha fina com duas mãos-francesas. Troque por um TELHADINHO
   DE DUAS ÁGUAS com a cumeeira perpendicular à parede (de frente se vê o triângulo, como a empena da casa): largura dw + 0.8,
   avanço 0.75, altura da cumeeira 0.35 acima do beiral; duas águas de Telhado (0.07 de espessura) com 2 frisos de telha em cada;
   empena da frente em Madeira (prism triangular, 0.06) com filete de latão nas duas bordas inclinadas; mãos-francesas sob as duas
   quinas da frente indo até a parede; base do telhadinho em z_top + 0.15. Mesmas regras de folga (lampião da Casa Grande, janelas,
   hera) e kwarg `canopy`.
2. **Calha da ala lateral atravessa a casa principal** (cano de cobre espetado entre a ala e a casa grande): em `house()`, não crie a
   calha de um lado se ela cair dentro da projeção de outra casa já registrada em `HOUSE_FP` (no mesmo modelo). Ponha tampa (disco
   de Cobre, 8 lados) nas duas pontas de cada calha.

RANDSTATE continua igual em todos os modelos. Copiar os mesmos 7 FBX do det-01.
