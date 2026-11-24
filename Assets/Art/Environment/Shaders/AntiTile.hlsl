// Quebra a repetição de texturas tileáveis: divide o mundo em regiões irregulares
// (menores que a textura) e amostra cada região com um deslocamento de UV sorteado.
// Sem grade comum entre as regiões, o padrão da textura deixa de aparecer ao longe.
// Usado pelo shader de mundo e pelo shader de terreno.
#ifndef BRASS_ANTI_TILE_INCLUDED
#define BRASS_ANTI_TILE_INCLUDED

struct AntiTileRegion
{
    float2 offsetA;   // deslocamento de UV da região em que o ponto está
    float2 offsetB;   // deslocamento da região vizinha mais próxima
    half weightB;     // 0 no miolo da região, 0,5 na fronteira
};

float2 AntiTileHash22(float2 p)
{
    float3 p3 = frac(float3(p.xyx) * float3(0.1031, 0.1030, 0.0973));
    p3 += dot(p3, p3.yzx + 33.33);
    return frac((p3.xx + p3.yz) * p3.zy);
}

// O gradiente suaviza os contornos sem revelar a grade das células.
float AntiTileNoise(float2 p)
{
    float2 i = floor(p);
    float2 f = frac(p);
    float2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    float a = dot(AntiTileHash22(i) * 2.0 - 1.0, f);
    float b = dot(AntiTileHash22(i + float2(1.0, 0.0)) * 2.0 - 1.0, f - float2(1.0, 0.0));
    float c = dot(AntiTileHash22(i + float2(0.0, 1.0)) * 2.0 - 1.0, f - float2(0.0, 1.0));
    float d = dot(AntiTileHash22(i + float2(1.0, 1.0)) * 2.0 - 1.0, f - float2(1.0, 1.0));
    return saturate(lerp(lerp(a, b, u.x), lerp(c, d, u.x), u.y) * 0.7 + 0.5);
}

AntiTileRegion ComputeAntiTileRegion(float2 positionMeters, float cellSizeMeters, float blendMeters)
{
    // Evita divisão por zero se o tamanho for zerado no material.
    cellSizeMeters = max(cellSizeMeters, 1e-4);
    float2 p = positionMeters / cellSizeMeters;
    float2 noiseUV = positionMeters / (cellSizeMeters * 1.7);
    p += (float2(AntiTileNoise(noiseUV), AntiTileNoise(noiseUV + float2(37.1, 91.7))) - 0.5) * 0.7;

    float2 baseCell = floor(p);
    float d1 = 1e10;
    float d2 = 1e10;
    float2 id1 = baseCell;
    float2 id2 = baseCell;
    [unroll]
    for (int y = -1; y <= 1; ++y)
    {
        [unroll]
        for (int x = -1; x <= 1; ++x)
        {
            float2 cell = baseCell + float2(x, y);
            // "point" é palavra reservada em HLSL; por isso o nome mais longo.
            float2 cellPoint = cell + 0.5 + (AntiTileHash22(cell) - 0.5) * 0.8;
            float distanceToPoint = length(p - cellPoint);
            if (distanceToPoint < d1)
            {
                d2 = d1;
                id2 = id1;
                d1 = distanceToPoint;
                id1 = cell;
            }
            else if (distanceToPoint < d2)
            {
                d2 = distanceToPoint;
                id2 = cell;
            }
        }
    }

    float distanceToBorder = (d2 - d1) * 0.5 * cellSizeMeters;
    AntiTileRegion region;
    region.offsetA = AntiTileHash22(id1 + 17.0);
    region.offsetB = AntiTileHash22(id2 + 17.0);
    region.weightB = 0.5 * saturate(1.0 - distanceToBorder / max(blendMeters, 1e-4));
    return region;
}

half4 SampleAntiTile(TEXTURE2D_PARAM(tex, smp), float2 uv, float2 duvdx, float2 duvdy, AntiTileRegion region)
{
    // As derivadas contínuas evitam saltos de mipmap nas fronteiras.
    return lerp(
        SAMPLE_TEXTURE2D_GRAD(tex, smp, uv + region.offsetA, duvdx, duvdy),
        SAMPLE_TEXTURE2D_GRAD(tex, smp, uv + region.offsetB, duvdx, duvdy),
        region.weightB);
}

#endif
