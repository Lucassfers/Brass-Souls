#ifndef BRASS_WATER_RIPPLES_INCLUDED
#define BRASS_WATER_RIPPLES_INCLUDED

// Anéis de interação na água, desenhados pelo WaterRippleSystem.cs numa RT vista de cima.
TEXTURE2D(_BrassRippleRT);
SAMPLER(sampler_BrassRippleRT);
float4 _BrassRippleArea; // xy = centro XZ da área, z = meia largura (m), w = corte; z <= 0 = sistema desligado
float _BrassRippleGlow;  // emissão extra do anel (0 = só espuma iluminada)

half BrassWaterRipple(float3 positionWS)
{
    // Sem sistema na cena a textura global é a padrão; sem este retorno o rio inteiro ficaria branco.
    if (_BrassRippleArea.z <= 0) return 0;

    float2 uv = (positionWS.xz - _BrassRippleArea.xy) / (2.0 * _BrassRippleArea.z) + 0.5;
    float2 d = abs(uv - 0.5);
    half edge = saturate((0.5 - max(d.x, d.y)) * 10.0); // some perto da borda da área
    half v = SAMPLE_TEXTURE2D(_BrassRippleRT, sampler_BrassRippleRT, uv).r;
    return smoothstep(_BrassRippleArea.w, _BrassRippleArea.w + 0.05, v) * edge;
}

#endif
