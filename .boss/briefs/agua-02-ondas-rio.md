# Brief: ondas e espuma no material do rio

Arquivo ÚNICO a alterar: `Assets/Art/Models/Vilarejo/Materiais/Agua_Rio_Vilarejo.mat` (YAML de material da Unity, shader Stylized Water 3).
Edite o texto do arquivo diretamente. Não abra a Unity, não use MCP, não toque em nenhum outro arquivo, não faça commit.

Alterações exatas (mantenha indentação e formato YAML; só troque os valores):

1. Em `m_ValidKeywords`, acrescente a linha `  - _SURFACE_FOAM_SINGLE` logo depois de `  - _RIVER` (ordem alfabética, antes de `_TRANSLUCENCY`). Não mexa em `m_InvalidKeywords`.
2. Em `m_Floats`:
   - `_VertexColorWaveFlattening: 1` -> `0`
   - `_WaveHeight: 0.274` -> `0.45`
   - `_NormalStrength: 0.332` -> `0.5`
   - `_FoamBaseAmount: 0` -> `0.8`
   - `_FoamClipping: 0` -> `0.4`
   (Não confunda com `_FoamClippingDynamic`.)
3. Em `m_Colors`: `_FoamTiling: {r: 0.1, g: 0.1, b: 0, a: 0}` -> `_FoamTiling: {r: 0.3, g: 0.3, b: 0, a: 0}`.
   Existe também um `_FoamTiling: 0.20000002` em `m_Floats`: NÃO altere esse.

Critério de aceite: `git diff` do arquivo mostra exatamente 7 linhas trocadas/adicionadas (1 keyword + 5 floats + 1 cor) e nada mais.
