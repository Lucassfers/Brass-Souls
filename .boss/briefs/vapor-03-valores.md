Goal: gravar valores calibrados no material do vapor volumétrico.

AUTORIZAÇÃO: árvore de trabalho suja com trabalho do usuário; pode trabalhar sobre ela. Não faça commit/stash/checkout/restore.

Files (só este): Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Vapor_Volume.mat

Edite o YAML do .mat (seção m_Floats), trocando só estes valores:
_Density: 60
_TopThin: 0.8
_CreviceStrength: 0.25
_CreviceLow: 0.1
_CreviceHigh: 0.35
_ToonThreshold: 0.15
_ToonThreshold2: 0.45
_ShadowStrength: 3

Não altere mais nada no arquivo.
Done when: `git diff --no-index` não se aplica (arquivo não rastreado); confira com grep que as 8 linhas têm os valores acima e que nenhum outro arquivo mudou.
