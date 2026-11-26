# det-02b — floreiras mais cheias e flores visíveis (ajuste do det-02)

Leia `.boss/briefs/det-00-contexto.md` e `.boss/briefs/det-02-floreiras.md`. O det-02 já foi feito por você; ajuste SÓ os parâmetros do
plantio (função compartilhada das floreiras) em `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`. Nada de mudar caixa, ferragens,
hera, janelas, porta ou o consumo do `random` global.

Visto na Unity (`UIReview/Visual/det2-floreira-janela.png`, `det2-print.png`, `det2-floreira-solta.png`): a folhagem é uma camada rasa
deitada sobre a caixa, as flores são pequenas demais (somem a 6 m) e a floreira solta parece uma caixa quase vazia com tampa.

Mudanças:
- Monte: altura 0.30 nas de janela/Casa da Roda e 0.40 na solta (antes 0.20); cobre a terra toda (comprimento = caixa, profundidade =
  caixa + 0.04); folhas 0.12-0.17 e ~1,8x mais cartões.
- Flores: 0.12-0.17 m, ~1 a cada 4 cm de caixa, na casca externa do monte (30% de fora), afastadas 0.03-0.06 para fora da folhagem
  (ficam por cima das folhas), viradas para cima-e-para-fora. Mantém cor dominante + ~25% margaridas.
- Floreira solta: monte nos dois lados compridos e pendentes nos dois lados, como já está.
- RUIN: mesma regra (metade das folhas, 30% das flores).

RANDSTATE igual em todos os modelos. Copie de novo os 6 FBX das casas e `SM_Floreira.fbx`. Sem renders (o Claude captura na Unity).
Relatório: tris antes -> depois dos 7 FBX e resultado do RANDSTATE.
