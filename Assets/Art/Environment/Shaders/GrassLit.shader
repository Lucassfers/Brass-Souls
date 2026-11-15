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
            CBUFFER_END

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float2 uv : TEXCOORD1;
                half3 tint : TEXCOORD2;
                half fogFactor : TEXCOORD3;
            };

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
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                // 0 na base da lâmina, 1 na ponta.
                half tip = saturate(input.uv.y);
                half3 albedo = lerp(_BottomTint.rgb, _TopTint.rgb, tip) * input.tint;
                albedo *= lerp(1.0 - _BaseOcclusion, 1.0, tip);

                // A grama é iluminada como o chão em que está: normal para cima.
                half3 normalWS = half3(0.0, 1.0, 0.0);
                half3 viewDirWS = GetWorldSpaceNormalizeViewDir(input.positionWS);

                float4 shadowCoord = TransformWorldToShadowCoord(input.positionWS);
                Light mainLight = GetMainLight(shadowCoord);
                half shadow = mainLight.shadowAttenuation * mainLight.distanceAttenuation;

                half wrap = saturate(dot(normalWS, mainLight.direction) * 0.5 + 0.5);
                half backlight = pow(saturate(dot(viewDirWS, -mainLight.direction)), _TranslucencyPower) * tip * _Translucency;

                half3 lighting = SampleSH(normalWS) * _AmbientStrength;
                lighting += mainLight.color * shadow * (wrap * _DirectStrength + backlight);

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
                color = MixFog(color, input.fogFactor);
                return half4(color, 1.0);
            }
            ENDHLSL
        }
    }

    Fallback Off
}
