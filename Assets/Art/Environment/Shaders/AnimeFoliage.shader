Shader "BrassSouls/Environment/Anime Foliage"
{
    Properties
    {
        _BaseColor ("Base da copa", Color) = (0.19, 0.47, 0.23, 1)
        _TopColor ("Topo da copa", Color) = (0.66, 0.82, 0.30, 1)
        _ShadowColor ("Sombra azul esverdeada", Color) = (0.24, 0.48, 0.46, 1)
        _RimColor ("Luz de borda", Color) = (0.80, 0.94, 0.53, 1)
        _CrownBase ("Inicio do gradiente (m)", Float) = 3
        _CrownHeight ("Altura do gradiente (m)", Float) = 4
        _BandSoftness ("Transicao das faixas", Range(0.01, 0.2)) = 0.065
        _ShadowStrength ("Intensidade da sombra recebida", Range(0, 1)) = 0.65
        _RimStrength ("Intensidade da borda", Range(0, 1)) = 0.15
        _WindStrength ("Vento (m por metro de altura)", Range(0, 0.05)) = 0.012
        _WindSpeed ("Velocidade do vento", Range(0, 3)) = 0.85
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" "DisableBatching"="True" }
        Cull Back
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor, _TopColor, _ShadowColor, _RimColor;
            float _CrownBase, _CrownHeight;
            half _BandSoftness, _ShadowStrength, _RimStrength;
            float _WindStrength, _WindSpeed;
        CBUFFER_END
        struct Attributes
        {
            float4 positionOS : POSITION;
            float3 normalOS : NORMAL;
            half4 color : COLOR;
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
            UNITY_VERTEX_INPUT_INSTANCE_ID
            UNITY_VERTEX_OUTPUT_STEREO
        };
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
            #pragma multi_compile_instancing
            #pragma multi_compile_fog
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            half4 Frag(Varyings input) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);
                half3 n = normalize(input.normalWS);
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
                half3 albedo = lerp(_BaseColor.rgb,_TopColor.rgb,smoothstep(0,1,input.tintAO.x));
                half3 toon = lerp(_ShadowColor.rgb,half3(1,1,1),band * shadow);
                // A colored fill keeps the canopy readable in cast shadows.
                half3 illumination = 0.65 + 0.35 * sun.color * sun.distanceAttenuation;
                illumination += max(half3(0,0,0),SampleSH(n)) * 0.18;
                half3 color = albedo * toon * illumination * lerp(0.82,1,saturate(input.tintAO.y));
                half rim = pow(1-saturate(dot(n,GetWorldSpaceNormalizeViewDir(input.positionWS))),3);
                color += _RimColor.rgb * rim * _RimStrength * smoothstep(0.35,0.85,wrap) * shadow;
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
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            float3 _LightDirection;
            float3 _LightPosition;
            float4 ShadowVert(Attributes input) : SV_POSITION
            {
                UNITY_SETUP_INSTANCE_ID(input);
                float3 p = TransformObjectToWorld(WindPosition(input.positionOS.xyz));
                float3 n = TransformObjectToWorldNormal(input.normalOS);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 direction = normalize(_LightPosition-p);
                #else
                    float3 direction = _LightDirection;
                #endif
                return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(p,n,direction)));
            }
            half4 ShadowFrag() : SV_Target { return 0; }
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
            #pragma multi_compile_instancing
            half DepthFrag(Varyings input) : SV_Target { return input.positionCS.z; }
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
            #pragma multi_compile_instancing
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            half4 NormalsFrag(Varyings input) : SV_Target
            {
                half3 n = NormalizeNormalPerPixel(input.normalWS);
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
