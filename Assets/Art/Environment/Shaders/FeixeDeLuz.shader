// Feixe de luz aditivo para cilindros/cones sem tampa (ex.: feixe de éter da Cidadela).
// Requer normais lisas e UV.y = 0 na base e 1 no topo. Borda some por fresnel; topo some por altura.
Shader "BrassSouls/Environment/Feixe de Luz"
{
    Properties
    {
        [HDR] _Color ("Cor do brilho", Color) = (0.3, 0.75, 1.6, 1)
        [HDR] _CoreColor ("Cor do miolo", Color) = (1.2, 1.8, 2.4, 1)
        _EdgePower ("Suavidade da borda", Range(0.5, 8)) = 2.5
        _CorePower ("Finura do miolo", Range(2, 64)) = 14
        _BaseFade ("Fade da base (0-1)", Range(0.001, 0.3)) = 0.04
        _TopFade ("Queda com a altura", Range(0.2, 6)) = 1.6
        _Flow ("Pulso subindo", Range(0, 1)) = 0.2
        _FlowScale ("Faixas do pulso", Float) = 5
        _FlowSpeed ("Velocidade do pulso", Float) = 0.12
        _FogAmount ("Influência da névoa", Range(0, 1)) = 0.5
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" "IgnoreProjector" = "True" }

        Pass
        {
            Name "Feixe"
            Blend One One
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #pragma multi_compile_instancing

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Color;
                half4 _CoreColor;
                half _EdgePower;
                half _CorePower;
                half _BaseFade;
                half _TopFade;
                half _Flow;
                half _FlowScale;
                half _FlowSpeed;
                half _FogAmount;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float2 uv : TEXCOORD2;
                float fogFactor : TEXCOORD3;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                o.uv = v.uv;
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float3 viewDir = normalize(GetWorldSpaceViewDir(i.positionWS));
                // abs: com Cull Off a face de trás também soma, dando volume no centro
                half ndv = abs(dot(normalize(i.normalWS), viewDir));
                half glow = pow(ndv, _EdgePower);
                half core = pow(ndv, _CorePower);

                half v = saturate(i.uv.y);
                half height = smoothstep(0, _BaseFade, v) * pow(1 - v, _TopFade);
                half flow = 1 + _Flow * sin((v * _FlowScale - _Time.y * _FlowSpeed) * TWO_PI);

                half3 col = (_Color.rgb * glow + _CoreColor.rgb * core) * height * flow;
                #if defined(FOG_LINEAR) || defined(FOG_EXP) || defined(FOG_EXP2)
                    // aditivo: névoa só escurece; parcial porque a luz espalhada na névoa é o que torna o feixe visível
                    col *= lerp(1, ComputeFogIntensity(i.fogFactor), _FogAmount);
                #endif
                return half4(col, 1);
            }
            ENDHLSL
        }
    }
}
