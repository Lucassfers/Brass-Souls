Goal: a grama MinionsArt (compute) passa a PROJETAR sombra e ganha vento por textura (rajadas que atravessam o campo, como no artigo do Roystan), mais forte que hoje.

Autorização: há alterações locais preexistentes (céu novo, .boss/ etc.). Trabalhe sobre elas, não as toque. Sem commit, sem trocar branch. NÃO use ferramentas da Unity/MCP (o Claude compila e testa depois); só edite arquivos.

Files (só estes):
- `Assets/Art/Environment/Shaders/GrassLit.shader`
- `Assets/Tools/GrassTool MinionsART/GrassBlades.compute`
- `Assets/Tools/GrassTool MinionsART/GrassComputeScript.cs`
- `Assets/Tools/GrassTool MinionsART/SO_GrassSettings.cs`
- `Assets/Art/Environment/Grass/Grass Settings - Clear Day.asset` (YAML, só valores/campos novos)
Nos arquivos da pasta Tools (terceiros), marque cada trecho alterado com o comentário `// BRASS SOULS:` explicando em 1 linha.

1. Sombra — `GrassLit.shader` (URP 17, Unity 6):
   - adicionar Pass `Name "ShadowCaster"`, `Tags { "LightMode"="ShadowCaster" }`, `Cull Off`, `ZWrite On`, `ColorMask 0`, lendo o mesmo `StructuredBuffer<DrawTriangle> _DrawTriangles` por `SV_VertexID` (copie as structs do pass ForwardLit; o formato vem do GrassBlades.compute);
   - aplicar bias como o ShadowCasterPass.hlsl do URP: `#pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW`, `float3 _LightDirection; float3 _LightPosition;`, `ApplyShadowBias(positionWS, normalWS, lightDir)` e clamp de near plane com `UNITY_REVERSED_Z`. Normal da lâmina: use `tri.normalOS` se for não-nula, senão (0,1,0). Includes: Core.hlsl, Shadows.hlsl.
   - adicionar também Pass `DepthOnly` (LightMode DepthOnly, ZWrite On, ColorMask R) com o mesmo vértice, para SSAO/depth prepass não ignorar a grama.
   - O `GrassComputeScript` já passa `currentPresets.castShadow` ao `Graphics.DrawProceduralIndirect`; confirme e não mude a assinatura.
2. Vento por textura — `GrassBlades.compute`:
   - novos uniforms: `Texture2D<float4> _WindTex; SamplerState sampler_linear_repeat_WindTex` (ou `SamplerState linear_repeat_sampler`), `float _WindTexScale; float2 _WindDirection; float _WindGustStrength; float _WindGustSpeed;`
   - por ponto: `float2 uv = positionWS.xz * _WindTexScale + _Time.y * _WindGustSpeed * _WindDirection;` `float g = _WindTex.SampleLevel(sampler, uv, 0).r;` deslocamento extra `float3(_WindDirection.x, 0, _WindDirection.y) * (g * 2 - 0.3) * _WindGustStrength`, somado ao `wind1` existente (as senoides ficam como balanço fino). Mantenha a base da lâmina (segmento 0) sem vento, como hoje.
   - não use `point` nem outras palavras reservadas de HLSL como nome de variável.
3. `SO_GrassSettings.cs`: campos novos com Header "Vento por textura (Brass Souls)": `public Texture2D windTexture; public float windTextureScale = 0.03f; public Vector2 windDirection = new Vector2(1, 0.4f); public float windGustStrength = 0.25f; public float windGustSpeed = 0.08f;`
   `GrassComputeScript.cs`: onde já seta `_WindSpeed`/`_WindStrength`, setar os novos (direção normalizada; se `windTexture` for null, usar `Texture2D.grayTexture` e gust 0). `SetTexture` no kernel certo (`m_IdGrassKernel`).
4. Preset `Grass Settings - Clear Day.asset`: `windStrength: 0.15`, `castShadow: 1`, `windTexture` = `Assets/Art/Environment/Textures/Sky/Sky_BaseNoise.png` (pegue o guid no .meta; fileID 2800000, type 3), demais campos novos com os padrões acima.

Done when: os arquivos acima editados; `git diff --stat` não mostra nenhum outro arquivo alterado; relatório curto listando as mudanças. (Compilação e captura são do Claude.)
