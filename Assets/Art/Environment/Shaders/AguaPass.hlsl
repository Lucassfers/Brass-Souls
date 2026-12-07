#ifndef BRASS_AGUA_PASS_INCLUDED
#define BRASS_AGUA_PASS_INCLUDED

#if !defined(_DISABLE_DEPTH_TEX)
    #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
    #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"
#endif
#include "Assets/Art/Environment/Shaders/WaterRipples.hlsl"
#include "Assets/Art/Environment/Shaders/AntiTile.hlsl"

TEXTURE2D(_BumpMap);
SAMPLER(sampler_BumpMap);
TEXTURE2D(_BumpMapLarge);
SAMPLER(sampler_BumpMapLarge);
TEXTURE2D(_FoamTex);
SAMPLER(sampler_FoamTex);
TEXTURE2D(_IntersectionNoise);
SAMPLER(sampler_IntersectionNoise);
TEXTURE2D(_CausticsTex);
SAMPLER(sampler_CausticsTex);

struct AguaAttributes
{
    float4 positionOS : POSITION;
    half3 normalOS : NORMAL;
    half4 tangentOS : TANGENT;
    float2 uv : TEXCOORD0;
    half4 color : COLOR;
    UNITY_VERTEX_INPUT_INSTANCE_ID
};

struct AguaVaryings
{
    float4 positionCS : SV_POSITION;
    float3 positionWS : TEXCOORD0;
    half3 normalWS : TEXCOORD1;
    half4 tangentWS : TEXCOORD2;
    float2 uv : TEXCOORD3;
    half4 color : COLOR;
    half fogFactor : TEXCOORD4;
    UNITY_VERTEX_INPUT_INSTANCE_ID
    UNITY_VERTEX_OUTPUT_STEREO
};

AguaVaryings AguaVertex(AguaAttributes input)
{
    AguaVaryings output = (AguaVaryings)0;
    UNITY_SETUP_INSTANCE_ID(input);
    UNITY_TRANSFER_INSTANCE_ID(input, output);
    UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);
    VertexPositionInputs positions = GetVertexPositionInputs(input.positionOS.xyz);
    VertexNormalInputs normals = GetVertexNormalInputs(input.normalOS, input.tangentOS);
    output.positionCS = positions.positionCS;
    output.positionWS = positions.positionWS;
    output.normalWS = normals.normalWS;
    output.tangentWS = half4(normals.tangentWS, input.tangentOS.w * GetOddNegativeScale());
    output.uv = input.uv;
    output.color = input.color;
    output.fogFactor = ComputeFogFactor(positions.positionCS.z);
    return output;
}

float2 AguaFlowUV(float2 coordinates, float speed, float2 direction)
{
    #if defined(_RIVER)
        return coordinates - _Direction.xy * (_Speed * speed * _Time.y);
    #else
        return coordinates + direction * (speed * _Time.y * 0.1);
    #endif
}

half3 AguaNormalWS(AguaVaryings input, float2 coordinates, half3 surfaceNormalWS)
{
    #if defined(_NORMALMAP)
        #if defined(_RIVER)
            float2 normalUV = AguaFlowUV(coordinates, 1.0, float2(0, 0));
            float2 subUV = AguaFlowUV(coordinates, _NormalSubSpeed, float2(0, 0));
            subUV = float2(-subUV.y, subUV.x);
        #else
            float2 normalUV = AguaFlowUV(coordinates, _NormalSpeed, float2(1.0, 0.5));
            float2 subUV = AguaFlowUV(coordinates, _NormalSubSpeed, float2(-0.4, 1.0));
        #endif
        // As regioes ficam fixas enquanto as camadas fluem por baixo delas.
        AntiTileRegion normalRegion = ComputeAntiTileRegion(coordinates, _AntiTileCell, _AntiTileBlend);
        float2 normalUVA = normalUV * _NormalTiling;
        float2 normalUVB = subUV * (_NormalTiling * _NormalSubTiling);
        half3 normalA = normalize(UnpackNormalScale(SampleAntiTile(TEXTURE2D_ARGS(_BumpMap, sampler_BumpMap),
            normalUVA, ddx(normalUVA), ddy(normalUVA), normalRegion), _NormalStrength));
        half3 normalB = normalize(UnpackNormalScale(SampleAntiTile(TEXTURE2D_ARGS(_BumpMap, sampler_BumpMap),
            normalUVB, ddx(normalUVB), ddy(normalUVB), normalRegion), _NormalStrength));

        const float2x2 normalRotation = float2x2(0.79863551, -0.60181502, 0.60181502, 0.79863551);
        float2 largeUV = mul(normalRotation, lerp(coordinates, normalUV, 0.6)) * (_NormalTiling * 0.37);
        half3 normalLarge = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMapLarge, sampler_BumpMapLarge,
            largeUV), _NormalStrength);
        half3 normalTS = half3(normalA.xy + normalB.xy * 0.4h, normalA.z * normalB.z)
            + normalLarge * 0.6h;
        half rugosidade = lerp(0.45, 1.15, SAMPLE_TEXTURE2D(_IntersectionNoise, sampler_IntersectionNoise,
            coordinates * 0.035 + _Time.y * 0.004).r);
        normalTS.xy *= rugosidade;
        normalTS = normalize(normalTS);

        #if defined(_DISTANCE_NORMALS)
            half3 distantNormal = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMapLarge, sampler_BumpMapLarge,
                normalUV * _DistanceNormalsTiling), _NormalStrength);
            float cameraDistance = distance(GetCameraPositionWS(), input.positionWS);
            half distanceFade = saturate((cameraDistance - _DistanceNormalsFadeDist.x)
                / max(_DistanceNormalsFadeDist.y - _DistanceNormalsFadeDist.x, 0.001));
            normalTS = normalize(lerp(normalTS, distantNormal, distanceFade));
        #endif

        #if defined(_RIVER)
            half3 tangentWS = SafeNormalize(input.tangentWS.xyz
                - surfaceNormalWS * dot(input.tangentWS.xyz, surfaceNormalWS));
            half3 bitangentWS = cross(surfaceNormalWS, tangentWS) * input.tangentWS.w;
        #else
            // As normais acompanham a projecao XZ, mesmo em malhas rotacionadas.
            half3 axisWS = abs(surfaceNormalWS.x) < 0.99h ? half3(1, 0, 0) : half3(0, 0, 1);
            half3 tangentWS = normalize(axisWS - surfaceNormalWS * dot(axisWS, surfaceNormalWS));
            half3 bitangentWS = normalize(cross(tangentWS, surfaceNormalWS));
        #endif
        return NormalizeNormalPerPixel(tangentWS * normalTS.x
            + bitangentWS * normalTS.y + surfaceNormalWS * normalTS.z);
    #else
        return surfaceNormalWS;
    #endif
}

#if defined(_ADDITIONAL_LIGHTS)
void AguaAdditionalLight(Light additionalLight, half3 normalWS, half3 surfaceNormalWS,
    half3 viewDirectionWS, inout half3 diffuseLight, inout half3 specularLight)
{
    half3 radiance = additionalLight.color * additionalLight.distanceAttenuation;
    half wrappedDiffuse = saturate((dot(normalWS, additionalLight.direction) + 0.5h) / 1.5h);
    diffuseLight += radiance * wrappedDiffuse;

    float3 halfDirectionWS = SafeNormalize((float3)additionalLight.direction + (float3)viewDirectionWS
        + (float3)normalWS * _PointSpotLightReflectionDistortion);
    float normalDotHalf = saturate(dot((float3)surfaceNormalWS, halfDirectionWS));
    float highlight = pow(max(normalDotHalf, 0.0), _PointSpotLightReflectionExp);
    specularLight += radiance * (highlight * _PointSpotLightReflectionStrength);
}
#endif

#if !defined(_DISABLE_DEPTH_TEX)
float3 AguaScenePositionWS(float2 screenUV, float rawDepth)
{
    #if !UNITY_REVERSED_Z
        rawDepth = lerp(UNITY_NEAR_CLIP_VALUE, 1.0, rawDepth);
    #endif
    return ComputeWorldSpacePosition(screenUV, rawDepth, UNITY_MATRIX_I_VP);
}

bool AguaHasSceneDepth(float rawDepth)
{
    #if UNITY_REVERSED_Z
        return rawDepth > 0.000001;
    #else
        return rawDepth < 0.999999;
    #endif
}
#endif

half4 AguaFragment(AguaVaryings input) : SV_Target
{
    UNITY_SETUP_INSTANCE_ID(input);
    UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);
    float2 screenUV = GetNormalizedScreenSpaceUV(input.positionCS);
    half3 surfaceNormalWS = NormalizeNormalPerPixel(input.normalWS);
    half3 viewDirectionWS = GetWorldSpaceNormalizeViewDir(input.positionWS);
    #if defined(_RIVER)
        float2 coordinates = input.uv;
    #else
        float2 coordinates = input.positionWS.xz;
    #endif
    half3 normalWS = AguaNormalWS(input, coordinates, surfaceNormalWS);
    half fresnel = 1.0h - saturate(dot(normalWS, viewDirectionWS));

    Light mainLight = GetMainLight(TransformWorldToShadowCoord(input.positionWS),
        input.positionWS, half4(1, 1, 1, 1));
    half shadow = lerp(1.0h, mainLight.shadowAttenuation, saturate(_ShadowStrength));
    half3 mainRadiance = mainLight.color * (mainLight.distanceAttenuation * shadow);
    half wrappedDiffuse = saturate((dot(normalWS, mainLight.direction) + 0.5h) / 1.5h);
    half3 ambientLight = SampleSH(surfaceNormalWS)
        + GlossyEnvironmentReflection(surfaceNormalWS, input.positionWS, 1.0h, 1.0h, screenUV) * 0.5h;
    half3 diffuseLight = mainRadiance * wrappedDiffuse + ambientLight;
    half3 additionalSpecularLight = half3(0, 0, 0);

    #if defined(_ADDITIONAL_LIGHTS)
        InputData inputData = (InputData)0;
        inputData.positionWS = input.positionWS;
        inputData.positionCS = input.positionCS;
        inputData.normalWS = normalWS;
        inputData.viewDirectionWS = viewDirectionWS;
        inputData.normalizedScreenSpaceUV = screenUV;
        inputData.shadowCoord = TransformWorldToShadowCoord(input.positionWS);
        inputData.shadowMask = half4(1, 1, 1, 1);
        inputData.bakedGI = ambientLight;
        inputData.fogCoord = input.fogFactor;
        uint pixelLightCount = GetAdditionalLightsCount();

        #if USE_FORWARD_PLUS
            [loop] for (uint lightIndex = 0; lightIndex < min(URP_FP_DIRECTIONAL_LIGHTS_COUNT, MAX_VISIBLE_LIGHTS); lightIndex++)
            {
                FORWARD_PLUS_SUBTRACTIVE_LIGHT_CHECK
                Light additionalLight = GetAdditionalLight(lightIndex, inputData.positionWS);
                AguaAdditionalLight(additionalLight, normalWS, surfaceNormalWS, viewDirectionWS,
                    diffuseLight, additionalSpecularLight);
            }
        #endif

        LIGHT_LOOP_BEGIN(pixelLightCount)
            Light additionalLight = GetAdditionalLight(lightIndex, inputData.positionWS);
            AguaAdditionalLight(additionalLight, normalWS, surfaceNormalWS, viewDirectionWS,
                diffuseLight, additionalSpecularLight);
        LIGHT_LOOP_END
    #endif

    half3 waterColor;
    half alpha;
    half intersectionFoam = 0.0h;

    #if defined(_DISABLE_DEPTH_TEX)
        half4 corBase = lerp(_ShallowColor, _BaseColor, fresnel);
        waterColor = corBase.rgb * diffuseLight;
        alpha = corBase.a;
    #else
        float rawDepth = SampleSceneDepth(screenUV);
        bool hasBottom = AguaHasSceneDepth(rawDepth);
        float3 bottomWS = AguaScenePositionWS(screenUV, rawDepth);
        // Distancia em metros perpendicular a superficie; no plano horizontal equivale a altura da agua.
        float waterDepth = hasBottom ? max(dot(input.positionWS - bottomWS, surfaceNormalWS), 0.0)
            : 1000000.0;
        alpha = saturate(waterDepth / max(_EdgeFade * 0.01, 0.0001));
        float2 refractedUV = screenUV;

        #if defined(_REFRACTION)
            half3 normalVS = TransformWorldToViewDir(normalWS);
            float2 distortion = normalVS.xy * (_RefractionStrength * 0.05h)
                * alpha;
            float2 candidateUV = saturate(screenUV + distortion);
            float candidateDepth = SampleSceneDepth(candidateUV);
            // Comparar o depth bruto tambem funciona em cameras ortograficas.
            #if UNITY_REVERSED_Z
                bool behindWater = candidateDepth < input.positionCS.z;
            #else
                bool behindWater = candidateDepth > input.positionCS.z;
            #endif
            if (behindWater)
            {
                refractedUV = candidateUV;
                bottomWS = AguaScenePositionWS(candidateUV, candidateDepth);
                hasBottom = AguaHasSceneDepth(candidateDepth);
            }
        #endif

        half3 refractedColor = SampleSceneColor(refractedUV);
        #if defined(_CAUSTICS)
            float2 causticUV = bottomWS.xz * _CausticsTiling;
            float2 causticMotion = float2(1.0, 0.73) * (_CausticsSpeed * _Time.y);
            float2 causticWarp = (normalWS.xz - surfaceNormalWS.xz) * _CausticsDistortion;
            half causticA = SAMPLE_TEXTURE2D(_CausticsTex, sampler_CausticsTex,
                causticUV + causticMotion + causticWarp).r;
            half causticB = SAMPLE_TEXTURE2D(_CausticsTex, sampler_CausticsTex,
                causticUV - causticMotion - causticWarp + float2(0.37, 0.61)).r;
            float causticDepth = max(dot(input.positionWS - bottomWS, surfaceNormalWS), 0.0);
            half causticFade = hasBottom ? exp(-causticDepth * _DepthVertical) : 0.0h;
            Light bottomLight = GetMainLight(TransformWorldToShadowCoord(bottomWS), bottomWS, half4(1, 1, 1, 1));
            half bottomShadow = lerp(1.0h, bottomLight.shadowAttenuation, saturate(_ShadowStrength));
            refractedColor += min(causticA, causticB) * (_CausticsBrightness * causticFade)
                * bottomLight.color * (bottomLight.distanceAttenuation * bottomShadow);
        #endif

        float viewDepth = hasBottom ? distance(input.positionWS, bottomWS) : 1000000.0;
        half densidade = 1 - exp(-(waterDepth * _DepthVertical + viewDepth * _DepthHorizontal));
        densidade = pow(max(densidade, 0.0h), _DepthExp);
        half4 corBase = lerp(_ShallowColor, _BaseColor, densidade);
        half3 corIluminada = corBase.rgb * diffuseLight;
        waterColor = lerp(refractedColor, corIluminada, corBase.a);

        #if defined(_INTERSECTION_FOAM)
            half shoreBand = 1.0h - saturate(waterDepth / max(_IntersectionLength, 0.001));
            float2 intersectionUV = AguaFlowUV(coordinates, _IntersectionSpeed, float2(1.0, 0.5));
            half shoreNoise = SAMPLE_TEXTURE2D(_IntersectionNoise, sampler_IntersectionNoise,
                intersectionUV * _IntersectionTiling).r;
            // Recorte duro dentro da faixa, sem espuma fora da margem.
            intersectionFoam = shoreBand * step(shoreNoise * 0.9h, shoreBand);
        #endif
    #endif

    half horizon = saturate(pow(max(fresnel, 0.0h), _HorizonDistance)) * _HorizonColor.a;
    waterColor = lerp(waterColor, _HorizonColor.rgb, horizon);

    half3 reflectionDirection = reflect(-viewDirectionWS, normalWS);
    half reflectionFresnel = pow(max(fresnel, 0.0h), max(_ReflectionFresnel, 0.001h));
    waterColor += GlossyEnvironmentReflection(reflectionDirection, input.positionWS, 0.08h, 1.0h, screenUV)
        * (_ReflectionStrength * reflectionFresnel);

    float3 halfDirectionWS = SafeNormalize((float3)mainLight.direction + (float3)viewDirectionWS
        + (float3)normalWS * _SunReflectionDistortion);
    float sunExponent = lerp(8196, 64, _SunReflectionSize);
    float normalDotHalf = saturate(dot((float3)surfaceNormalWS, halfDirectionWS));
    float sunHighlight = pow(max(normalDotHalf, 0.0), sunExponent);
    sunHighlight = smoothstep(0.15, 0.45, sunHighlight);
    waterColor += mainRadiance * (sunHighlight * _SunReflectionStrength * 0.1)
        + additionalSpecularLight;

    #if defined(_FOAM)
        float2 foamUV = AguaFlowUV(coordinates, _FoamSpeed, float2(1.0, 0.5));
        half foamNoise = SAMPLE_TEXTURE2D(_FoamTex, sampler_FoamTex, foamUV * _FoamTiling).r;
        half foamAmount = _FoamBaseAmount;
        #if defined(_VERTEXCOLORFOAM_ON)
            foamAmount += input.color.g;
        #endif
        // Os extremos garantem zero espuma em 0 e cobertura completa em 1.
        half foamThreshold = lerp(-0.05h, 1.05h, saturate(foamAmount));
        half surfaceFoam = smoothstep(foamNoise - 0.05h, foamNoise + 0.05h, foamThreshold);
        waterColor = lerp(waterColor, _FoamColor.rgb * diffuseLight, saturate(surfaceFoam * _FoamColor.a));
    #endif

    half ripple = BrassWaterRipple(input.positionWS);
    intersectionFoam = max(intersectionFoam, ripple);
    waterColor = lerp(waterColor, _IntersectionColor.rgb * diffuseLight,
        saturate(intersectionFoam * _IntersectionColor.a));
    half3 emission = _IntersectionColor.rgb * ripple * _BrassRippleGlow;
    waterColor += emission;

    #if defined(_VERTEXCOLORTRANSPARENCY_ON)
        alpha *= input.color.a;
    #endif
    half fogFactor = InitializeInputDataFog(float4(input.positionWS, 1.0), input.fogFactor);
    return half4(MixFog(waterColor, fogFactor), saturate(alpha));
}

#endif
