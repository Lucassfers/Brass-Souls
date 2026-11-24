// Céu estilizado: degradê, sol e nuvens procedurais (sem texturas).
// Serve a todos os climas do jogo; cada clima é um material (dia ensolarado, crepúsculo...).
// A cor do horizonte deve ser a mesma da névoa da cena, para o cenário distante sumir
// no céu sem emenda. A direção do sol vem da luz direcional principal.
Shader "BrassSouls/Environment/Stylized Sky"
{
    Properties
    {
        [Header(Degrade)]
        _ZenithColor ("Zênite", Color) = (0.16, 0.42, 0.86, 1)
        _HorizonColor ("Horizonte (igual à névoa)", Color) = (0.66, 0.80, 0.94, 1)
        _GroundColor ("Abaixo do horizonte", Color) = (0.50, 0.62, 0.74, 1)
        _HorizonFalloff ("Queda do horizonte", Range(0.5, 12)) = 3.5

        [Header(Sol)]
        _SunColor ("Cor do sol", Color) = (1.0, 0.95, 0.82, 1)
        _SunHaloIntensity ("Halo largo: intensidade", Range(0, 4)) = 0.35
        _SunHaloPower ("Halo largo: abertura", Range(1, 64)) = 10
        _SunCoreIntensity ("Núcleo: intensidade", Range(0, 32)) = 8
        _SunCorePower ("Núcleo: tamanho", Range(64, 8192)) = 2400
        _HorizonGlowIntensity ("Faixa quente no horizonte", Range(0, 4)) = 0
        _HorizonGlowHeight ("Faixa quente: altura", Range(0.01, 0.6)) = 0.1
        _HorizonGlowSpread ("Faixa quente: abertura lateral", Range(0.5, 16)) = 3

        [Header(Nuvens)]
        _CloudColorDark ("Cor da nuvem", Color) = (1, 1, 1, 1)
        _CloudShadowColor ("Cor do lado sombreado", Color) = (0.70, 0.78, 0.90, 1)
        _CloudShading ("Volume (sombra própria)", Range(0, 1)) = 0.8
        _CloudShadowReach ("Alcance da sombra própria", Range(0, 0.5)) = 0.12
        _CloudColorLit ("Cor da nuvem acesa pelo sol", Color) = (1, 0.98, 0.92, 1)
        _CloudLitIntensity ("Nuvem acesa: intensidade", Range(0, 4)) = 1.2
        _CloudLitPower ("Nuvem acesa: abertura", Range(1, 32)) = 6
        _CloudScale ("Escala", Float) = 0.6
        _CloudCoverage ("Cobertura", Range(0, 1)) = 0.42
        _CloudSoftness ("Suavidade", Range(0.01, 1)) = 0.1
        _CloudOpacity ("Opacidade", Range(0, 1)) = 1
        _CloudSpeed ("Vento (x, z)", Vector) = (0.006, 0.003, 0, 0)

        [Header(Estrelas)]
        _StarColor ("Cor das estrelas", Color) = (0.85, 0.9, 1, 1)
        _StarIntensity ("Intensidade (0 desliga, para os céus de dia)", Range(0, 8)) = 0
        _StarDensity ("Densidade (celulas por raio)", Range(20, 400)) = 140
        _StarAmount ("Quantidade", Range(0, 1)) = 0.35
        _StarSize ("Tamanho", Range(0.02, 0.45)) = 0.14
        _StarTwinkle ("Cintilar", Range(0, 1)) = 0.5
        _StarHorizonFade ("Somem perto do horizonte", Range(0.5, 20)) = 4
    }

    SubShader
    {
        Tags
        {
            "RenderPipeline" = "UniversalPipeline"
            "Queue" = "Background"
            "RenderType" = "Background"
            "PreviewType" = "Skybox"
        }

        Cull Off
        ZWrite Off

        Pass
        {
            Name "StylizedSky"

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Random.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _ZenithColor;
                half4 _HorizonColor;
                half4 _GroundColor;
                half _HorizonFalloff;
                half4 _SunColor;
                half _SunHaloIntensity;
                half _SunHaloPower;
                half _SunCoreIntensity;
                half _SunCorePower;
                half _HorizonGlowIntensity;
                half _HorizonGlowHeight;
                half _HorizonGlowSpread;
                half4 _CloudColorDark;
                half4 _CloudShadowColor;
                half _CloudShading;
                half _CloudShadowReach;
                half4 _CloudColorLit;
                half _CloudLitIntensity;
                half _CloudLitPower;
                float _CloudScale;
                half _CloudCoverage;
                half _CloudSoftness;
                half _CloudOpacity;
                float4 _CloudSpeed;
                half4 _StarColor;
                half _StarIntensity;
                float _StarDensity;
                half _StarAmount;
                half _StarSize;
                half _StarTwinkle;
                half _StarHorizonFade;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 directionWS : TEXCOORD0;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                // A malha do céu fica centrada na câmera: a posição já é a direção de visão.
                output.directionWS = input.positionOS.xyz;
                return output;
            }

            float2 Hash22(float2 p)
            {
                float3 p3 = frac(float3(p.xyx) * float3(0.1031, 0.1030, 0.0973));
                p3 += dot(p3, p3.yzx + 33.33);
                return frac((p3.xx + p3.yz) * p3.zy) * 2.0 - 1.0;
            }

            // Ruído de gradiente (0..1, média 0,5): não deixa a grade aparecer como o ruído de valor.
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

            float Fbm(float2 p)
            {
                // Cada oitava dobra a frequência e gira a amostra, para as camadas não se alinharem.
                const float2x2 octave = float2x2(1.6, 1.2, -1.2, 1.6);
                float sum = 0.0;
                float amplitude = 0.5;
                for (int i = 0; i < 5; i++)
                {
                    sum += amplitude * GradientNoise(p);
                    p = mul(octave, p) + float2(17.3, 9.1);
                    amplitude *= 0.5;
                }
                return sum / 0.96875;
            }

            float3 Hash33(float3 p)
            {
                p = frac(p * float3(0.1031, 0.1030, 0.0973));
                p += dot(p, p.yxz + 33.33);
                return frac((p.xxy + p.yxx) * p.zyx);
            }

            // Uma camada de estrelas: a direção de visão cai numa grade 3D; cada célula sorteada
            // ganha uma estrela num ponto aleatório perto do centro (longe da borda, para não cortar).
            float StarLayer(float3 dir, float density, float amount, float size, float seed)
            {
                float3 p = dir * density + seed;
                float3 cell = floor(p);
                float3 h = Hash33(cell);
                if (h.x > amount) return 0.0;
                float3 starPos = cell + 0.5 + (Hash33(cell + 17.0) - 0.5) * 0.5;
                float d = length(p - starPos);
                float brightness = lerp(0.35, 1.0, h.y * h.y);
                float twinkle = 1.0 - _StarTwinkle * (0.5 + 0.5 * sin(_Time.y * (1.5 + h.z * 3.0) + h.y * 40.0));
                return smoothstep(size, size * 0.15, d) * brightness * twinkle;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);

                float3 dir = normalize(input.directionWS);
                float3 sunDir = normalize(_MainLightPosition.xyz);
                float up = dir.y;
                float sunDot = saturate(dot(dir, sunDir));

                // Degradê do horizonte ao zênite.
                float height = saturate(1.0 - exp(-max(up, 0.0) * _HorizonFalloff));
                half3 sky = lerp(_HorizonColor.rgb, _ZenithColor.rgb, height);

                // Faixa quente rente ao horizonte, só do lado do sol (fim de tarde).
                float2 dirXZ = normalize(dir.xz + 1e-5);
                float2 sunXZ = normalize(sunDir.xz + 1e-5);
                float towardSun = saturate(dot(dirXZ, sunXZ) * 0.5 + 0.5);
                float band = exp(-abs(up) / _HorizonGlowHeight) * pow(towardSun, _HorizonGlowSpread);
                sky += _SunColor.rgb * (band * _HorizonGlowIntensity);

                // Halo largo em volta do sol.
                sky += _SunColor.rgb * (pow(sunDot, _SunHaloPower) * _SunHaloIntensity);

                // Nuvens: ruído projetado num teto plano, que some junto ao horizonte.
                float cloudFade = saturate(up * 5.0);
                float2 cloudUV = dir.xz / (max(up, 0.0) + 0.18) * _CloudScale + _CloudSpeed.xy * _Time.y;
                float threshold = 0.5 + (0.5 - _CloudCoverage) * 0.6;
                float low = threshold - _CloudSoftness * 0.5;
                float high = threshold + _CloudSoftness * 0.5;
                float body = smoothstep(low, high, Fbm(cloudUV));
                float density = body * cloudFade * _CloudOpacity;

                // Volume falso: se há mais nuvem na direção do sol, este trecho está na sombra.
                float sunward = smoothstep(low, high, Fbm(cloudUV + sunXZ * _CloudShadowReach));
                float shade = smoothstep(0.35, 1.0, sunward) * smoothstep(0.2, 0.9, body) * _CloudShading;
                half3 cloud = lerp(_CloudColorDark.rgb, _CloudShadowColor.rgb, shade);

                // Perto do sol, a parte fina da nuvem acende; o miolo continua na cor de base.
                float lit = pow(sunDot, _CloudLitPower) * (1.0 - density * 0.85);
                cloud = lerp(cloud, _CloudColorLit.rgb * _CloudLitIntensity, saturate(lit));
                sky = lerp(sky, cloud, density);

                // Estrelas (só quando _StarIntensity > 0): atrás das nuvens e somem no horizonte.
                if (_StarIntensity > 0.0)
                {
                    float stars = StarLayer(dir, _StarDensity, _StarAmount, _StarSize, 0.0);
                    stars += StarLayer(dir, _StarDensity * 0.45, _StarAmount * 0.25, _StarSize * 1.25, 51.7) * 1.6;
                    stars *= saturate(up * _StarHorizonFade) * (1.0 - density);
                    sky += _StarColor.rgb * (stars * _StarIntensity);
                }

                // Núcleo do sol, velado pelas nuvens.
                sky += _SunColor.rgb * (pow(sunDot, _SunCorePower) * _SunCoreIntensity * (1.0 - density * 0.85));

                // Abaixo do horizonte.
                sky = lerp(sky, _GroundColor.rgb, saturate(-up * 8.0));

                // Pontilhado: o buffer HDR tem poucos degraus nos tons escuros e, sem isto,
                // o degradê aparece em faixas.
                float dither = InterleavedGradientNoise(input.positionCS.xy, 0) - 0.5;
                sky *= 1.0 + dither * 0.04;

                return half4(sky, 1.0);
            }
            ENDHLSL
        }
    }

    Fallback Off
}
