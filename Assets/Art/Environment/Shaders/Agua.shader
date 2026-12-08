Shader "BrassSouls/Environment/Agua"
{
    Properties
    {
        [Header(Cor)]
        _BaseColor ("Cor funda", Color) = (0, 0.16, 0.34, 1)
        _ShallowColor ("Cor rasa", Color) = (0, 1, 0.98, 0)
        _HorizonColor ("Cor do horizonte", Color) = (0.68, 1, 0.99, 0)
        _HorizonDistance ("Expoente do horizonte", Float) = 7.7
        _DepthVertical ("Densidade vertical (por m)", Float) = 1
        _DepthHorizontal ("Densidade horizontal (por m)", Float) = 0.01
        _DepthExp ("Expoente da densidade", Float) = 1
        _EdgeFade ("Suavizar margem (cm)", Float) = 20
        _ShadowStrength ("Forca da sombra", Range(0, 1)) = 1

        [Header(Normais)]
        [Toggle(_NORMALMAP)] _NormalMapOn ("Usar normais", Float) = 1
        [Normal] [NoScaleOffset] _BumpMap ("Normal A", 2D) = "bump" {}
        [Normal] [NoScaleOffset] _BumpMapLarge ("Normal distante", 2D) = "bump" {}
        _NormalTiling ("Normal por metro", Float) = 0.5
        _NormalSubTiling ("Escala da segunda camada", Float) = 4
        _AntiTileCell ("Tamanho das regioes (m)", Float) = 3
        _AntiTileBlend ("Transicao das regioes (m)", Float) = 0.8
        _NormalSpeed ("Velocidade da normal", Float) = 2
        _NormalSubSpeed ("Velocidade da segunda camada", Float) = 0.5
        _NormalStrength ("Forca das normais", Float) = 0.33
        [Toggle(_DISTANCE_NORMALS)] _DistanceNormalsOn ("Normais distantes", Float) = 1
        _DistanceNormalsTiling ("Normal distante por metro", Float) = 0.25
        _DistanceNormalsFadeDist ("Distancia inicial e final (m)", Vector) = (0, 115, 0, 0)

        [Header(Fluxo)]
        [Toggle(_RIVER)] _RiverModeOn ("Fluxo pelo UV da malha", Float) = 0
        _Direction ("Direcao do fluxo XY", Vector) = (0, -1, 0, 0)
        _Speed ("Velocidade do fluxo (m/s)", Float) = 1

        [Header(Espuma de superficie)]
        [Toggle(_FOAM)] _FoamOn ("Espuma de superficie", Float) = 0
        [NoScaleOffset] _FoamTex ("Textura da espuma", 2D) = "white" {}
        _FoamColor ("Cor da espuma", Color) = (1, 1, 1, 1)
        _FoamTiling ("Espuma por metro", Float) = 0.2
        _FoamSpeed ("Velocidade da espuma", Float) = 1
        _FoamBaseAmount ("Quantidade de espuma", Range(0, 1)) = 0
        [Toggle] _VertexColorFoam ("Espuma pelo vertice G", Float) = 0

        [Header(Espuma de margem)]
        [Toggle(_INTERSECTION_FOAM)] _IntersectionFoamOn ("Espuma de margem", Float) = 1
        [NoScaleOffset] _IntersectionNoise ("Ruido da margem", 2D) = "white" {}
        _IntersectionColor ("Cor e forca da margem", Color) = (1, 1, 1, 0.47)
        _IntersectionLength ("Largura da margem (m)", Float) = 0.3
        _IntersectionTiling ("Ruido da margem por metro", Float) = 0.4
        _IntersectionSpeed ("Velocidade da margem", Float) = 0.01

        [Header(Causticas)]
        [Toggle(_CAUSTICS)] _CausticsOn ("Causticas", Float) = 0
        [NoScaleOffset] _CausticsTex ("Textura das causticas", 2D) = "black" {}
        _CausticsBrightness ("Brilho das causticas", Float) = 2
        _CausticsTiling ("Causticas por metro", Float) = 0.1
        _CausticsSpeed ("Velocidade das causticas", Float) = 0.1
        _CausticsDistortion ("Distorcao das causticas", Float) = 0.4

        [Header(Refracao)]
        [Toggle(_REFRACTION)] _RefractionOn ("Refracao", Float) = 1
        _RefractionStrength ("Forca da refracao", Float) = 0.35

        [Header(Reflexos)]
        _SunReflectionSize ("Tamanho do brilho solar/lunar", Range(0, 1)) = 0.9
        _SunReflectionStrength ("Forca do brilho solar", Float) = 10
        _SunReflectionDistortion ("Distorcao do brilho solar", Float) = 0.5
        _PointSpotLightReflectionExp ("Expoente do reflexo das luzes locais", Float) = 512
        _PointSpotLightReflectionStrength ("Forca do reflexo das luzes locais", Float) = 2
        _PointSpotLightReflectionDistortion ("Distorcao do reflexo das luzes locais", Float) = 0.5
        _ReflectionStrength ("Forca do reflexo ambiente", Float) = 1
        _ReflectionFresnel ("Expoente do reflexo", Float) = 8

        [Header(Transparencia)]
        [Toggle(_DISABLE_DEPTH_TEX)] _DisableDepthTexture ("Desativar textura de profundidade", Float) = 0
        [Toggle] _VertexColorTransparency ("Transparencia pelo vertice A", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Descarte de faces", Float) = 2
    }

    SubShader
    {
        Tags
        {
            "RenderPipeline" = "UniversalPipeline"
            "Queue" = "Transparent"
            "RenderType" = "Transparent"
        }

        Pass
        {
            Name "UniversalForward"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull [_Cull]

            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex AguaVertex
            #pragma fragment AguaFragment
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile _ _FORWARD_PLUS
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma shader_feature_local _NORMALMAP
            #pragma shader_feature_local _DISTANCE_NORMALS
            #pragma shader_feature_local _RIVER
            #pragma shader_feature_local _FOAM
            #pragma shader_feature_local _VERTEXCOLORFOAM_ON
            #pragma shader_feature_local _INTERSECTION_FOAM
            #pragma shader_feature_local _CAUSTICS
            #pragma shader_feature_local _REFRACTION
            #pragma shader_feature_local _DISABLE_DEPTH_TEX
            #pragma shader_feature_local _VERTEXCOLORTRANSPARENCY_ON

            #define _SURFACE_TYPE_TRANSPARENT 1
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            // Layout constante entre variantes para o SRP Batcher.
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                half4 _ShallowColor;
                half4 _HorizonColor;
                half4 _FoamColor;
                half4 _IntersectionColor;
                float4 _DistanceNormalsFadeDist;
                float4 _Direction;
                half _HorizonDistance;
                float _DepthVertical;
                float _DepthHorizontal;
                float _DepthExp;
                float _EdgeFade;
                half _ShadowStrength;
                half _NormalMapOn;
                float _NormalTiling;
                float _NormalSubTiling;
                float _AntiTileCell;
                float _AntiTileBlend;
                float _NormalSpeed;
                float _NormalSubSpeed;
                half _NormalStrength;
                half _DistanceNormalsOn;
                float _DistanceNormalsTiling;
                half _RiverModeOn;
                float _Speed;
                half _FoamOn;
                float _FoamTiling;
                float _FoamSpeed;
                half _FoamBaseAmount;
                half _VertexColorFoam;
                half _IntersectionFoamOn;
                float _IntersectionLength;
                float _IntersectionTiling;
                float _IntersectionSpeed;
                half _CausticsOn;
                half _CausticsBrightness;
                float _CausticsTiling;
                float _CausticsSpeed;
                half _CausticsDistortion;
                half _RefractionOn;
                half _RefractionStrength;
                half _SunReflectionSize;
                half _SunReflectionStrength;
                half _SunReflectionDistortion;
                float _PointSpotLightReflectionExp;
                float _PointSpotLightReflectionStrength;
                float _PointSpotLightReflectionDistortion;
                half _ReflectionStrength;
                half _ReflectionFresnel;
                half _DisableDepthTexture;
                half _VertexColorTransparency;
                half _Cull;
            CBUFFER_END

            #include "AguaPass.hlsl"
            ENDHLSL
        }
    }
    FallBack Off
}
