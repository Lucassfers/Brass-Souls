Shader "Custom/LowRollingCloudsVolume"
{
    Properties
    {
        [Header(Raymarching)]
        _Density ("Volume Density", Float) = 100.0
        _StepCount ("Steps", Range(1, 256)) = 64
        _StepJitter ("Step Jitter", Range(0, 1)) = 0.5

        [Header(Vertical)]
        _HeightOffset ("Height Offset", Float) = 0.5
        _Vertical ("Vertical Strength", Float) = 4.0

        [Header(Noise)]
        _NoiseTex ("Noise Texture", 2D) = "white"{ }
        _MoveSpeedNoise ("Movespeed Noise", Vector, 2) = (0.1, 0.1, 0, 0)
        _ScaleNoise ("Scale Noise", Float) = 0.1

        [Header(Distortion)]
        _DistortTex ("Noise Texture", 2D) = "white"{ }
        _MoveSpeedDistort ("Movespeed Distort", Vector, 2) = (-0.1, -0.1, 0, 0)
        _ScaleDistort ("Scale Distort", Float) = 0.1
        _Distort ("Distort", Float) = 0.1

        [Header(Col)]
        [HDR]_Color ("Volume Color", Color) = (1.0, 1.0, 1.0, 1)
        [HDR]_Color2 ("Volume Color2", Color) = (1.0, 1.0, 1.0, 1)
        _Offset ("Color Offset", Float) = 0.0
        _Stretch ("Color Stretch", Float) = 1.0

        [Header(Edge Fading)]
        _Cutoff("Cutoff", Float) = 0.1
        _Smoothness("Smoothness", Range(0, 1)) = 0
        _LerpCutoff("Lerp Edge to Vertical", Float) = 0.5
    }

    SubShader
    {
        Tags
        {
            "Queue" = "Transparent"
            "RenderType" = "Transparent"
            "DisableBatching" = "True"  // batching will break the box position so you only get one box
        }
        // uncomment for other types of blending
        // Blend SrcAlpha OneMinusSrcAlpha // Traditional transparency
        Blend One OneMinusSrcAlpha  // Premultiplied transparency
        //Blend One One // Additive
        //Blend OneMinusDstColor One // Soft Additive
        ZWrite Off
        ZTest Always
        Cull Front

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            UNITY_DECLARE_DEPTH_TEXTURE(_CameraDepthTexture);
            float4 _Color;
            float4 _Color2;
            float _Density;
            float _StepCount;
            float _HeightOffset;
            sampler2D _NoiseTex;
            sampler2D _DistortTex;
            float2 _MoveSpeedDistort;
            float _ScaleNoise;
            float _ScaleDistort;
            float _Vertical;
            float _Offset;
            float _Stretch;
            float2 _MoveSpeedNoise;
            float _Distort;
            float _StepJitter;


            float _Smoothness;
            float _LerpCutoff;
            float _Cutoff;

            struct appdata
            {
                float4 vertex : POSITION;
            };

            struct v2f
            {
                float4 clipPos : SV_POSITION;
                float3 objectPos : TEXCOORD0;
                float4 screenPos : TEXCOORD1; // for depth

            };

            // Checks if a ray hits a 3D box. Returns true if it hits, along with the entry and exit distances.
            bool rayBoxIntersect(float3 rayOrigin, float3 rayDirection, out float entryDistance, out float exitDistance)
            {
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
                entryDistance = max(max(trueEntryPerAxis.x, trueEntryPerAxis.y), trueEntryPerAxis.z);

                //  the absolute earliest / closest distance the ray leaves the box, is the exit point
                exitDistance = min(min(trueExitPerAxis.x, trueExitPerAxis.y), trueExitPerAxis.z);

                // if the ray exits AFTER it enters, and the exit isn't behind us(so higher than 0.0) , we have hit the box
                return exitDistance >= max(entryDistance, 0.0);
            }



            v2f vert(appdata v)
            {
                v2f o;
                o.clipPos = UnityObjectToClipPos(v.vertex);
                o.objectPos = v.vertex.xyz;
                o.screenPos = ComputeScreenPos(o.clipPos);  // screen pos for depth
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                // Convert the camera position from world space to the local object space of the mesh
                // this allows us to pretend our box is always perfectly sitting at the center (0,0,0) of the world, at no rotation,and at scale 1,1,1
                float3 cameraLocalPos = mul(unity_WorldToObject, float4(_WorldSpaceCameraPos, 1.0)).xyz;

                // calculate the direction the camera is looking by pointing from the camera to the surface pixels
                float3 rayDirection = normalize(i.objectPos - cameraLocalPos);

                float distanceToBoxEntry, distanceToBoxExit;

                // test if the look direction actually hits our box. If it completely misses, dont render the pixel
                if (!rayBoxIntersect(cameraLocalPos, rayDirection, distanceToBoxEntry, distanceToBoxExit))
                {
                    discard;
                }

                // if the camera is sitting inside the box itself, clamp the entry distance to 0.0.
                // so the distance calculation doesnt start behind behind the camera.
                distanceToBoxEntry = max(distanceToBoxEntry, 0.0);

                // get the depth buffer
                float2 screenUV = i.screenPos.xy / i.screenPos.w;
                float rawDepth = SAMPLE_DEPTH_TEXTURE(_CameraDepthTexture, screenUV);
                float eyeDepth = LinearEyeDepth(rawDepth);  // eyedepth in world units

                // skip if its just the skybox , or super far depth
                if (eyeDepth < 999)
                {
                    // were converting the depth from worldspace to the rays space here
                    // camera forward direction (matrix is backwards pointing so - is needed)
                    float3 camForwardWS = -UNITY_MATRIX_V[2].xyz;

                    // take the ray direction from object to world space to match the camera space
                    float3 rayDirectionWS = normalize(mul((float3x3)unity_ObjectToWorld, rayDirection));

                    // angle between the camera forward and our ray, the ray goes from the camera to all parts of the mesh, so they are not always equal, 1 if same direction, 0 if sideways
                    float cosAngle = dot(camForwardWS, rayDirectionWS);

                    if (cosAngle > 0.001) // avoid dividing by 0 when the ray point sideways to the cam
                    {
                        // convert the eyedepth to be along our ray direction in worldspace
                        float depthAlongRay = eyeDepth / cosAngle;

                        // world space point where our ray hits the eyedepth result
                        float3 sceneHitWS = _WorldSpaceCameraPos + rayDirectionWS * depthAlongRay;

                        // bring it back into object space, since distanceToBoxExit is measured in object space
                        float3 sceneHitOS = mul(unity_WorldToObject, float4(sceneHitWS, 1.0)).xyz;

                        // Project that point back onto our ray to get a plain distance value
                        float rayDepthDistance = dot(sceneHitOS - cameraLocalPos, rayDirection);

                        // if the depth result (floors/walls) is closer than the box, that wins and we stop rendering
                        distanceToBoxExit = min(distanceToBoxExit, rayDepthDistance);

                    }
                }

              

                // calculate the total distance that the view ray spends traveling inside the box
                float distanceInBox = distanceToBoxExit - distanceToBoxEntry;

                // step distance for the raymarch
                float stepSize = distanceInBox / float(_StepCount);

                // jitter number for random offset, using a commonly used random number formula
                float jitter = frac(sin(dot(i.screenPos.xy, float2(12.9898, 78.233))) * 43758.5453);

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
                    float sliceDistance = distanceToBoxEntry + (float(s) + lerp(0.5, jitter, _StepJitter)) * stepSize;

                    // slice position along ray
                    float3 slicePosOS = cameraLocalPos + rayDirection * sliceDistance;

                    // back to world pos for the texture
                    float3 slicePosWS = mul(unity_ObjectToWorld, float4(slicePosOS, 1.0)).xyz;

                    // scrolling speed/dir for the noise and istortion textures
                    float2 movementNoise = _Time.x * _MoveSpeedNoise;
                    float2 movementDistort = _Time.x * _MoveSpeedDistort;

                    // texture lookup distortion
                    float2 distortUV = float2((slicePosWS.xz * _ScaleDistort) - movementDistort);
                    float distort = tex2Dlod(_DistortTex, float4(distortUV,0,0)).r;

                    // texture lookup noise with distortion
                    float2 noiseUV = float2((slicePosWS.xz * _ScaleNoise) - movementNoise - (distort * _Distort));
                    float noise = tex2Dlod(_NoiseTex, float4(noiseUV,0,0)).r;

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

                // final colors and alpha
                float alpha = saturate(1.0 - visibility); // visibility is transparency, so we want the invert for alpha
                float3 coloredDensity = saturate(cloudsColResult) * alpha;

                return float4(coloredDensity, alpha);
            }

            ENDCG
        }
    }

    FallBack Off
}
