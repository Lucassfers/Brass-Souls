# grass-06-genshin — shader da grama estilo Genshin

Autorizado trabalhar sobre a árvore suja (GrassLit.shader já tem alterações locais nossas: preserve-as e construa em cima).
Sem git add/commit/checkout/reset. Não use Unity/MCP. Edite SOMENTE `Assets/Art/Environment/Shaders/GrassLit.shader`.

Objetivo: grama com leitura anime/Genshin (Mondstadt), mantendo tudo que já funciona (leitura das lâminas do compute,
sombra recebida e projetada, luzes adicionais, névoa, translucidez, vento por textura).

Acrescentar (cada item com propriedade própria e default que já dê o visual bom; materiais existentes não definem
essas propriedades, então o default é o que vale):
1. Iluminação toon suave: difusa em 2 faixas com transição macia (`_ToonThreshold` ~0.45, `_ToonSmoothness` ~0.25)
   em vez de Lambert puro; lado na sombra tingido com cor fria/azulada (`_ShadowTint` ~ (0.55,0.68,0.75)), nunca cinza.
2. Gradiente base->ponta mais pintado: curva (`_GradientPower` ~1.4) e faixa de brilho na ponta
   (`_TipHighlight` cor ~ (1.0,0.98,0.75), `_TipHighlightStrength` ~0.35, só no topo ~15% da lâmina).
3. Variação de cor por manchas grandes no mundo (5–15 m): ruído suave de baixa frequência pela posição de mundo
   misturando com `_PatchColor` (verde-amarelado ~ (0.85,0.92,0.4)), força `_PatchStrength` ~0.3. Use função de
   ruído própria em HLSL (sem textura nova). Não use nomes reservados de HLSL (ex.: `point`, `line`, `sample`).
4. Leve rim light do céu nas pontas (`_RimStrength` ~0.15) para destacar silhueta.

Mantenha os caminhos de sombra (ShadowCaster) intactos. Comente cada bloco novo em uma linha (em português).
Ao final, releia o arquivo procurando erro de sintaxe HLSL, variáveis não declaradas e palavras reservadas, e
liste as propriedades novas com defaults. Não há como compilar aqui; o Claude compila na Unity depois.
