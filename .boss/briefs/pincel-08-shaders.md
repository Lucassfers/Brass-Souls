Autorização: a árvore de trabalho tem alterações locais de outras tarefas. Não mexa nelas. Não faça commit.

Goal: dois toggles novos em shaders do projeto, sem mudar NADA no visual de quem não os ligar:
(a) casca com textura e normal map no tronco da árvore (Anime Foliage); (b) mapeamento triplanar em espaço de objeto
(World Triplanar Lit), para objetos que se movem não "escorregarem" a textura.

Files: Assets/Art/Environment/Shaders/AnimeFoliage.shader, Assets/Art/Environment/Shaders/WorldTriplanarLit.shader
(e os .hlsl que só eles incluem, se precisar). Nada mais.

(a) AnimeFoliage: `[Toggle(_BARK_MAP)] _BarkMap ("Casca: usar textura e relevo", Float) = 0`, `_BumpMap ("Relevo da casca", 2D) = "bump" {}`,
`_BumpScale ("Força do relevo", Range(0,2)) = 1`. Com _BARK_MAP ligado e _LEAF_CARDS desligado: albedo *= _BaseMap.rgb
(com _BaseMap_ST) e a normal do pixel vem do _BumpMap em tangent space (precisa de tangente no vertex input) ANTES da
iluminação toon e do laço de luzes pontuais (_PointLightStrength). Desligado: código idêntico ao de hoje.
Coloque as propriedades novas no CBUFFER de todos os passes (SRP Batcher). shader_feature_local.

(b) WorldTriplanarLit: `[Toggle(_OBJECT_SPACE)] _ObjectSpace ("Mapear no espaço do objeto", Float) = 0`. Ligado: a projeção
triplanar (coordenadas, pesos e normais da amostra) usa posição e normal em ESPAÇO DE OBJETO, multiplicadas pela escala do
objeto (comprimento das colunas de UNITY_MATRIX_M) para o tiling continuar em metros; o resultado da normal volta para mundo
antes da iluminação. Vale para todos os passes que amostram textura/normal. AntiTile e manchas continuam em mundo.
Desligado: idêntico a hoje.

Cuidado: `point` é palavra reservada em HLSL; não use como nome de variável.

Unity: compile pelo unityMCP `execute_code` (única ferramenta liberada): AssetDatabase.ImportAsset(path, ForceUpdate) nos dois
e ShaderUtil.GetShaderMessages(shader) => zero erros; ShaderUtil.ShaderHasError false. Não entre em Play.
Não altere materiais.

Done when: os dois shaders compilam sem erro e sem aviso novo; o diff mostra só blocos novos sob #if defined(_BARK_MAP) /
_OBJECT_SPACE + propriedades/keywords; liste as linhas do diff que mudam código já existente fora desses blocos (deve ser só
o vertex input/varyings para levar tangente/posição de objeto).
