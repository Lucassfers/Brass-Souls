// Checks if a ray hits a 3D box. Returns true if it hits, along with the entry and exit distances.
void RayBoxIntersect_float(in float3 rayOrigin, in float3 rayDirection, out float EntryDistance, out float ExitDistance, out float HitBox)
{
    // set the shader graph node previews
    #ifdef SHADERGRAPH_PREVIEW
        EntryDistance = 1;
        ExitDistance = 2;
        HitBox = 1;
    #else
            // precompute the direction so we can multiply instead of divide every time/ optimisation
        // we can write * invDirection instead of / raydirection
        float3 invDirection = 1 / rayDirection;

        // find the distance from the ray start point to the box's closest walls (-0.5 on the grid).
        float3 distanceToFrontWalls = (-0.5 - rayOrigin) * invDirection;

        // Find the distance from the ray start point to the box's furthest walls (0.5 on the grid).
        float3 distanceToBackWalls = (0.5 - rayOrigin) * invDirection;

        // Ssort the walls to get the actual entry distance for each side by finding the lowerst(min() number), it can be inverted beccause of negative directions.
        float3 trueEntryPerAxis = min(distanceToFrontWalls, distanceToBackWalls);

        // sort the walls to get the actual exit distance as well by finding the highest(max() number),
        float3 trueExitPerAxis = max(distanceToFrontWalls, distanceToBackWalls);

        // the absolute latest time,/furthest distance the ray enters the box, is the entry point
        EntryDistance = max(max(trueEntryPerAxis.x, trueEntryPerAxis.y), trueEntryPerAxis.z);

        //  the absolute earliest / closest distance the ray leaves the box, is the exit point
        ExitDistance = min(min(trueExitPerAxis.x, trueExitPerAxis.y), trueExitPerAxis.z);

        HitBox = (ExitDistance >= max(EntryDistance, 0.0)) ? 1.0 : 0.0;

        // if the camera is sitting inside the box itself, clamp the entry distance to 0.0.
        // so the distance calculation doesnt start behind behind the camera.
        EntryDistance = max(EntryDistance, 0.0);
    #endif
}

// depth testing
void DepthTesting_float(in float EntryDistance, in float ExitDistance, in float3 RayDirectionOS, in float3 CameraLocalPos, in float EyeDepth, out float ClippedExitDistance)
{

    // camera forward direction (matrix is backwards pointing so - is needed)
    float3 camForwardWS = -UNITY_MATRIX_V[2].xyz;

    // take the ray direction from object to world space to match the camera space
    float3 rayDirectionWS = normalize(mul((float3x3)unity_ObjectToWorld, RayDirectionOS));

    // angle between the camera forward and our ray, the ray goes from the camera to all parts of the mesh,
    // so they are not always equal, 1 if same direction, 0 if sideways
    float cosAngle = dot(camForwardWS, rayDirectionWS);

    ClippedExitDistance = ExitDistance;
    // skip if its just the skybox , or super far depth
    // avoid dividing by 0 when the ray point sideways to the cam
    if (EyeDepth < 999 && cosAngle > 0.001)
    {
        // convert the eyedepth to be along our ray direction in worldspace
        float depthAlongRay = EyeDepth / cosAngle;

        // world space point where our ray hits the eyedepth result
        float3 sceneHitWS = _WorldSpaceCameraPos + rayDirectionWS * depthAlongRay;

        // bring it back into object space, since distanceToBoxExit is measured in object space
        float3 sceneHitOS = mul(unity_WorldToObject, float4(sceneHitWS, 1.0)).xyz;

        // Project that point back onto our ray to get a plain distance value
        float rayDepthDistance = dot(sceneHitOS - CameraLocalPos, RayDirectionOS);

        // if the depth result (floors/walls) is closer than the box, that wins and we stop rendering
        ClippedExitDistance = min(ExitDistance, rayDepthDistance);
    }

}

void RayMarch_float(in float EntryDistance, in float ExitDistance, in float3 ScreenPos, in float3 RayDirectionOS, in float3 CameraLocalPos, in UnityTexture2D DistortTex, in UnityTexture2D NoiseTex, out float Alpha, out float3 ColoredDensity)
{
    // set the shader graph node previews
    #ifdef SHADERGRAPH_PREVIEW
        Alpha = 1;
        ColoredDensity = 1;
    #else
            // calculate the total distance that the view ray spends traveling inside the box
        float distanceInBox = ExitDistance - EntryDistance;
        // step distance for the raymarch
        float stepSize = distanceInBox / float(_StepCount);

        // jitter number for random offset, using a commonly used random number formula
        float jitter = frac(sin(dot(ScreenPos.xy, float2(12.9898, 78.233))) * 43758.5453);

        // values that will be changed from within raymarch loop
        float visibility = 1; // how much transparency is left 1 = seethrough, 0 = full clouds
        float3 cloudsColResult = 0;   // the final clouds color

        [loop]  // keep as loop so we can use /continue/, using s because i is already used as the v2f struct name
        for (int s = 0;
        s < _StepCount;
        s++)
        {

            if (visibility < 0.0001) continue;
                // slice distance with jitter and jitter amount slider for offset
            float sliceDistance = EntryDistance + (float(s) + lerp(0.5, jitter, _StepJitter)) * stepSize;

            //     slice position on ray
            float3 slicePosOS = CameraLocalPos + RayDirectionOS * sliceDistance;

            // back to world pos for the texture
            float3 slicePosWS = mul(unity_ObjectToWorld, float4(slicePosOS, 1.0)).xyz;

            // scrolling speed/dir for the noise and istortion textures
            float2 movementNoise = _Time.x * _MoveSpeedNoise;
            float2 movementDistort = _Time.x * _MoveSpeedDistort;

            // texture lookup distortion
            float2 distortUV = float2((slicePosWS.xz * _ScaleDistort) - movementDistort);
            float distort = SAMPLE_TEXTURE2D_LOD(DistortTex.tex, DistortTex.samplerstate, distortUV, 0).r;

            // texture lookup noise with distortion
            float2 noiseUV = float2((slicePosWS.xz * _ScaleNoise) - movementNoise - (distort * _Distort));
            float noise = SAMPLE_TEXTURE2D_LOD(NoiseTex.tex, NoiseTex.samplerstate, noiseUV, 0).r;

            // colorize clouds by multiplying and offsetting
            float noiseStretch = (noise * _Stretch) + _Offset;
            float3 colorizedNoise = lerp(_Color.rgb, _Color2.rgb, saturate(noiseStretch));

            // vertical fade over the objects Y
            float verticalFade = (saturate(slicePosOS.y + _HeightOffset) * _Vertical);
            float verticalNoiseFade = 1 - (verticalFade - noise); // invert so its at the bottom going up

            // stop this loop and continue to the next if the noisefade value is super low,
            // this cuts off the vertical fade for a crispy edge
            if (verticalNoiseFade <0.0001) continue;

            // create box edge mask
            float2 boxPos = 1 - abs(slicePosOS.xz) * 2;   // abs turns negatives to positives, so now we get a symmetrical falloff on x and z, scale and invert the result so we get a nice range
            float2 lerpNoiseBoxcutoff = lerp(boxPos, verticalNoiseFade, _LerpCutoff); // lerp between falloff and vertical noise so we can control how noisy the edges will be
            float2 boxCutoff = (smoothstep(_Cutoff, _Cutoff + _Smoothness, lerpNoiseBoxcutoff));
            // from float2 to float box shape
            float boxEdges = saturate(boxCutoff.x * boxCutoff.y);

            float density = _Density * boxEdges * noise;

            if (density < 0.0001) continue;   // stop this loop and continue to the next if the density value is super low

            // how much cloud is on this slice(density * stepsize) meaning how much passes through for buildup
            // exp(-density) turns it into 0-1 range, low density, most passthrough, high density, barely passthrough
            float passthrough = exp(-density * stepSize);
            // color contribution on thhis slice, multiplied by current transparency and and the current inverted passthrough
            float3 sliceCloudsCol = colorizedNoise * visibility * (1.0 - passthrough);



            // shrink the total transparency by what was blocked on this slice
            visibility *= passthrough;
            // add this slices colors to the total color result
            cloudsColResult += sliceCloudsCol;
        }


        // add color
        Alpha = saturate(1.0 - visibility);
        ColoredDensity = saturate(cloudsColResult);
    #endif
}
