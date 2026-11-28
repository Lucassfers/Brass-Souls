// Material de mundo mapeado pela posição (sem UV): a textura tem sempre o mesmo tamanho
// em metros, qualquer que seja a escala do objeto. Feito para blocos de greybox:
// faces voltadas para cima ou para baixo usam o mapa de topo (piso) e as laterais usam
// o mapa de parede. As juntas atravessam os blocos vizinhos sem emenda.
Shader "BrassSouls/Environment/World Triplanar Lit"
{
    Properties
    {
        [Toggle(_OBJECT_SPACE)] _ObjectSpace ("Mapear no espaço do objeto", Float) = 0
        [Header(Topo)]
        [NoScaleOffset] _TopMap ("Albedo", 2D) = "white" {}
        [NoScaleOffset] [Normal] _TopNormal ("Normal", 2D) = "bump" {}
        _TopTiling ("Metros por repetição", Float) = 4

        [Header(Laterais)]
        [NoScaleOffset] _SideMap ("Albedo", 2D) = "white" {}
        [NoScaleOffset] [Normal] _SideNormal ("Normal", 2D) = "bump" {}
        _SideTiling ("Metros por repetição", Float) = 2

        [Header(Antirepeticao)]
        [Toggle(_ANTI_TILE)] _UseAntiTile ("Quebrar a repetição da textura", Float) = 0
        _AntiTileCell ("Tamanho das regiões (m)", Float) = 5
        _AntiTileBlend ("Borda de mistura (m)", Range(0, 1)) = 0.15

        [Header(Superficie)]
        _BaseColor ("Tinta", Color) = (1, 1, 1, 1)
        _NormalStrength ("Força do relevo", Range(0, 2)) = 1
        _Smoothness ("Lisura", Range(0, 1)) = 0.15
        _Metallic ("Metálico", Range(0, 1)) = 0
        _MacroVariation ("Variação larga", Range(0, 0.5)) = 0.12
        _MacroScale ("Escala da variação (m)", Float) = 9

        // Manchas em escala de mundo: o ruído nunca se repete e esconde a repetição da textura.
        [Header(Manchas)]
        _PatchTint ("Tinta das manchas", Color) = (1, 1, 1, 1)
        _PatchScale ("Tamanho das manchas (m)", Float) = 14
        _PatchContrast ("Nitidez da borda", Range(1, 16)) = 8
        [Toggle(_TOP_VARIANT)] _UseTopVariant ("Trocar a textura do topo nas manchas", Float) = 0
        [NoScaleOffset] _TopMapB ("Topo: albedo da variante", 2D) = "white" {}
    }

    SubShader
    {
        Tags
        {
            "RenderPipeline" = "UniversalPipeline"
            "RenderType" = "Opaque"
            "Queue" = "Geometry"
        }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Assets/Art/Environment/Shaders/AntiTile.hlsl"

        TEXTURE2D(_TopMap);     SAMPLER(sampler_TopMap);
        TEXTURE2D(_TopNormal);  SAMPLER(sampler_TopNormal);
        TEXTURE2D(_SideMap);    SAMPLER(sampler_SideMap);
        TEXTURE2D(_SideNormal); SAMPLER(sampler_SideNormal);
        TEXTURE2D(_TopMapB);

        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            float _TopTiling;
            float _SideTiling;
            float _UseAntiTile;
            float _AntiTileCell;
            float _AntiTileBlend;
            half _NormalStrength;
            half _Smoothness;
            half _Metallic;
            half _MacroVariation;
            float _MacroScale;
            half4 _PatchTint;
            float _PatchScale;
            half _PatchContrast;
            float _ObjectSpace;
        CBUFFER_END

        struct WorldSurface
        {
            half3 albedo;
            half3 normalWS;
        };

        float Hash21(float2 p)
        {
            float3 p3 = frac(float3(p.xyx) * 0.1031);
            p3 += dot(p3, p3.yzx + 33.33);
            return frac((p3.x + p3.y) * p3.z);
        }

        float ValueNoise(float2 p)
        {
            float2 i = floor(p);
            float2 f = frac(p);
            float2 u = f * f * (3.0 - 2.0 * f);
            float a = Hash21(i);
            float b = Hash21(i + float2(1.0, 0.0));
            float c = Hash21(i + float2(0.0, 1.0));
            float d = Hash21(i + float2(1.0, 1.0));
            return lerp(lerp(a, b, u.x), lerp(c, d, u.x), u.y);
        }

        float2 Hash22(float2 p)
        {
            float3 p3 = frac(float3(p.xyx) * float3(0.1031, 0.1030, 0.0973));
            p3 += dot(p3, p3.yzx + 33.33);
            return frac((p3.xx + p3.yz) * p3.zy) * 2.0 - 1.0;
        }

        // Ruído de gradiente (0..1, média 0,5): contornos orgânicos, sem a grade do ruído de valor.
        float GradientNoise(float2 p)
        {
            float2 i = floor(p);
            float2 f = frac(p);
            float2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
            float a = dot(Hash22(i), f);
            float b = dot(Hash22(i + float2(1.0, 0.0)), f - float2(1.0, 0.0));
            float c = dot(Hash22(i + float2(0.0, 1.0)), f - float2(0.0, 1.0));
            float d = dot(Hash22(i + float2(1.0, 1.0)), f - float2(1.0, 1.0));
            return lerp(lerp(a, b, u.x), lerp(c, d, u.x), u.y) * 0.7 + 0.5;
        }

        // Máscara de manchas (0 ou 1, com borda curta) a partir da posição no mundo.
        float PatchMask(float3 positionWS)
        {
            float2 p = (positionWS.xz + positionWS.y * float2(0.37, 0.53)) / _PatchScale;
            float n = GradientNoise(p) * 0.6 + GradientNoise(p * 2.3 + 11.3) * 0.28 + GradientNoise(p * 5.1 + 4.7) * 0.12;
            return saturate((n - 0.5) * _PatchContrast + 0.5);
        }

        // Escolhe a projeção pela direção da face e devolve albedo e normal em espaço de mundo.
        #if defined(_OBJECT_SPACE)
        WorldSurface SampleWorldSurface(float3 positionWS, float3 geometricNormalWS, float3 positionOS, float3 geometricNormalOS)
        #else
        WorldSurface SampleWorldSurface(float3 positionWS, float3 geometricNormalWS)
        #endif
        {
            float3 n = normalize(geometricNormalWS);
            #if defined(_OBJECT_SPACE)
                float3 objectScale = max(float3(length(UNITY_MATRIX_M._m00_m10_m20),
                                               length(UNITY_MATRIX_M._m01_m11_m21),
                                               length(UNITY_MATRIX_M._m02_m12_m22)), float3(1e-5, 1e-5, 1e-5));
                float3 positionMetersOS = positionOS * objectScale;
                // Normais usam a escala inversa no referencial local medido em metros.
                n = normalize(geometricNormalOS / objectScale);
            #endif
            float3 a = abs(n);
            bool isTop = a.y >= 0.6;
            bool alongX = a.x >= a.z;

            // Eixos de mundo que correspondem a +U e +V de cada projeção.
            float3 tangent = (isTop || !alongX) ? float3(1.0, 0.0, 0.0) : float3(0.0, 0.0, 1.0);
            float3 bitangent = isTop ? float3(0.0, 0.0, 1.0) : float3(0.0, 1.0, 0.0);

            float2 uv = isTop ? positionWS.xz / _TopTiling
                              : (alongX ? positionWS.zy : positionWS.xy) / _SideTiling;
            #if defined(_OBJECT_SPACE)
                uv = isTop ? positionMetersOS.xz / _TopTiling
                           : (alongX ? positionMetersOS.zy : positionMetersOS.xy) / _SideTiling;
            #endif

            // Derivadas explícitas: a amostragem fica dentro do desvio sem perder os mipmaps.
            float2 uvDx = ddx(uv);
            float2 uvDy = ddy(uv);

        #if defined(_ANTI_TILE)
            // A região em metros mantém albedo e normal alinhados, sem depender do tiling.
            float2 positionMeters = isTop ? positionWS.xz : (alongX ? positionWS.zy : positionWS.xy);
            #if defined(_OBJECT_SPACE)
                // As regioes AntiTile continuam nos eixos de mundo, mesmo ao girar o objeto.
                float3 worldAxes = abs(normalize(geometricNormalWS));
                positionMeters = worldAxes.y >= 0.6 ? positionWS.xz
                               : (worldAxes.x >= worldAxes.z ? positionWS.zy : positionWS.xy);
            #endif
            AntiTileRegion region = ComputeAntiTileRegion(positionMeters, _AntiTileCell, _AntiTileBlend);
        #endif

            float patch = PatchMask(positionWS);

            half4 albedoSample;
            half3 normalTS;
            if (isTop)
            {
            #if defined(_ANTI_TILE)
                albedoSample = SampleAntiTile(TEXTURE2D_ARGS(_TopMap, sampler_TopMap), uv, uvDx, uvDy, region);
            #else
                albedoSample = SAMPLE_TEXTURE2D_GRAD(_TopMap, sampler_TopMap, uv, uvDx, uvDy);
            #endif
            #if defined(_TOP_VARIANT)
                // A variante entra deslocada, para os dois desenhos não coincidirem.
                #if defined(_ANTI_TILE)
                half4 variant = SampleAntiTile(TEXTURE2D_ARGS(_TopMapB, sampler_TopMap), uv + float2(0.37, 0.61), uvDx, uvDy, region);
                #else
                half4 variant = SAMPLE_TEXTURE2D_GRAD(_TopMapB, sampler_TopMap, uv + float2(0.37, 0.61), uvDx, uvDy);
                #endif
                albedoSample = lerp(albedoSample, variant, patch);
            #endif
            #if defined(_ANTI_TILE)
                normalTS = UnpackNormalScale(SampleAntiTile(TEXTURE2D_ARGS(_TopNormal, sampler_TopNormal), uv, uvDx, uvDy, region), _NormalStrength);
            #else
                normalTS = UnpackNormalScale(SAMPLE_TEXTURE2D_GRAD(_TopNormal, sampler_TopNormal, uv, uvDx, uvDy), _NormalStrength);
            #endif
            }
            else
            {
            #if defined(_ANTI_TILE)
                albedoSample = SampleAntiTile(TEXTURE2D_ARGS(_SideMap, sampler_SideMap), uv, uvDx, uvDy, region);
                normalTS = UnpackNormalScale(SampleAntiTile(TEXTURE2D_ARGS(_SideNormal, sampler_SideNormal), uv, uvDx, uvDy, region), _NormalStrength);
            #else
                albedoSample = SAMPLE_TEXTURE2D_GRAD(_SideMap, sampler_SideMap, uv, uvDx, uvDy);
                normalTS = UnpackNormalScale(SAMPLE_TEXTURE2D_GRAD(_SideNormal, sampler_SideNormal, uv, uvDx, uvDy), _NormalStrength);
            #endif
            }

            float3 t = normalize(tangent - n * dot(n, tangent));
            float3 b = normalize(bitangent - n * dot(n, bitangent));

            // Variação larga de brilho, para a repetição da textura não aparecer de longe.
            float2 macroUV = (positionWS.xz + positionWS.y * float2(0.37, 0.53)) / _MacroScale;
            float macro = ValueNoise(macroUV) * 0.65 + ValueNoise(macroUV * 3.1 + 37.1) * 0.35;

            WorldSurface surface;
            surface.albedo = albedoSample.rgb * _BaseColor.rgb * (1.0 + (macro - 0.5) * 2.0 * _MacroVariation);
            surface.albedo *= lerp(half3(1.0, 1.0, 1.0), _PatchTint.rgb, patch);
            surface.normalWS = normalize(normalTS.x * t + normalTS.y * b + normalTS.z * n);
            #if defined(_OBJECT_SPACE)
                // Remove a escala do referencial metrico antes da inversa transposta para mundo.
                surface.normalWS = TransformObjectToWorldNormal(surface.normalWS * objectScale);
            #endif
            return surface;
        }
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag

            #pragma shader_feature_local_fragment _TOP_VARIANT
            #pragma shader_feature_local _ _OBJECT_SPACE
            #pragma shader_feature_local_fragment _ANTI_TILE
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _LIGHT_COOKIES
            #pragma multi_compile _ _LIGHT_LAYERS
            #pragma multi_compile _ _FORWARD_PLUS
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/RenderingLayers.hlsl"
            #pragma multi_compile_fog
            #pragma multi_compile_instancing

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                half fogFactor : TEXCOORD2;
                #if defined(_OBJECT_SPACE)
                    float3 positionOS : TEXCOORD4;
                    float3 normalOS : TEXCOORD5;
                #endif
                #if defined(REQUIRES_VERTEX_SHADOW_COORD_INTERPOLATOR)
                    float4 shadowCoord : TEXCOORD3;
                #endif
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings Vert(Attributes input)
            {
                Varyings output = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, output);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);

                VertexPositionInputs vertexInput = GetVertexPositionInputs(input.positionOS.xyz);
                output.positionCS = vertexInput.positionCS;
                output.positionWS = vertexInput.positionWS;
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.fogFactor = ComputeFogFactor(vertexInput.positionCS.z);
                #if defined(_OBJECT_SPACE)
                    output.positionOS = input.positionOS.xyz;
                    output.normalOS = input.normalOS;
                #endif
                #if defined(REQUIRES_VERTEX_SHADOW_COORD_INTERPOLATOR)
                    output.shadowCoord = GetShadowCoord(vertexInput);
                #endif
                return output;
            }

            void Frag(
                Varyings input,
                out half4 outColor : SV_Target0
            #ifdef _WRITE_RENDERING_LAYERS
                , out float4 outRenderingLayers : SV_Target1
            #endif
            )
            {
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);

                #if defined(_OBJECT_SPACE)
                    WorldSurface surface = SampleWorldSurface(input.positionWS, input.normalWS, input.positionOS, input.normalOS);
                #else
                WorldSurface surface = SampleWorldSurface(input.positionWS, input.normalWS);
                #endif

                InputData inputData = (InputData)0;
                inputData.positionWS = input.positionWS;
                inputData.positionCS = input.positionCS;
                inputData.normalWS = surface.normalWS;
                inputData.viewDirectionWS = GetWorldSpaceNormalizeViewDir(input.positionWS);
                #if defined(REQUIRES_VERTEX_SHADOW_COORD_INTERPOLATOR)
                    inputData.shadowCoord = input.shadowCoord;
                #elif defined(MAIN_LIGHT_CALCULATE_SHADOWS)
                    inputData.shadowCoord = TransformWorldToShadowCoord(input.positionWS);
                #else
                    inputData.shadowCoord = float4(0.0, 0.0, 0.0, 0.0);
                #endif
                inputData.fogCoord = InitializeInputDataFog(float4(input.positionWS, 1.0), input.fogFactor);
                inputData.bakedGI = SampleSH(surface.normalWS);
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);
                inputData.shadowMask = half4(1.0, 1.0, 1.0, 1.0);

                SurfaceData surfaceData = (SurfaceData)0;
                surfaceData.albedo = surface.albedo;
                surfaceData.metallic = _Metallic;
                surfaceData.smoothness = _Smoothness;
                surfaceData.occlusion = 1.0;
                surfaceData.alpha = 1.0;
                surfaceData.normalTS = half3(0.0, 0.0, 1.0);

                half4 color = UniversalFragmentPBR(inputData, surfaceData);
                color.rgb = MixFog(color.rgb, inputData.fogCoord);
                outColor = half4(color.rgb, 1.0);

            #ifdef _WRITE_RENDERING_LAYERS
                uint renderingLayers = GetMeshRenderingLayer();
                outRenderingLayers = float4(EncodeMeshRenderingLayer(renderingLayers), 0.0, 0.0, 0.0);
            #endif
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }

            ZWrite On
            ZTest LEqual
            ColorMask 0

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

            // Preenchidos pelo URP ao desenhar o mapa de sombras.
            float3 _LightDirection;
            float3 _LightPosition;

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                UNITY_SETUP_INSTANCE_ID(input);

                float3 positionWS = TransformObjectToWorld(input.positionOS.xyz);
                float3 normalWS = TransformObjectToWorldNormal(input.normalOS);

            #if _CASTING_PUNCTUAL_LIGHT_SHADOW
                float3 lightDirectionWS = normalize(_LightPosition - positionWS);
            #else
                float3 lightDirectionWS = _LightDirection;
            #endif

                float4 positionCS = TransformWorldToHClip(ApplyShadowBias(positionWS, normalWS, lightDirectionWS));
                output.positionCS = ApplyShadowClamping(positionCS);
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                return 0;
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }

            ZWrite On
            ColorMask R

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing

            struct Attributes
            {
                float4 positionOS : POSITION;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings Vert(Attributes input)
            {
                Varyings output = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                return output;
            }

            half Frag(Varyings input) : SV_Target
            {
                return input.positionCS.z;
            }
            ENDHLSL
        }

        // Normais para o SSAO, já com o relevo da textura.
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }

            ZWrite On

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma shader_feature_local_fragment _ANTI_TILE
            #pragma shader_feature_local _ _OBJECT_SPACE
            #pragma multi_compile_instancing
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/RenderingLayers.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                #if defined(_OBJECT_SPACE)
                    float3 positionOS : TEXCOORD2;
                    float3 normalOS : TEXCOORD3;
                #endif
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings Vert(Attributes input)
            {
                Varyings output = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, output);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);
                output.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                #if defined(_OBJECT_SPACE)
                    output.positionOS = input.positionOS.xyz;
                    output.normalOS = input.normalOS;
                #endif
                return output;
            }

            void Frag(
                Varyings input,
                out half4 outNormalWS : SV_Target0
            #ifdef _WRITE_RENDERING_LAYERS
                , out float4 outRenderingLayers : SV_Target1
            #endif
            )
            {
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);

                #if defined(_OBJECT_SPACE)
                    WorldSurface surface = SampleWorldSurface(input.positionWS, input.normalWS, input.positionOS, input.normalOS);
                #else
                WorldSurface surface = SampleWorldSurface(input.positionWS, input.normalWS);
                #endif
                outNormalWS = half4(NormalizeNormalPerPixel(surface.normalWS), 0.0);

            #ifdef _WRITE_RENDERING_LAYERS
                uint renderingLayers = GetMeshRenderingLayer();
                outRenderingLayers = float4(EncodeMeshRenderingLayer(renderingLayers), 0.0, 0.0, 0.0);
            #endif
            }
            ENDHLSL
        }
    }

    Fallback Off
}
