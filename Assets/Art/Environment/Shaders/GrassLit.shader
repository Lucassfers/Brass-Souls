// Grama iluminada para a ferramenta de grama (GrassComputeScript).
// Lê as lâminas geradas pelo compute shader, como o shader original, mas recebe a luz
// e a sombra do sol, a luz ambiente, as luzes pontuais (tochas) e a névoa da cena.
// Contra o sol, as pontas acendem por translucidez.
Shader "BrassSouls/Environment/Grass Lit"
{
    Properties
    {
        _TopTint ("Ponta (definida pelo preset de grama)", Color) = (1, 1, 1, 1)
        _BottomTint ("Base (definida pelo preset de grama)", Color) = (0.2, 0.2, 0.2, 1)
        _DirectStrength ("Luz direta", Range(0, 2)) = 1
        _AmbientStrength ("Luz ambiente", Range(0, 2)) = 1
        _Translucency ("Translucidez contra o sol", Range(0, 4)) = 1.2
        _TranslucencyPower ("Abertura da translucidez", Range(1, 16)) = 4
        _BaseOcclusion ("Escurecimento da base", Range(0, 1)) = 0.55
        // Controles de iluminação em faixas e sombra fria.
        _ToonThreshold ("Limiar toon", Range(0, 1)) = 0.45
        _ToonSmoothness ("Suavidade toon", Range(0.01, 1)) = 0.25
        _ShadowTint ("Cor da sombra", Color) = (0.55, 0.68, 0.75, 1)
        // Controles do gradiente pintado e brilho no topo.
        _GradientPower ("Curva do gradiente", Range(0.1, 4)) = 1.4
        _TipHighlight ("Cor do brilho da ponta", Color) = (1.0, 0.98, 0.75, 1)
        _TipHighlightStrength ("Brilho da ponta", Range(0, 1)) = 0.35
        // Controles das manchas de cor em escala de mundo.
        _PatchColor ("Cor das manchas", Color) = (0.85, 0.92, 0.4, 1)
        _PatchStrength ("Força das manchas", Range(0, 1)) = 0.3
        _PatchScale ("Frequência das manchas por metro", Range(0.067, 0.2)) = 0.1
        // Controle do contorno iluminado pelo céu nas pontas.
        _RimStrength ("Brilho do contorno", Range(0, 1)) = 0.15
    }

    SubShader
    {
        Tags
        {
            "RenderPipeline" = "UniversalPipeline"
            "RenderType" = "Opaque"
            "Queue" = "Geometry"
        }

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }

            Cull Off

            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Vert
            #pragma fragment Frag

            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile _ _FORWARD_PLUS
            #pragma multi_compile_fog

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            // Mesmo formato gravado por GrassBlades.compute.
            struct DrawVertex
            {
                float3 positionWS;
                float2 uv;
            };

            struct DrawTriangle
            {
                float3 normalOS;
                float3 diffuseColor;
                DrawVertex vertices[3];
            };

            StructuredBuffer<DrawTriangle> _DrawTriangles;

            CBUFFER_START(UnityPerMaterial)
                half4 _TopTint;
                half4 _BottomTint;
                half _DirectStrength;
                half _AmbientStrength;
                half _Translucency;
                half _TranslucencyPower;
                half _BaseOcclusion;
                // Parâmetros do acabamento pintado da grama.
                half _ToonThreshold;
                half _ToonSmoothness;
                half4 _ShadowTint;
                half _GradientPower;
                half4 _TipHighlight;
                half _TipHighlightStrength;
                half4 _PatchColor;
                half _PatchStrength;
                float _PatchScale;
                half _RimStrength;
            CBUFFER_END

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float2 uv : TEXCOORD1;
                half3 tint : TEXCOORD2;
                half fogFactor : TEXCOORD3;
                // Normal da lâmina reservada ao contorno da silhueta.
                half3 bladeNormalWS : TEXCOORD4;
            };

            // Ruído de valor suave em células de aproximadamente dez metros, sem textura.
            float GrassPatchNoise(float2 worldXZ)
            {
                float2 cellXZ = floor(worldXZ);
                float2 fractionXZ = frac(worldXZ);
                float2 blendXZ = fractionXZ * fractionXZ * (3.0 - 2.0 * fractionXZ);
                float hash00 = frac(sin(dot(cellXZ, float2(127.1, 311.7))) * 43758.5453);
                float hash10 = frac(sin(dot(cellXZ + float2(1.0, 0.0), float2(127.1, 311.7))) * 43758.5453);
                float hash01 = frac(sin(dot(cellXZ + float2(0.0, 1.0), float2(127.1, 311.7))) * 43758.5453);
                float hash11 = frac(sin(dot(cellXZ + float2(1.0, 1.0), float2(127.1, 311.7))) * 43758.5453);
                return lerp(lerp(hash00, hash10, blendXZ.x), lerp(hash01, hash11, blendXZ.x), blendXZ.y);
            }

            Varyings Vert(uint vertexID : SV_VertexID)
            {
                DrawTriangle tri = _DrawTriangles[vertexID / 3];
                DrawVertex vertex = tri.vertices[vertexID % 3];

                Varyings output;
                output.positionWS = vertex.positionWS;
                output.positionCS = TransformWorldToHClip(vertex.positionWS);
                output.uv = vertex.uv;
                output.tint = tri.diffuseColor;
                output.fogFactor = ComputeFogFactor(output.positionCS.z);
                // O compute já fornece a normal no mesmo espaço das posições deformadas.
                output.bladeNormalWS = dot(tri.normalOS, tri.normalOS) > 0.0
                    ? normalize(tri.normalOS) : half3(0.0, 1.0, 0.0);
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                // 0 na base da lâmina, 1 na ponta.
                half tip = saturate(input.uv.y);
                // Gradiente curvo, manchas amplas e brilho restrito aos quinze por cento finais.
                half gradient = pow(tip, max(_GradientPower, 0.1));
                half3 albedo = lerp(_BottomTint.rgb, _TopTint.rgb, gradient) * input.tint;
                half patchNoise = (half)GrassPatchNoise(input.positionWS.xz * _PatchScale);
                albedo = lerp(albedo, _PatchColor.rgb * input.tint, patchNoise * _PatchStrength);
                half tipHighlightMask = smoothstep(0.85, 1.0, tip);
                albedo = lerp(albedo, _TipHighlight.rgb * input.tint, tipHighlightMask * _TipHighlightStrength);
                albedo *= lerp(1.0 - _BaseOcclusion, 1.0, tip);

                // A grama é iluminada como o chão em que está: normal para cima.
                half3 normalWS = half3(0.0, 1.0, 0.0);
                half3 viewDirWS = GetWorldSpaceNormalizeViewDir(input.positionWS);

                float4 shadowCoord = TransformWorldToShadowCoord(input.positionWS);
                Light mainLight = GetMainLight(shadowCoord);
                half shadow = mainLight.shadowAttenuation * mainLight.distanceAttenuation;

                half wrap = saturate(dot(normalWS, mainLight.direction) * 0.5 + 0.5);
                // Duas faixas suaves preservam a sombra recebida e tingem o ambiente de azul.
                half toonHalfWidth = max(_ToonSmoothness * 0.5, 0.005);
                half toonDiffuse = smoothstep(_ToonThreshold - toonHalfWidth, _ToonThreshold + toonHalfWidth, wrap);
                half3 shadowTint = lerp(_ShadowTint.rgb, half3(1.0, 1.0, 1.0), toonDiffuse * shadow);
                half backlight = pow(saturate(dot(viewDirWS, -mainLight.direction)), _TranslucencyPower) * tip * _Translucency;

                half3 lighting = SampleSH(normalWS) * _AmbientStrength * shadowTint;
                lighting += mainLight.color * shadow * (toonDiffuse * _DirectStrength + backlight);

            #if defined(_ADDITIONAL_LIGHTS)
                // O laço de luzes do Forward+ lê estes dois campos.
                InputData inputData = (InputData)0;
                inputData.positionWS = input.positionWS;
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);

                uint lightCount = GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(lightCount)
                    Light light = GetAdditionalLight(lightIndex, input.positionWS);
                    half lightWrap = saturate(dot(normalWS, light.direction) * 0.5 + 0.5);
                    lighting += light.color * (light.distanceAttenuation * lightWrap);
                LIGHT_LOOP_END
            #endif

                half3 color = albedo * lighting;
                // Contorno suave de céu nas pontas, usando a normal da lâmina dos dois lados.
                half3 bladeNormalWS = input.bladeNormalWS * rsqrt(max(dot(input.bladeNormalWS, input.bladeNormalWS), 0.0001));
                half rim = pow(1.0 - saturate(abs(dot(bladeNormalWS, viewDirWS))), 3.0);
                color += max(SampleSH(normalWS), half3(0.0, 0.0, 0.0)) * _AmbientStrength
                    * _TipHighlight.rgb * rim * tipHighlightMask * _RimStrength;
                color = MixFog(color, input.fogFactor);
                return half4(color, 1.0);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }

            Cull Off
            ZWrite On
            ColorMask 0

            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex ShadowVert
            #pragma fragment ShadowFrag
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

            // Mesmo formato do ForwardLit e do GrassBlades.compute, já deformado pelo vento.
            struct DrawVertex
            {
                float3 positionWS;
                float2 uv;
            };

            struct DrawTriangle
            {
                float3 normalOS;
                float3 diffuseColor;
                DrawVertex vertices[3];
            };

            StructuredBuffer<DrawTriangle> _DrawTriangles;
            float3 _LightDirection;
            float3 _LightPosition;

            float4 ShadowVert(uint vertexID : SV_VertexID) : SV_POSITION
            {
                DrawTriangle tri = _DrawTriangles[vertexID / 3];
                float3 positionWS = tri.vertices[vertexID % 3].positionWS;
                float3 normalWS = dot(tri.normalOS, tri.normalOS) > 0.0
                    ? normalize(tri.normalOS) : float3(0.0, 1.0, 0.0);

            #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                float3 lightDir = normalize(_LightPosition - positionWS);
            #else
                float3 lightDir = _LightDirection;
            #endif

                float4 positionCS = TransformWorldToHClip(ApplyShadowBias(positionWS, normalWS, lightDir));
            #if UNITY_REVERSED_Z
                float clamped = min(positionCS.z, positionCS.w * UNITY_NEAR_CLIP_VALUE);
            #else
                float clamped = max(positionCS.z, positionCS.w * UNITY_NEAR_CLIP_VALUE);
            #endif
                // Como no URP 17, o clamp do near plane só se aplica à luz direcional.
                positionCS.z = lerp(positionCS.z, clamped, IsDirectionalLight());
                return positionCS;
            }

            half4 ShadowFrag() : SV_Target
            {
                return 0;
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }

            Cull Off
            ZWrite On
            ColorMask R

            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex DepthVert
            #pragma fragment DepthFrag

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            // Mesmo formato e mesmas posições do ForwardLit, sem bias de sombra.
            struct DrawVertex
            {
                float3 positionWS;
                float2 uv;
            };

            struct DrawTriangle
            {
                float3 normalOS;
                float3 diffuseColor;
                DrawVertex vertices[3];
            };

            StructuredBuffer<DrawTriangle> _DrawTriangles;

            float4 DepthVert(uint vertexID : SV_VertexID) : SV_POSITION
            {
                DrawTriangle tri = _DrawTriangles[vertexID / 3];
                return TransformWorldToHClip(tri.vertices[vertexID % 3].positionWS);
            }

            half DepthFrag(float4 positionCS : SV_POSITION) : SV_Target
            {
                return positionCS.z;
            }
            ENDHLSL
        }
    }

    Fallback Off
}
