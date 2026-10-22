// One step of the ether soul smoke simulation (driven by BrassSoulSmoke through Graphics.Blit).
// The texture holds smoke density (R). Each step carries it along an analytic velocity field
// (divergence-free curl noise + buoyancy + a peel-off away from the blade), with clamped Catmull-Rom
// sampling so thin filaments survive, then dissipates it and adds what the blue inlay releases.
// Coordinates are in the logo's logical units inside the smoke rect (origin bottom-left).
Shader "Hidden/BrassSouls/Ether Smoke Sim"
{
    Properties
    {
        _MainTex ("Density", 2D) = "black" {}
    }

    SubShader
    {
        Cull Off ZWrite Off ZTest Always

        Pass
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma target 3.0
            #include "UnityCG.cginc"

            sampler2D _MainTex;
            float4 _MainTex_TexelSize;

            float2 _Size;          // rect size in logical units
            float _SimTime, _Dt;
            float4 _Line;          // x, bottom, top, fade-from (logical units)
            float _Emission, _Breathing, _LineWidth;
            float _Buoyancy, _Peel, _PeelReach, _Turbulence, _EddySize, _Laminar, _Dissipation;
            float _Seed;

            // ---------------------------------------------------------------- noise

            float Hash(float2 p)
            {
                p = frac(p * float2(123.34, 456.21) + _Seed);
                p += dot(p, p + 45.32);
                return frac(p.x * p.y);
            }

            float Value(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * f * (f * (f * 6 - 15) + 10);
                float a = Hash(i), b = Hash(i + float2(1, 0)), c = Hash(i + float2(0, 1)), d = Hash(i + float2(1, 1));
                return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y);
            }

            float Fbm(float2 p)
            {
                return (Value(p) + .5 * Value(p * 2.03 + 5.2) + .25 * Value(p * 4.01 + 9.7)) / 1.75;
            }

            // Stream function: two layers scrolling at different rates, so eddies rise with the smoke
            // while the pattern keeps changing instead of sliding.
            float Stream(float2 p, float t)
            {
                float2 q = float2(p.x, p.y - t * _Buoyancy * .7) / _EddySize;
                return Fbm(q + 3.1) + .5 * Fbm(q * 1.9 + float2(17 - t * .21, t * .13));
            }

            float2 Velocity(float2 p, float t)
            {
                const float e = .5;
                float dx = Stream(p + float2(e, 0), t) - Stream(p - float2(e, 0), t);
                float dy = Stream(p + float2(0, e), t) - Stream(p - float2(0, e), t);
                float offset = p.x - _Line.x, distance = abs(offset);
                // |grad stream| is about 2 / eddy size, so this makes _Turbulence the swirl speed in units/s.
                // Calm right beside the inlay, turbulent once the smoke has left the blade.
                float swirl = _Turbulence * _EddySize * .5 * lerp(_Laminar, 1, saturate(distance / 10));
                float2 v = float2(dy, -dx) / (2 * e) * swirl;
                // A hot blade: the air rises fastest right against it (boundary layer) and slower away from
                // it, so the smoke streams up along the inlay and sheds curls sideways; a short push detaches
                // it from the inlay itself.
                v.x += _Peel * clamp(offset / 2, -1, 1) * (1 - saturate(distance / _PeelReach));
                v.y += _Buoyancy * lerp(1, .5, saturate(distance / 16));
                return v;
            }

            // ---------------------------------------------------------------- sampling

            float Fetch(float2 texel)
            {
                float2 uv = (texel + .5) * _MainTex_TexelSize.xy;
                if (any(uv < 0) || any(uv > 1)) return 0;   // nothing flows in from outside the rect
                return tex2Dlod(_MainTex, float4(uv, 0, 0)).r;
            }

            // Catmull-Rom on 4 x 4 texels, clamped to the 4 nearest ones: sharp, never overshoots.
            float SampleCubic(float2 uv)
            {
                float2 pos = uv * _MainTex_TexelSize.zw - .5;
                float2 base = floor(pos), f = pos - base;
                float2 w0 = f * (-.5 + f * (1 - .5 * f));
                float2 w1 = 1 + f * f * (-2.5 + 1.5 * f);
                float2 w2 = f * (.5 + f * (2 - 1.5 * f));
                float2 w3 = f * f * (-.5 + .5 * f);
                float rows[4];
                [unroll] for (int j = 0; j < 4; j++)
                {
                    float y = base.y - 1 + j;
                    rows[j] = Fetch(float2(base.x - 1, y)) * w0.x + Fetch(float2(base.x, y)) * w1.x
                            + Fetch(float2(base.x + 1, y)) * w2.x + Fetch(float2(base.x + 2, y)) * w3.x;
                }
                float v = rows[0] * w0.y + rows[1] * w1.y + rows[2] * w2.y + rows[3] * w3.y;
                float a = Fetch(base), b = Fetch(base + float2(1, 0)), c = Fetch(base + float2(0, 1)), d = Fetch(base + 1);
                return clamp(v, min(min(a, b), min(c, d)), max(max(a, b), max(c, d)));
            }

            // ---------------------------------------------------------------- source

            float Emission(float2 p, float t)
            {
                float inside = step(_Line.y, p.y) * step(p.y, _Line.z);
                float tipFade = saturate((p.y - _Line.y) / max(1, _Line.w - _Line.y));
                // The inlay breathes: puffs at uneven places and moments, never a steady sheet.
                float breath = lerp(1, smoothstep(.5, .75, Fbm(float2(p.y * .06 + 40, t * 1.3))), _Breathing);
                float flicker = .55 + .9 * Fbm(float2(p.y * .25, t * 2.3 + 9));
                // Each puff leans to one face of the blade, chosen by slow noise along the inlay.
                float side = sign(Fbm(float2(p.y * .045 + 77, t * .5)) - .5);
                float offset = p.x - (_Line.x + side * _LineWidth * 1.2);
                float width = exp(-offset * offset / (2 * _LineWidth * _LineWidth));
                return _Emission * inside * tipFade * breath * flicker * width;
            }

            float4 frag(v2f_img i) : SV_Target
            {
                float2 p = i.uv * _Size;
                float2 back = p - Velocity(p, _SimTime) * _Dt;
                float d = SampleCubic(back / _Size) * exp(-_Dissipation * _Dt);
                d += Emission(p, _SimTime) * _Dt;
                return float4(max(d, 0), 0, 0, 1);
            }
            ENDCG
        }
    }
}
