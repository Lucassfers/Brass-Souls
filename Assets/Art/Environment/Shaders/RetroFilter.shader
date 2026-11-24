// Filtro retrô do design.md: redução de cor com pontilhado ordenado (Bayer 4x4).
// Roda como passe de tela cheia depois do pós-processamento, ainda na resolução interna
// (antes do upscale Point), então o pontilhado tem o tamanho dos pixels grandes da imagem.
// A interface é desenhada depois e não é afetada.
Shader "BrassSouls/PostProcess/Retro Filter"
{
    Properties
    {
        _ColorSteps ("Degraus de cor por canal", Range(8, 256)) = 48
        _DitherStrength ("Força do pontilhado", Range(0, 2)) = 1
    }

    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" }

        ZWrite Off
        ZTest Always
        Cull Off
        Blend Off

        Pass
        {
            Name "RetroFilter"

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/Runtime/Utilities/Blit.hlsl"

            float _ColorSteps;
            float _DitherStrength;

            static const float BAYER_4X4[16] =
            {
                 0.0,  8.0,  2.0, 10.0,
                12.0,  4.0, 14.0,  6.0,
                 3.0, 11.0,  1.0,  9.0,
                15.0,  7.0, 13.0,  5.0
            };

            half4 Frag(Varyings input) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);

                half4 color = SAMPLE_TEXTURE2D_X(_BlitTexture, sampler_PointClamp, input.texcoord);

                // Limiar do pixel na matriz de Bayer, centrado em zero: -0,5 .. 0,5.
                uint2 pixel = uint2(input.positionCS.xy);
                float threshold = (BAYER_4X4[(pixel.x & 3u) + (pixel.y & 3u) * 4u] + 0.5) / 16.0 - 0.5;

                // Quantiza em sRGB, onde os degraus são uniformes para o olho.
                float3 encoded = LinearToSRGB(saturate(color.rgb));
                encoded = floor(encoded * _ColorSteps + 0.5 + threshold * _DitherStrength) / _ColorSteps;
                color.rgb = SRGBToLinear(saturate(encoded));

                return color;
            }
            ENDHLSL
        }
    }

    Fallback Off
}
