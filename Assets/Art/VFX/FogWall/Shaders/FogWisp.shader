// Fog Wisp — partículas suaves que complementam a Fog Wall.
// Ruído procedural por partícula (StableRandom.x em TEXCOORD0.z) e soft particles via depth texture.
Shader "BrassSouls/VFX/FogWisp"
{
    Properties
    {
        _Color ("Cor", Color) = (0.82, 0.85, 0.9, 1)
        [HDR] _GlowColor ("Brilho", Color) = (0.7, 0.8, 1.0, 1)
        _GlowStrength ("Força do Brilho", Range(0, 2)) = 0.15
        _Opacity ("Opacidade", Range(0, 1)) = 0.35
        _Falloff ("Suavidade Radial", Range(0.5, 6)) = 1.6
        _NoiseScale ("Escala do Ruído", Float) = 2.2
        _NoiseAmount ("Quantidade de Ruído", Range(0, 1)) = 0.75
        _NoiseSpeed ("Velocidade do Ruído", Float) = 0.15
        _SoftDistance ("Soft Particles (m)", Float) = 0.6
        _NearFadeStart ("Fade Perto da Câmera - Início (m)", Float) = 0.4
        _NearFadeRange ("Fade Perto da Câmera - Faixa (m)", Float) = 1.0
    }

    SubShader
    {
        Tags
        {
            "RenderPipeline" = "UniversalPipeline"
            "RenderType" = "Transparent"
            "Queue" = "Transparent"
            "IgnoreProjector" = "True"
            "PreviewType" = "Plane"
        }

        Pass
        {
            Name "FogWisp"
            Tags { "LightMode" = "UniversalForward" }

            Blend One OneMinusSrcAlpha
            ZWrite Off
            ZTest LEqual
            Cull Off

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Color;
                half4 _GlowColor;
                half _GlowStrength;
                half _Opacity;
                half _Falloff;
                float _NoiseScale;
                half _NoiseAmount;
                float _NoiseSpeed;
                float _SoftDistance;
                float _NearFadeStart;
                float _NearFadeRange;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                half4 color : COLOR;
                float3 uvRandom : TEXCOORD0; // xy = UV, z = StableRandom.x
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                half4 color : COLOR;
                float3 uvRandom : TEXCOORD0;
                float fogFactor : TEXCOORD1;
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
                float b = Hash21(i + float2(1, 0));
                float c = Hash21(i + float2(0, 1));
                float d = Hash21(i + float2(1, 1));
                return lerp(lerp(a, b, u.x), lerp(c, d, u.x), u.y);
            }

            float Fbm3(float2 p)
            {
                float v = 0.5 * ValueNoise(p); p = p * 2.03 + 17.13;
                v += 0.25 * ValueNoise(p);     p = p * 2.01 + 17.13;
                v += 0.125 * ValueNoise(p);
                return v / 0.875;
            }

            Varyings vert(Attributes input)
            {
                Varyings output;
                VertexPositionInputs posInputs = GetVertexPositionInputs(input.positionOS.xyz);
                output.positionCS = posInputs.positionCS;
                output.color = input.color;
                output.uvRandom = input.uvRandom;
                output.fogFactor = ComputeFogFactor(posInputs.positionCS.z);
                return output;
            }

            half4 frag(Varyings input) : SV_Target
            {
                float2 uv = input.uvRandom.xy;
                float rnd = input.uvRandom.z * 91.7;
                float t = _Time.y * _NoiseSpeed;

                // Máscara radial deformada pelo ruído: forma irregular, nunca um círculo.
                float2 c = uv - 0.5;
                float n = Fbm3(uv * _NoiseScale + float2(rnd, rnd * 0.37) + float2(t * 0.4, -t));
                float warp = Fbm3(uv * _NoiseScale * 0.6 + float2(-t * 0.3, rnd));
                float radial = saturate(1.0 - length(c + (float2(n, warp) - 0.5) * 0.35) * 2.0);
                radial = pow(radial, _Falloff);

                float shape = radial * lerp(1.0, saturate(n * 1.6 - 0.2), _NoiseAmount);

                float2 screenUV = input.positionCS.xy / _ScaledScreenParams.xy;
                float sceneEye = LinearEyeDepth(SampleSceneDepth(screenUV), _ZBufferParams);
                float fragEye = LinearEyeDepth(input.positionCS.z, _ZBufferParams);
                float soft = saturate((sceneEye - fragEye) / max(_SoftDistance, 1e-3));
                float nearFade = saturate((fragEye - _NearFadeStart) / max(_NearFadeRange, 1e-3));

                float alpha = saturate(shape * _Opacity * input.color.a * soft * nearFade);
                half3 rgb = _Color.rgb * input.color.rgb * alpha
                          + _GlowColor.rgb * _GlowStrength * shape * shape * input.color.a * soft * nearFade;

                rgb = MixFogColor(rgb, unity_FogColor.rgb * alpha, input.fogFactor);
                return half4(rgb, alpha);
            }
            ENDHLSL
        }
    }

    FallBack Off
}
