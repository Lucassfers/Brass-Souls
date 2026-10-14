// Fog Wall — barreira de névoa mágica (somente visual).
// Cada camada é um Quad; várias camadas empilhadas em profundidade formam o volume.
// O ruído é procedural (sem texturas) e a variação entre camadas vem da posição do objeto.
Shader "BrassSouls/VFX/FogWall"
{
    Properties
    {
        [Header(Cores)]
        _ColorLight ("Cor Clara", Color) = (0.86, 0.87, 0.88, 1)
        _ColorShadow ("Cor Sombra", Color) = (0.40, 0.43, 0.48, 1)
        _ColorTint ("Tom Frio (áreas finas)", Color) = (0.62, 0.72, 0.88, 1)
        _TintAmount ("Quantidade do Tom Frio", Range(0, 1)) = 0.35
        [HDR] _GlowColor ("Brilho Ether", Color) = (0.80, 0.88, 1.0, 1)
        _GlowStrength ("Força do Brilho", Range(0, 2)) = 0.35
        _Brightness ("Brilho Geral", Range(0, 3)) = 1.0

        [Header(Densidade)]
        _Opacity ("Opacidade Máxima", Range(0, 1)) = 0.8
        _Density ("Densidade", Range(0, 4)) = 1.6
        _BaseFill ("Preenchimento Base", Range(0, 1)) = 0.3
        _GroundDensity ("Densidade Junto ao Chão", Range(0, 1)) = 0.35
        _GroundHeight ("Altura da Névoa no Chão (m)", Float) = 0.5

        [Header(Movimento)]
        _NoiseScale ("Escala do Ruído", Float) = 0.9
        _FlowSpeed ("Velocidade de Subida", Float) = 0.12
        _SwirlSpeed ("Velocidade do Redemoinho", Float) = 0.22
        _WarpStrength ("Distorção", Range(0, 3)) = 1.1
        _StreakStrength ("Faixas Verticais", Range(0, 1)) = 0.35
        _LayerSeed ("Seed da Camada", Float) = 0

        [Header(Bordas)]
        _EdgeSoftness ("Largura da Borda Lateral (m)", Float) = 0.7
        _TopSoftness ("Largura da Borda Superior (m)", Float) = 0.6
        _BottomSoftness ("Largura da Borda Inferior (m)", Float) = 0.08
        _EdgeNoise ("Irregularidade da Borda", Range(0, 1.5)) = 0.9

        [Header(Fades)]
        _DepthFade ("Fade de Intersecção (m)", Float) = 0.5
        _GrazingFade ("Fade em Ângulo Rasante", Range(0, 1)) = 0.75
        _NearFadeStart ("Fade Perto da Câmera - Início (m)", Float) = 0.3
        _NearFadeRange ("Fade Perto da Câmera - Faixa (m)", Float) = 1.2
    }

    SubShader
    {
        Tags
        {
            "RenderPipeline" = "UniversalPipeline"
            "RenderType" = "Transparent"
            "Queue" = "Transparent"
            "IgnoreProjector" = "True"
        }

        Pass
        {
            Name "FogWall"
            Tags { "LightMode" = "UniversalForward" }

            // Pré-multiplicado: permite somar o brilho sem "apagar" a névoa.
            Blend One OneMinusSrcAlpha
            ZWrite Off
            ZTest LEqual
            Cull Off

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile_instancing

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _ColorLight;
                half4 _ColorShadow;
                half4 _ColorTint;
                half _TintAmount;
                half4 _GlowColor;
                half _GlowStrength;
                half _Brightness;
                half _Opacity;
                half _Density;
                half _BaseFill;
                half _GroundDensity;
                float _GroundHeight;
                float _NoiseScale;
                float _FlowSpeed;
                float _SwirlSpeed;
                float _WarpStrength;
                half _StreakStrength;
                float _LayerSeed;
                float _EdgeSoftness;
                float _TopSoftness;
                float _BottomSoftness;
                half _EdgeNoise;
                float _DepthFade;
                half _GrazingFade;
                float _NearFadeStart;
                float _NearFadeRange;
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
                float2 uv : TEXCOORD0;
                float3 positionWS : TEXCOORD1;
                float3 normalWS : TEXCOORD2;
                float4 sizeSeed : TEXCOORD3; // xy = tamanho do quad em metros, z = seed
                float fogFactor : TEXCOORD4;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            // Hash sem seno (Dave Hoskins) — estável para coordenadas moderadas.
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

            // Matriz rotacionada entre oitavas para evitar padrões alinhados à grade.
            static const float2x2 kOctaveRot = float2x2(1.6, 1.2, -1.2, 1.6);

            float Fbm3(float2 p)
            {
                float v = 0.5 * ValueNoise(p); p = mul(kOctaveRot, p) + 17.13;
                v += 0.25 * ValueNoise(p);     p = mul(kOctaveRot, p) + 17.13;
                v += 0.125 * ValueNoise(p);
                return v / 0.875;
            }

            float Fbm4(float2 p)
            {
                float v = 0.5 * ValueNoise(p); p = mul(kOctaveRot, p) + 17.13;
                v += 0.25 * ValueNoise(p);     p = mul(kOctaveRot, p) + 17.13;
                v += 0.125 * ValueNoise(p);    p = mul(kOctaveRot, p) + 17.13;
                v += 0.0625 * ValueNoise(p);
                return v / 0.9375;
            }

            Varyings vert(Attributes input)
            {
                Varyings output = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);

                VertexPositionInputs posInputs = GetVertexPositionInputs(input.positionOS.xyz);
                output.positionCS = posInputs.positionCS;
                output.positionWS = posInputs.positionWS;
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.uv = input.uv;

                // Tamanho real em metros (o quad herda a escala do objeto Fog Wall).
                float4x4 m = GetObjectToWorldMatrix();
                float sizeX = length(float3(m._m00, m._m10, m._m20));
                float sizeY = length(float3(m._m01, m._m11, m._m21));
                float3 originWS = float3(m._m03, m._m13, m._m23);
                // Seed diferente por camada a partir da posição: sem scripts, compatível com SRP Batcher.
                float seed = dot(originWS, float3(7.31, 3.17, 11.73)) + _LayerSeed;
                output.sizeSeed = float4(sizeX, sizeY, frac(seed * 0.1) * 37.0, 0);

                output.fogFactor = ComputeFogFactor(posInputs.positionCS.z);
                return output;
            }

            half4 frag(Varyings input, bool isFrontFace : SV_IsFrontFace) : SV_Target
            {
                float2 size = input.sizeSeed.xy;
                float seed = input.sizeSeed.z;
                float t = _Time.y;

                // Coordenadas em metros, centradas no quad, para ruído isotrópico.
                float2 posM = (input.uv - 0.5) * size;
                float2 p = posM * _NoiseScale + seed;

                // --- Domain warping: dois campos de ruído deformam o campo principal ---
                float2 q = float2(
                    Fbm3(p * 0.8 + float2(0.0, -t * _FlowSpeed * 0.6)),
                    Fbm3(p * 0.8 + float2(5.2, 1.3) + float2(t * _SwirlSpeed * 0.35, -t * _FlowSpeed * 0.45)));

                // Redemoinho: o vetor de distorção gira lentamente, variando por região.
                float angle = t * _SwirlSpeed + q.x * 6.2831;
                float2 swirl = float2(cos(angle), sin(angle));

                float2 r = p + _WarpStrength * (q - 0.5) * 2.0 + swirl * (_WarpStrength * 0.22)
                         + float2(0.0, -t * _FlowSpeed);

                float body = Fbm4(r);
                float detail = Fbm3(r * 2.4 + float2(q.y * 1.5, -t * _FlowSpeed * 2.2));

                // Faixas verticais suaves subindo (sensação de "cortina" de névoa).
                float streak = ValueNoise(float2(p.x * 2.6 + q.y * 2.0, p.y * 0.3 - t * _FlowSpeed * 1.8));

                float density = body * 0.72 + detail * 0.28;
                density = lerp(density, density * (0.55 + 0.9 * streak), _StreakStrength);
                float shaped = saturate((density - 0.3) * _Density * 1.6);

                // --- Bordas irregulares e difusas (em metros) ---
                float edgeN = (Fbm3(p * 1.4 + float2(t * 0.04, -t * _FlowSpeed * 1.3)) - 0.5) * 2.0 * _EdgeNoise;
                float2 uvDist = input.uv * size;
                float2 uvDistInv = (1.0 - input.uv) * size;
                float side = min(uvDist.x, uvDistInv.x);
                float edgeSide = smoothstep(0.0, _EdgeSoftness, side + edgeN * _EdgeSoftness * 0.6);
                float edgeTop = smoothstep(0.0, _TopSoftness, uvDistInv.y + edgeN * _TopSoftness * 0.8 - (1.0 - shaped) * _TopSoftness * 0.4);
                float edgeBottom = smoothstep(0.0, _BottomSoftness, uvDist.y);
                float edge = edgeSide * edgeTop * edgeBottom;

                // --- Fades: interseção com a cena, ângulo rasante e proximidade da câmera ---
                float2 screenUV = input.positionCS.xy / _ScaledScreenParams.xy;
                float sceneEye = LinearEyeDepth(SampleSceneDepth(screenUV), _ZBufferParams);
                float fragEye = LinearEyeDepth(input.positionCS.z, _ZBufferParams);
                float depthFade = saturate((sceneEye - fragEye) / max(_DepthFade, 1e-3));

                float3 viewDirWS = normalize(GetWorldSpaceViewDir(input.positionWS));
                float ndv = abs(dot(normalize(input.normalWS), viewDirWS));
                float grazing = lerp(1.0, smoothstep(0.05, 0.55, ndv), _GrazingFade);

                float nearFade = saturate((fragEye - _NearFadeStart) / max(_NearFadeRange, 1e-3));

                // Névoa mais densa junto ao chão, com topo ondulado pelo ruído.
                float ground = 1.0 - smoothstep(0.0, max(_GroundHeight, 1e-3), uvDist.y - (body - 0.5) * _GroundHeight);
                float coverage = _BaseFill + (1.0 - _BaseFill) * shaped;
                coverage = saturate(coverage + ground * _GroundDensity * (0.5 + body));
                float alpha = saturate(coverage * edge * _Opacity * depthFade * grazing * nearFade);

                // --- Cor: sombra -> branco sujo, tom frio nas regiões mais finas ---
                half3 col = lerp(_ColorShadow.rgb, _ColorLight.rgb, saturate(body * 1.25 + detail * 0.35 - 0.2));
                col = lerp(col, col * _ColorTint.rgb * 1.25, _TintAmount * (1.0 - shaped));
                col *= _Brightness;

                // Brilho Ether: concentrado nos picos do redemoinho, pulsando de leve.
                float centerMask = saturate(1.0 - abs(posM.x) / (size.x * 0.5)) * saturate(1.0 - abs(posM.y) / (size.y * 0.6));
                float pulse = 0.85 + 0.15 * sin(t * 0.7 + seed);
                half3 glow = _GlowColor.rgb * _GlowStrength * shaped * shaped * (0.35 + 0.65 * centerMask) * pulse;

                half3 rgb = col * alpha + glow * edge * depthFade * grazing * nearFade;
                // Neblina da cena em modo pré-multiplicado (cor da neblina ponderada pelo alpha).
                rgb = MixFogColor(rgb, unity_FogColor.rgb * alpha, input.fogFactor);

                return half4(rgb, alpha);
            }
            ENDHLSL
        }
    }

    FallBack Off
}
