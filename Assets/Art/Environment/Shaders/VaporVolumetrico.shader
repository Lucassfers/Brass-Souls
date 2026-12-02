Shader "BrassSouls/Environment/Vapor Volumetrico"
{
    Properties
    {
        [Header(Raymarch)]
        _StepCount ("Passos", Range(8,96)) = 40
        _MinSteps ("Passos minimos", Range(4,64)) = 14
        _FullQualityDistance ("Distancia de qualidade total (metros)", Float) = 5
        _NearFadeStart ("Inicio do fade proximo (metros)", Float) = 0.6
        _NearFadeEnd ("Fim do fade proximo (metros)", Float) = 1.8
        _StepJitter ("Jitter", Range(0,1)) = 0.6
        _Density ("Densidade", Float) = 18
        [Header(Forma)]
        _RadiusBottom ("Raio da base", Float) = 0.06
        _RadiusTop ("Raio do topo", Float) = 0.42
        _SpreadPower ("Abertura", Float) = 0.7
        _CoreStrength ("Forca do nucleo", Float) = 1.1
        _Lean ("Vento XZ", Vector) = (0.08,0.03,0,0)
        _Wobble ("Serpenteio", Float) = 0.03
        _TopFade ("Inicio da dissipacao", Range(0,1)) = 0.6
        _TopThin ("Densidade no topo", Range(0,1)) = 0.35
        [Header(Subida)]
        _Sway ("Balanco lateral", Float) = 0.2
        _SwayFreq ("Frequencia do balanco", Float) = 0.8
        _SwaySpeed ("Velocidade do balanco", Float) = 0.3
        _TopFadePower ("Curva da dissipacao", Float) = 2.2
        _HeightErode ("Erosao pela altura", Float) = 0.8
        _HeightErodeStart ("Inicio da erosao", Range(0,1)) = 0.15
        [Header(Chapeu)]
        _CapZoneDensity ("Densidade no chapeu", Range(0,1)) = 0.12
        _CapZoneErode ("Erosao no chapeu", Range(0,1)) = 0.3
        _MouthRadius ("Raio da boca (metros)", Float) = 0.07
        _RingRadius ("Raio do anel (metros)", Float) = 0.17
        _CapBrimHeight ("Altura da aba (metros)", Float) = 0.055
        _CapTipHeight ("Altura da ponta (metros)", Float) = 0.135
        _CapRadius ("Raio do chapeu (metros)", Float) = 0.145
        _RingMergeStart ("Inicio da convergencia (metros)", Float) = 0.12
        _RingMergeEnd ("Fim da convergencia (metros)", Float) = 0.42
        [Header(Puffs)]
        _PuffTex ("Puffs 3D", 3D) = "black" {}
        _PuffScale ("Escala dos puffs", Float) = 3.2
        _RiseSpeed ("Velocidade de subida", Float) = 0.55
        _DetailWeight ("Detalhe fino", Range(0,1)) = 0.35
        _NoiseAmount ("Forca do ruido", Float) = 0.9
        _DistortTex ("Distorcao", 2D) = "gray" {}
        _DistortScale ("Escala da distorcao", Float) = 0.35
        _Distort ("Forca da distorcao", Float) = 0.6
        [Header(Corte)]
        _Cutoff ("Corte", Float) = 0.42
        _Softness ("Suavidade da borda", Range(0,1)) = 0.06
        [Header(Cor)]
        _LitColor ("Tom iluminado", Color) = (0.97,0.98,1,1)
        _MidColor ("Tom intermediario", Color) = (0.82,0.88,0.97,1)
        _ShadowColor ("Tom sombreado", Color) = (0.58,0.66,0.8,1)
        [HDR] _GlowColor ("Brilho do Eter", Color) = (0.108,0.54,0.57,1)
        _GlowFalloff ("Decaimento do brilho", Float) = 6
        [Header(Luz)]
        _ShadowDistance ("Distancia da sombra (metros)", Float) = 0.08
        _ShadowStrength ("Forca da sombra", Float) = 6
        _ShadowLodStart ("Sombra: inicio do corte (metros)", Float) = 2.5
        _ShadowLodEnd ("Sombra: qualidade total (metros)", Float) = 4
        _ShadowFallbackLit ("Sombra: luz quando cortada", Range(0,1)) = 0.75
        _ToonThreshold ("Limiar do tom intermediario", Range(0,1)) = 0.28
        _ToonThreshold2 ("Limiar do tom iluminado", Range(0,1)) = 0.62
        _ToonSoftness ("Transicao dos tons", Range(0,0.5)) = 0.04
        [Header(Cavidades dos puffs)]
        _CreviceLow ("Inicio das cavidades", Range(0,1)) = 0.3
        _CreviceHigh ("Fim das cavidades", Range(0,1)) = 0.6
        _CreviceStrength ("Forca das cavidades", Range(0,1)) = 0.7
        [Header(Animacao)]
        _Fill ("Preenchimento", Range(0,1)) = 1
        _Burst ("Pulso inicial", Range(0,1)) = 0
        _Fade ("Visibilidade", Range(0,1)) = 1
        _BurstRadius ("Expansao do pulso", Float) = 0.6
        _BurstDensity ("Densidade do pulso", Float) = 0.8
    }

    SubShader
    {
        Tags
        {
            "RenderPipeline" = "UniversalPipeline"
            "Queue" = "Transparent"
            "RenderType" = "Transparent"
            "DisableBatching" = "True"
        }
        Blend One OneMinusSrcAlpha
        ZWrite Off
        ZTest Always
        Cull Front

        Pass
        {
            Name "VaporVolumetrico"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma shader_feature_local _ _VAPOR_RUIDO_PROCEDURAL

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            TEXTURE2D(_DistortTex);
            SAMPLER(sampler_DistortTex);
            TEXTURE3D(_PuffTex);
            SAMPLER(sampler_PuffTex);
            static const float _PuffPeriod = 8.0;

            CBUFFER_START(UnityPerMaterial)
                float4 _Lean;
                float4 _LitColor;
                float4 _MidColor;
                float4 _ShadowColor;
                float4 _GlowColor;
                float4 _DistortTex_ST;
                float _StepCount;
                float _MinSteps;
                float _FullQualityDistance;
                float _NearFadeStart;
                float _NearFadeEnd;
                float _StepJitter;
                float _Density;
                float _RadiusBottom;
                float _RadiusTop;
                float _SpreadPower;
                float _CoreStrength;
                float _Wobble;
                float _TopFade;
                float _TopThin;
                float _Sway;
                float _SwayFreq;
                float _SwaySpeed;
                float _TopFadePower;
                float _HeightErode;
                float _HeightErodeStart;
                float _CapZoneDensity;
                float _CapZoneErode;
                float _MouthRadius;
                float _RingRadius;
                float _CapBrimHeight;
                float _CapTipHeight;
                float _CapRadius;
                float _RingMergeStart;
                float _RingMergeEnd;
                float _PuffScale;
                float _RiseSpeed;
                float _DetailWeight;
                float _NoiseAmount;
                float _DistortScale;
                float _Distort;
                float _Cutoff;
                float _Softness;
                float _GlowFalloff;
                float _ShadowDistance;
                float _ShadowStrength;
                float _ShadowLodStart;
                float _ShadowLodEnd;
                float _ShadowFallbackLit;
                float _ToonThreshold;
                float _ToonThreshold2;
                float _ToonSoftness;
                float _CreviceLow;
                float _CreviceHigh;
                float _CreviceStrength;
                float _Fill;
                float _Burst;
                float _Fade;
                float _BurstRadius;
                float _BurstDensity;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionOS : TEXCOORD0;
            };

            // Slab intersection from the MinionsArt RollingClouds reference.
            bool rayBoxIntersect(float3 rayOrigin, float3 rayDirection,
                out float entryDistance, out float exitDistance)
            {
                // Keep axis-aligned rays finite, including cameras on a box face.
                float3 directionSign = step(0.0, rayDirection) * 2.0 - 1.0;
                float3 invDirection = directionSign / max(abs(rayDirection), 1e-6);
                float3 frontDistances = (-0.5 - rayOrigin) * invDirection;
                float3 backDistances = (0.5 - rayOrigin) * invDirection;
                float3 entryPerAxis = min(frontDistances, backDistances);
                float3 exitPerAxis = max(frontDistances, backDistances);
                entryDistance = max(max(entryPerAxis.x, entryPerAxis.y), entryPerAxis.z);
                exitDistance = min(min(exitPerAxis.x, exitPerAxis.y), exitPerAxis.z);
                return exitDistance >= max(entryDistance, 0.0);
            }

            #if defined(_VAPOR_RUIDO_PROCEDURAL)
            float3 PuffHash(float3 cell)
            {
                float3 hashed = float3(
                    dot(cell, float3(127.1, 311.7, 74.7)),
                    dot(cell, float3(269.5, 183.3, 246.1)),
                    dot(cell, float3(113.5, 271.9, 124.6)));
                return frac(sin(hashed) * 43758.5453);
            }

            float WorleyF1(float3 coords)
            {
                float3 cell = floor(coords);
                float3 withinCell = frac(coords);
                float nearestSquared = 8.0;
                [unroll] for (int z = -1; z <= 1; z++)
                {
                    [unroll] for (int y = -1; y <= 1; y++)
                    {
                        [unroll] for (int x = -1; x <= 1; x++)
                        {
                            float3 neighbor = float3(x, y, z);
                            float3 delta = neighbor + PuffHash(cell + neighbor) - withinCell;
                            nearestSquared = min(nearestSquared, dot(delta, delta));
                        }
                    }
                }
                return sqrt(nearestSquared);
            }
            #endif

            float WorleyTex(float3 q)
            {
                #if defined(_VAPOR_RUIDO_PROCEDURAL)
                    return WorleyF1(q);
                #else
                    return SAMPLE_TEXTURE3D_LOD(_PuffTex, sampler_PuffTex, q / _PuffPeriod, 0).r;
                #endif
            }

            float VaporDensity(float3 posOS, float3 boxSize, bool detail, out float billow)
            {
                billow = 0.0;
                // The lighting probe must also respect the volume bounds.
                if (any(abs(posOS) > 0.5)) return 0.0;
                float h = saturate(posOS.y + 0.5);
                if (_Fill * 1.15 - h <= 0.0 || _Fade <= 0.0) return 0.0;
                float t = _Time.y;
                float ym = (posOS.y + 0.5) * boxSize.y;
                float bend = smoothstep(0.1, 0.45, ym);
                float3 p = posOS;
                p.xz -= _Lean.xy * h * h * bend;
                p.xz += float2(sin(h * 6.0 - t * 1.3), cos(h * 5.0 - t * 1.1)) * _Wobble * h * bend;
                float swayCoord = h * _SwayFreq - t * _SwaySpeed;
                float2 sway = float2(
                    SAMPLE_TEXTURE2D_LOD(_DistortTex, sampler_DistortTex, float2(swayCoord, 0.17), 0).r,
                    SAMPLE_TEXTURE2D_LOD(_DistortTex, sampler_DistortTex, float2(0.63, swayCoord), 0).r) - 0.5;
                p.xz += sway * _Sway * h * bend;
                float3 pm = p * boxSize;
                float rm = length(pm.xz);
                float radius = lerp(_RadiusBottom, _RadiusTop, pow(h, _SpreadPower))
                    * (1.0 + _Burst * _BurstRadius);
                float width = radius * boxSize.x;
                float ringR = lerp(_MouthRadius, _RingRadius,
                    smoothstep(0.0, max(_CapBrimHeight, 1e-4), ym))
                    * (1.0 - smoothstep(_RingMergeStart, max(_RingMergeEnd, _RingMergeStart + 1e-4), ym));
                ringR *= 1.0 + _Burst * 0.35;
                float shape = 1.0 - saturate(abs(rm - ringR) / max(width, 1e-4));
                // Billow is at most one: skip noise when even its upper bound is empty.
                if (shape * _CoreStrength + 0.5 * _NoiseAmount < _Cutoff) return 0.0;

                // Signed cone distance in meters, with a 1 cm solid margin.
                // Normalize the side distance so the outer fade stays 1.5 cm wide.
                float capHeight = max(_CapTipHeight - _CapBrimHeight, 1e-4);
                float capSlope = _CapRadius / capHeight;
                float coneRadius = _CapRadius * (1.0 - (ym - _CapBrimHeight) / capHeight);
                float coneSideDistance = (rm - coneRadius - 0.01) / sqrt(1.0 + capSlope * capSlope);
                float coneDistance = max(coneSideDistance, max(_CapBrimHeight - ym, ym - _CapTipHeight));
                float capMask = smoothstep(0.0, 0.015, coneDistance);
                if (capMask <= 0.0) return 0.0;

                float3 posWS = TransformObjectToWorld(posOS);
                float3 q = posWS * _PuffScale + float3(0.0, -t * _RiseSpeed, 0.0);
                if (detail)
                {
                    float d = SAMPLE_TEXTURE2D_LOD(_DistortTex, sampler_DistortTex,
                        posWS.xz * _DistortScale + float2(0.0, -t * _RiseSpeed * 0.5), 0).r;
                    q += (d - 0.5) * _Distort;
                }
                billow = 1.0 - saturate(WorleyTex(q));
                if (detail)
                {
                    float fineBillow = 1.0 - saturate(WorleyTex(q * 2.3));
                    billow = (billow + fineBillow * _DetailWeight) / (1.0 + _DetailWeight);
                }

                float fillMask = smoothstep(0.0, 0.12, _Fill * 1.15 - h - (1.0 - billow) * 0.15);
                float topMask = pow(saturate(1.0 - smoothstep(min(_TopFade, 0.9999), 1.0, h)), _TopFadePower);
                float v = shape * _CoreStrength + (billow - 0.5) * _NoiseAmount;
                float capZoneT = smoothstep(_CapTipHeight, _RingMergeEnd, ym);
                v -= (1.0 - capZoneT) * _CapZoneErode;
                v -= smoothstep(_HeightErodeStart, 1.0, h) * _HeightErode;
                float edge = smoothstep(_Cutoff, _Cutoff + max(_Softness, 1e-4), v);
                return edge * lerp(_CapZoneDensity, 1.0, capZoneT) * capMask * fillMask * topMask * _Fade * _Density * (1.0 + _Burst * _BurstDensity)
                    * lerp(1.0, _TopThin, h);
            }

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.positionOS = input.positionOS.xyz;
                return output;
            }

            float4 Frag(Varyings input) : SV_Target
            {
                float3 cameraWS = GetCameraPositionWS();
                float3 cameraOS = TransformWorldToObject(cameraWS);
                float3 boxSize = float3(length(UNITY_MATRIX_M._m00_m10_m20),
                    length(UNITY_MATRIX_M._m01_m11_m21), length(UNITY_MATRIX_M._m02_m12_m22));
                float3 rayDirection = normalize(input.positionOS - cameraOS);
                float metersPerRayUnit = length(TransformObjectToWorldDir(rayDirection, false));
                float nearStartOS = _NearFadeStart / max(metersPerRayUnit, 1e-6);
                float entryDistance, exitDistance;
                if (!rayBoxIntersect(cameraOS, rayDirection, entryDistance, exitDistance))
                    discard;
                entryDistance = max(entryDistance, max(0.0, nearStartOS));
                if (entryDistance >= exitDistance) return float4(0.0, 0.0, 0.0, 0.0);

                float2 uv = GetNormalizedScreenSpaceUV(input.positionCS);
                float rawDepth = SampleSceneDepth(uv);
                float eyeDepth = LinearEyeDepth(rawDepth, _ZBufferParams);
                if (eyeDepth < _ProjectionParams.z * 0.999)
                {
                    float3 cameraForwardWS = -UNITY_MATRIX_V[2].xyz;
                    float3 rayDirectionWS = normalize(TransformObjectToWorldDir(rayDirection, false));
                    float cosAngle = dot(cameraForwardWS, rayDirectionWS);
                    if (cosAngle > 0.001)
                    {
                        float3 sceneHitWS = cameraWS + rayDirectionWS * (eyeDepth / cosAngle);
                        float3 sceneHitOS = TransformWorldToObject(sceneHitWS);
                        float rayDepthDistance = dot(sceneHitOS - cameraOS, rayDirection);
                        exitDistance = min(exitDistance, rayDepthDistance);
                    }
                }
                if (exitDistance <= entryDistance) return float4(0.0, 0.0, 0.0, 0.0);

                float camDist = distance(cameraWS, TransformObjectToWorld(float3(0.0, 0.0, 0.0)));
                // Corta as sondas de sombra de perto, onde o vapor cobre a tela.
                float shadowWeight = saturate((camDist - _ShadowLodStart) / max(_ShadowLodEnd - _ShadowLodStart, 1e-4));
                int stepCount = (int)clamp(round(_StepCount * saturate(camDist / max(_FullQualityDistance, 1e-4))),
                    min(_MinSteps, _StepCount), _StepCount);
                float stepSize = (exitDistance - entryDistance) / stepCount;
                float jitter = InterleavedGradientNoise(input.positionCS.xy, 0);
                float stepOffset = lerp(0.5, jitter, _StepJitter);
                float visibility = 1.0;
                float3 accumulated = 0.0;
                Light mainLight = GetMainLight();
                // Preserve world-meter offsets under non-uniform object scale.
                float3 ldOS = TransformWorldToObjectDir(mainLight.direction, false);
                float3 lightTint = mainLight.color / max(1.0,
                    max(mainLight.color.r, max(mainLight.color.g, mainLight.color.b)));

                [loop] for (int s = 0; s < stepCount; s++)
                {
                    if (visibility < 0.01) break;
                    float sliceDistance = entryDistance + (s + stepOffset) * stepSize;
                    float3 p = cameraOS + rayDirection * sliceDistance;
                    float billow;
                    float density = VaporDensity(p, boxSize, true, billow);
                    // sliceDistance is in OS; this product is camera-to-slice distance in world meters.
                    density *= smoothstep(_NearFadeStart, max(_NearFadeEnd, _NearFadeStart + 1e-4),
                        sliceDistance * metersPerRayUnit);
                    if (density * stepSize < 0.002) continue;

                    float lit = _ShadowFallbackLit;
                    if (shadowWeight > 0.0)
                    {
                        float lightBillow;
                        // Each probe keeps the puff silhouette with one 3D lookup, without fine detail.
                        float d1 = VaporDensity(p + ldOS * _ShadowDistance, boxSize, false, lightBillow);
                        float d2 = VaporDensity(p + ldOS * _ShadowDistance * 2.5, boxSize, false, lightBillow);
                        lit = lerp(_ShadowFallbackLit, exp(-(d1 + d2) * _ShadowStrength), shadowWeight);
                    }
                    float crevice = 1.0 - smoothstep(_CreviceLow, _CreviceHigh, billow);
                    float lightTerm = lit * (1.0 - crevice * _CreviceStrength);
                    float toonSoftness = max(_ToonSoftness, 1e-4);
                    float t1 = smoothstep(_ToonThreshold - toonSoftness, _ToonThreshold + toonSoftness, lightTerm);
                    float t2 = smoothstep(_ToonThreshold2 - toonSoftness, _ToonThreshold2 + toonSoftness, lightTerm);
                    float3 sliceCol = lerp(_ShadowColor.rgb, _MidColor.rgb, t1);
                    sliceCol = lerp(sliceCol, _LitColor.rgb * lightTint, t2);
                    float h = saturate(p.y + 0.5);
                    sliceCol += _GlowColor.rgb * pow(1.0 - h, _GlowFalloff) * (1.0 + _Burst);

                    float passthrough = exp(-density * stepSize);
                    accumulated += sliceCol * visibility * (1.0 - passthrough);
                    visibility *= passthrough;
                }
                return float4(accumulated, saturate(1.0 - visibility));
            }
            ENDHLSL
        }
    }
    FallBack Off
}
