// Carimbo de um anel na RT de ondas (WaterRippleSystem.cs). Soma aditiva: anéis sobrepostos passam do corte e formam o rastro.
Shader "Hidden/BrassSouls/Water Ripple Stamp"
{
    Properties
    {
        _MainTex ("Anel", 2D) = "black" {}
    }
    SubShader
    {
        Pass
        {
            Blend One One
            ZWrite Off
            ZTest Always
            Cull Off

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            float4x4 _BrassRippleStampVP; // ortográfica da área, setada pelo C#

            struct Attributes
            {
                float3 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                half alpha : TEXCOORD1;
            };

            Varyings vert(Attributes input)
            {
                Varyings output;
                output.positionCS = mul(_BrassRippleStampVP, float4(input.positionOS, 1.0));
                output.uv = input.uv;
                output.alpha = input.color.a;
                return output;
            }

            half4 frag(Varyings input) : SV_Target
            {
                half v = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, input.uv).r * input.alpha;
                return half4(v, v, v, v);
            }
            ENDHLSL
        }
    }
}
