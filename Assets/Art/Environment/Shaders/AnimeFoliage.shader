Shader "BrassSouls/Environment/Anime Foliage"
{
    Properties
    {
        _BaseMap ("Textura de folhas", 2D) = "white" {}
        _Cutoff ("Recorte alpha", Range(0, 1)) = 0.5
        [Toggle(_LEAF_CARDS)] _LeafCards ("Folhas por cartao", Float) = 0
        [Toggle(_BARK_MAP)] _BarkMap ("Casca: usar textura e relevo", Float) = 0
        _BumpMap ("Relevo da casca", 2D) = "bump" {}
        _BumpScale ("Força do relevo", Range(0,2)) = 1
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
        _VertexOcclusion ("Oclusao das folhas", Range(0, 1)) = 0.6
        _ReceivedShadowStrength ("Sombra recebida nas folhas", Range(0, 1)) = 0.6
        _BaseColor ("Base da copa", Color) = (0.15, 0.43, 0.28, 1)
        _TopColor ("Topo da copa", Color) = (0.66, 0.82, 0.30, 1)
        _ShadowColor ("Sombra azul esverdeada", Color) = (0.12, 0.48, 0.43, 1)
        _RimColor ("Luz de borda do ceu", Color) = (0.67, 0.85, 1, 1)
        _SubsurfaceColor ("Translucidez contra o sol", Color) = (0.78, 0.94, 0.32, 1)
        _CrownBase ("Inicio do gradiente (m)", Float) = 3
        _CrownHeight ("Altura do gradiente (m)", Float) = 2.25
        _BandSoftness ("Transicao das faixas", Range(0.01, 0.2)) = 0.09
        _ShadowStrength ("Intensidade da sombra recebida", Range(0, 1)) = 0.75
        _RimStrength ("Intensidade da borda", Range(0, 1)) = 0.12
        _SubsurfaceStrength ("Intensidade da translucidez", Range(0, 1)) = 0.28
        _SubsurfacePower ("Foco da translucidez", Range(1, 8)) = 4
        _PointLightStrength ("Luz de lampiões", Range(0, 3)) = 1
        _WindStrength ("Vento (m por metro de altura)", Range(0, 0.05)) = 0.012
        _WindSpeed ("Velocidade do vento", Range(0, 3)) = 0.85
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" "DisableBatching"="True" }
        Cull [_Cull]
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        TEXTURE2D(_BaseMap);
        SAMPLER(sampler_BaseMap);
        #if defined(_BARK_MAP) && !defined(_LEAF_CARDS)
            TEXTURE2D(_BumpMap);
            SAMPLER(sampler_BumpMap);
        #endif
        CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST;
            half _Cutoff, _LeafCards, _Cull, _VertexOcclusion, _ReceivedShadowStrength;
            half4 _BaseColor, _TopColor, _ShadowColor, _RimColor, _SubsurfaceColor;
            float _CrownBase, _CrownHeight;
            half _BandSoftness, _ShadowStrength, _RimStrength;
            half _SubsurfaceStrength, _SubsurfacePower;
            half _PointLightStrength;
            float _WindStrength, _WindSpeed;
            float4 _BumpMap_ST;
            half _BarkMap, _BumpScale;
        CBUFFER_END
        float _BrassFoliageNight;
        struct Attributes
        {
            float4 positionOS : POSITION;
            float3 normalOS : NORMAL;
            #if defined(_BARK_MAP) && !defined(_LEAF_CARDS)
                float4 tangentOS : TANGENT;
            #endif
            half4 color : COLOR;
            float2 uv : TEXCOORD0;
            UNITY_VERTEX_INPUT_INSTANCE_ID
        };
        struct Varyings
        {
            float4 positionCS : SV_POSITION;
            float3 positionWS : TEXCOORD0;
            half3 normalWS : TEXCOORD1;
            half fogFactor : TEXCOORD2;
            half2 tintAO : TEXCOORD3;
            float4 shadowCoord : TEXCOORD4;
            float2 uv : TEXCOORD5;
            #if defined(_BARK_MAP) && !defined(_LEAF_CARDS)
                half4 tangentWS : TEXCOORD6;
                float2 bumpUV : TEXCOORD7;
            #endif
            UNITY_VERTEX_INPUT_INSTANCE_ID
            UNITY_VERTEX_OUTPUT_STEREO
        };
        half4 LeafTexture(float2 uv)
        {
            #if defined(_LEAF_CARDS)
                half4 texel = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv);
                clip(texel.a - _Cutoff);
                return texel;
            #else
                return half4(1,1,1,1);
            #endif
        }
        #if defined(_BARK_MAP) && !defined(_LEAF_CARDS)
            half3 BarkNormal(Varyings input, half3 n)
            {
                half3 normalTS = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, input.bumpUV), _BumpScale);
                half3 tangent = normalize(input.tangentWS.xyz - n * dot(n, input.tangentWS.xyz));
                half3 bitangent = cross(n, tangent) * input.tangentWS.w;
                return normalize(normalTS.x * tangent + normalTS.y * bitangent + normalTS.z * n);
            }
        #endif
        // All four passes share exactly the same displacement. Roots stay fixed.
        float3 WindPosition(float3 p)
        {
            float3 origin = TransformObjectToWorld(float3(0,0,0));
            float phase = dot(origin.xz, float2(0.13,0.17)) + _Time.y * _WindSpeed;
            float sway = sin(phase + p.y * 0.24) + 0.3 * sin(phase * 1.73 + p.x * 0.4);
            p.xz += float2(1,0.45) * sway * _WindStrength * max(0,p.y);
            return p;
        }
        Varyings Vert(Attributes input)
        {
            Varyings output = (Varyings)0;
            UNITY_SETUP_INSTANCE_ID(input);
            UNITY_TRANSFER_INSTANCE_ID(input, output);
            UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);
            VertexPositionInputs v = GetVertexPositionInputs(WindPosition(input.positionOS.xyz));
            output.positionCS = v.positionCS;
            output.positionWS = v.positionWS;
            output.normalWS = TransformObjectToWorldNormal(input.normalOS);
            output.fogFactor = ComputeFogFactor(v.positionCS.z);
            output.tintAO = half2(saturate((input.positionOS.y - _CrownBase) / max(_CrownHeight,0.01)),input.color.r);
            output.shadowCoord = GetShadowCoord(v);
            output.uv = TRANSFORM_TEX(input.uv, _BaseMap);
            #if defined(_BARK_MAP) && !defined(_LEAF_CARDS)
                output.tangentWS = half4(TransformObjectToWorldDir(input.tangentOS.xyz), input.tangentOS.w * GetOddNegativeScale());
                output.bumpUV = TRANSFORM_TEX(input.uv, _BumpMap);
            #endif
            return output;
        }
        ENDHLSL
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma shader_feature_local _ _LEAF_CARDS
            #pragma shader_feature_local _ _BARK_MAP
            #pragma multi_compile_instancing
            #pragma multi_compile_fog
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _FORWARD_PLUS
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            half4 Frag(Varyings input) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);
                half4 leafTexel = LeafTexture(input.uv);
                half3 n = normalize(input.normalWS);
                #if defined(_BARK_MAP) && !defined(_LEAF_CARDS)
                    n = BarkNormal(input, n);
                #endif
                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    float4 sc = input.shadowCoord;
                #else
                    float4 sc = TransformWorldToShadowCoord(input.positionWS);
                #endif
                Light sun = GetMainLight(sc);
                half wrap = saturate(dot(n,sun.direction) * 0.5 + 0.5);
                half band = 0.5 * smoothstep(0.38-_BandSoftness,0.38+_BandSoftness,wrap)
                          + 0.5 * smoothstep(0.72-_BandSoftness,0.72+_BandSoftness,wrap);
                half shadow = lerp(1.0, smoothstep(0.0,1.0,sun.shadowAttenuation), _ShadowStrength);
                #if defined(_LEAF_CARDS)
                    shadow = lerp(1.0, smoothstep(0.0,1.0,sun.shadowAttenuation), _ReceivedShadowStrength);
                #endif
                half crownGradient = smoothstep(0,1,input.tintAO.x);
                half3 albedo = lerp(_BaseColor.rgb,_TopColor.rgb,crownGradient);
                albedo *= leafTexel.rgb;
                #if defined(_BARK_MAP) && !defined(_LEAF_CARDS)
                    albedo *= SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, input.uv).rgb;
                #endif
                // Mix a cool pigment into shade instead of multiplying green down to black.
                half3 coolShade = _ShadowColor.rgb * lerp(0.45,0.85,crownGradient);
                half3 shadeAlbedo = lerp(albedo * _ShadowColor.rgb,coolShade,0.55);
                half3 toon = lerp(shadeAlbedo,albedo,band * shadow);
                // Broad ambient fill preserves the three soft bands in cast shadows.
                half3 illumination = 0.65 * (1 - 0.85 * _BrassFoliageNight) + 0.35 * sun.color * sun.distanceAttenuation;
                illumination += max(half3(0,0,0),SampleSH(n)) * 0.18;
                half3 color = toon * illumination;
                #if !defined(_LEAF_CARDS)
                    color *= lerp(0.82,1,saturate(input.tintAO.y));
                #endif
                half3 viewDir = GetWorldSpaceNormalizeViewDir(input.positionWS);
                half rim = pow(1-saturate(dot(n,viewDir)),3);
                half skyExposure = smoothstep(-0.35,0.8,n.y);
                half3 skyFill = saturate(SampleSH(half3(0,1,0)) + half3(0.25,0.25,0.25) * (1 - 0.85 * _BrassFoliageNight));
                color += _RimColor.rgb * skyFill * rim * _RimStrength * skyExposure;
                // Transmission is strongest at thin edges viewed towards the sun.
                half backlight = pow(saturate(dot(viewDir,-sun.direction)),_SubsurfacePower);
                half thinEdge = rim * smoothstep(-0.5,0.4,dot(-n,sun.direction));
                color += _SubsurfaceColor.rgb * sun.color * _SubsurfaceStrength * backlight
                    * thinEdge * sun.shadowAttenuation * sun.distanceAttenuation;
                #if defined(_LEAF_CARDS)
                    color *= lerp(1.0,saturate(input.tintAO.y),_VertexOcclusion);
                #endif
                #if defined(_ADDITIONAL_LIGHTS)
                    // Additional light receives the same vertex occlusion as the foliage.
                    #if defined(_LEAF_CARDS)
                        albedo *= lerp(1.0,saturate(input.tintAO.y),_VertexOcclusion);
                    #else
                        albedo *= lerp(0.82,1,saturate(input.tintAO.y));
                    #endif
                    InputData inputData = (InputData)0;
                    inputData.positionWS = input.positionWS;
                    inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);

                    uint lightCount = GetAdditionalLightsCount();
                    LIGHT_LOOP_BEGIN(lightCount)
                        Light light = GetAdditionalLight(lightIndex, input.positionWS);
                        half wrapL = saturate(dot(n, light.direction) * 0.5 + 0.5);
                        color += albedo * light.color * light.distanceAttenuation * wrapL * _PointLightStrength;
                    LIGHT_LOOP_END
                #endif
                return half4(MixFog(color,input.fogFactor),1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex ShadowVert
            #pragma fragment ShadowFrag
            #pragma shader_feature_local _ _LEAF_CARDS
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            float3 _LightDirection;
            float3 _LightPosition;
            Varyings ShadowVert(Attributes input)
            {
                Varyings output = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, output);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);
                float3 p = TransformObjectToWorld(WindPosition(input.positionOS.xyz));
                float3 n = TransformObjectToWorldNormal(input.normalOS);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 direction = normalize(_LightPosition-p);
                #else
                    float3 direction = _LightDirection;
                #endif
                output.positionCS = ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(p,n,direction)));
                output.uv = TRANSFORM_TEX(input.uv, _BaseMap);
                return output;
            }
            half4 ShadowFrag(Varyings input) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(input);
                LeafTexture(input.uv);
                return 0;
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment DepthFrag
            #pragma shader_feature_local _ _LEAF_CARDS
            #pragma multi_compile_instancing
            half DepthFrag(Varyings input) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(input);
                LeafTexture(input.uv);
                return input.positionCS.z;
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            ZWrite On
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment NormalsFrag
            #pragma shader_feature_local _ _LEAF_CARDS
            #pragma shader_feature_local _ _BARK_MAP
            #pragma multi_compile_instancing
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            half4 NormalsFrag(Varyings input) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);
                LeafTexture(input.uv);
                half3 n = NormalizeNormalPerPixel(input.normalWS);
                #if defined(_BARK_MAP) && !defined(_LEAF_CARDS)
                    n = BarkNormal(input, n);
                #endif
                #if defined(_GBUFFER_NORMALS_OCT)
                    float2 oct = PackNormalOctQuadEncode(n);
                    return half4(PackFloat2To888(saturate(oct * 0.5 + 0.5)),0);
                #else
                    return half4(n,0);
                #endif
            }
            ENDHLSL
        }
    }
    Fallback Off
}
