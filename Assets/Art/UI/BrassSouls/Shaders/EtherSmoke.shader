// Draws the ether soul smoke density (R channel, from Hidden/BrassSouls/Ether Smoke Sim) as light.
// Thin smoke is saturated ether blue, dense cores turn pale; a soft halo comes from a blurrier mip.
// "Screen" blending brightens what is behind (bronze, letters) without blowing out to white.
// Otherwise it behaves like UI/Default: vertex colour, CanvasGroup alpha, stencil and RectMask2D.
Shader "BrassSouls/UI/Ether Smoke"
{
    Properties
    {
        [PerRendererData] _MainTex ("Density", 2D) = "black" {}
        _Color ("Tint", Color) = (1,1,1,1)
        _Thin ("Thin smoke", Color) = (0.30, 0.58, 1, 1)
        _Dense ("Dense smoke", Color) = (0.82, 0.94, 1, 1)
        _Gain ("Density to opacity", Float) = 1.3
        _GlowStrength ("Glow", Range(0, 1)) = 0.3
        _GlowMip ("Glow softness (mip)", Range(0, 6)) = 3
        _Edge ("Edge fade (sides, top, bottom)", Vector) = (0.14, 0.18, 0.02, 0)

        _StencilComp ("Stencil Comparison", Float) = 8
        _Stencil ("Stencil ID", Float) = 0
        _StencilOp ("Stencil Operation", Float) = 0
        _StencilWriteMask ("Stencil Write Mask", Float) = 255
        _StencilReadMask ("Stencil Read Mask", Float) = 255
        _ColorMask ("Color Mask", Float) = 15
    }

    SubShader
    {
        Tags { "Queue"="Transparent" "IgnoreProjector"="True" "RenderType"="Transparent" "PreviewType"="Plane" }

        Stencil
        {
            Ref [_Stencil]
            Comp [_StencilComp]
            Pass [_StencilOp]
            ReadMask [_StencilReadMask]
            WriteMask [_StencilWriteMask]
        }

        Cull Off
        Lighting Off
        ZWrite Off
        ZTest [unity_GUIZTestMode]
        Blend One OneMinusSrcColor
        ColorMask [_ColorMask]

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #pragma multi_compile_local _ UNITY_UI_CLIP_RECT

            #include "UnityCG.cginc"
            #include "UnityUI.cginc"

            struct appdata
            {
                float4 vertex : POSITION;
                float4 color : COLOR;
                float2 texcoord : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct v2f
            {
                float4 vertex : SV_POSITION;
                fixed4 color : COLOR;
                float2 uv : TEXCOORD0;
                float4 worldPosition : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            sampler2D _MainTex;
            fixed4 _Color, _Thin, _Dense;
            float _Gain, _GlowStrength, _GlowMip;
            float4 _Edge, _ClipRect;

            v2f vert(appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.worldPosition = v.vertex;
                o.vertex = UnityObjectToClipPos(v.vertex);
                o.uv = v.texcoord;
                o.color = v.color * _Color;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float d = tex2D(_MainTex, i.uv).r;
                float halo = tex2Dlod(_MainTex, float4(i.uv, 0, _GlowMip)).r;
                float smoke = 1 - exp(-_Gain * d);
                float glow = (1 - exp(-_Gain * .8 * halo)) * _GlowStrength;
                float3 colour = lerp(_Thin.rgb, _Dense.rgb, smoothstep(.2, .9, smoke));

                // Fade toward the rect borders so the smoke never shows a hard edge.
                float2 uv = i.uv;
                float window = smoothstep(0, _Edge.x, min(uv.x, 1 - uv.x))
                             * smoothstep(0, _Edge.y, 1 - uv.y) * smoothstep(0, _Edge.z, uv.y);

                float3 light = (colour * smoke + _Thin.rgb * glow) * window * i.color.rgb * i.color.a;
                #ifdef UNITY_UI_CLIP_RECT
                light *= UnityGet2DClipping(i.worldPosition.xy, _ClipRect);
                #endif
                return fixed4(light, saturate(smoke + glow) * window);
            }
            ENDCG
        }
    }
}
