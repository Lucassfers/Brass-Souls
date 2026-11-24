// Base: GrassRuntimeGen.cs da MinionsArt (Patreon), adaptado pelo Brass Souls.
using Unity.Burst;
using Unity.Collections;
using Unity.Jobs;
using System.Collections.Generic;
using UnityEngine;
using Stopwatch = System.Diagnostics.Stopwatch;

// Use no objeto do GrassComputeScript; ajuste as opções pela janela de grama.
public class GrassRuntimeGen : MonoBehaviour
{
    [SerializeField]
    SO_GrassToolSettings toolSettings;

    [SerializeField]
    GrassComputeScript grassComputeScript;

    // BRASS SOULS: a semente fixa reproduz a grama entre clientes.
    [SerializeField] int seed = 12345;

    // BRASS SOULS: caixas (posição/rotação/escala do Transform = caixa de 1 m escalada)
    // onde a grama de runtime não nasce, ex.: lajes do portão da arena.
    [SerializeField] Transform[] areasSemGrama;

    NativeArray<float> sizes;
    NativeArray<float> cumulativeSizes;
    NativeArray<float> total;
    public GameObject[] ObjectsArray;
    public int cycles = 1;

    void Awake()
    {
        Generate();
    }

    void Generate()
    {
        GenerateFromArray(ObjectsArray);
    }

    public void GenerateFromArray(GameObject[] arrayToUse)
    {
        // BRASS SOULS: restaura o Random global mesmo se a geração falhar.
        var randomState = Random.state;
        Random.InitState(seed);
        var stopwatch = Stopwatch.StartNew();
        try
        {
            ClearGrass();
            for (int i = 0; i < cycles; i++)
            {
                for (int j = 0; j < arrayToUse.Length; j++)
                {
                    GeneratePositions(arrayToUse[j]);
                }
            }
        }
        finally
        {
            Random.state = randomState;
            stopwatch.Stop();
        }
        // BRASS SOULS: um único resumo permite medir o custo total da geração.
        int count = grassComputeScript.SetGrassPaintedDataList.Count;
        long ms = stopwatch.ElapsedMilliseconds;
        Debug.Log($"[GrassRuntimeGen] {count} pontos em {ms} ms");
    }
    [ContextMenu("Clear Preview")]
    void ClearGrass()
    {
        grassComputeScript.SetGrassPaintedDataList = new List<GrassData>();
        grassComputeScript.Reset();
        // BRASS SOULS: persiste a limpeza do preview somente fora de Play no Editor.
#if UNITY_EDITOR
        if (!Application.isPlaying)
            UnityEditor.EditorUtility.SetDirty(grassComputeScript);
#endif
    }

    [ContextMenu("Preview Gen")]
    void PreviewGeneration()
    {
        Generate();
    }

    public void GeneratePositions(GameObject selection)
    {

        // Malha
        if (selection.TryGetComponent(out MeshFilter sourceMesh))
        {

            CalcAreas(sourceMesh.sharedMesh);
            Matrix4x4 localToWorld = sourceMesh.transform.localToWorldMatrix;

            var oTriangles = sourceMesh.sharedMesh.triangles;
            var oVertices = sourceMesh.sharedMesh.vertices;
            var oColors = sourceMesh.sharedMesh.colors;
            var oNormals = sourceMesh.sharedMesh.normals;

            var meshTriangles = new NativeArray<int>(oTriangles.Length, Allocator.Temp);
            var meshVertices = new NativeArray<Vector4>(oVertices.Length, Allocator.Temp);
            var meshColors = new NativeArray<Color>(oVertices.Length, Allocator.Temp);
            var meshNormals = new NativeArray<Vector3>(oNormals.Length, Allocator.Temp);
            for (int i = 0; i < meshTriangles.Length; i++)
            {
                meshTriangles[i] = oTriangles[i];
            }

            for (int i = 0; i < meshVertices.Length; i++)
            {
                meshVertices[i] = oVertices[i];
                meshNormals[i] = oNormals[i];
                if (oColors.Length == 0)
                {
                    meshColors[i] = Color.black;
                }
                else
                {
                    meshColors[i] = oColors[i];
                }

            }

            var point = new NativeArray<Vector3>(1, Allocator.Temp);

            var normals = new NativeArray<Vector3>(1, Allocator.Temp);

            // BRASS SOULS: validade explícita preserva pontos na origem também no job.
            var validPoints = new NativeArray<bool>(1, Allocator.Temp);
            var lengthWidth = new NativeArray<float>(1, Allocator.Temp);
            var job = new MyJob
            {
                CumulativeSizes = cumulativeSizes,
                MeshColors = meshColors,
                MeshTriangles = meshTriangles,
                MeshVertices = meshVertices,
                MeshNormals = meshNormals,
                Total = total,
                Sizes = sizes,
                Point = point,
                Valid = validPoints,
                Normals = normals,
                VertexColorSettings = toolSettings.VertexColorSettings,
                VertexFade = toolSettings.VertexFade,
                LengthWidth = lengthWidth,
            };


            Bounds bounds = sourceMesh.sharedMesh.bounds;

            Vector3 meshSize = new Vector3(
                bounds.size.x * sourceMesh.transform.lossyScale.x,
                bounds.size.y * sourceMesh.transform.lossyScale.y,
                bounds.size.z * sourceMesh.transform.lossyScale.z
            );
            meshSize += Vector3.one;

            float meshVolume = meshSize.x * meshSize.y * meshSize.z;
            int numPoints = Mathf.Min(Mathf.FloorToInt(meshVolume * toolSettings.generationDensity), toolSettings.grassAmountToGenerate);
            // BRASS SOULS: acumula localmente e publica uma vez, preservando objetos e ciclos.
            var generatedData = new List<GrassData>(numPoints);
            generatedData.AddRange(grassComputeScript.SetGrassPaintedDataList);


            for (int j = 0; j < numPoints; j++)
            {
                job.Execute();
                GrassData newData = new();
                bool valid = validPoints[0];
                Vector3 newPoint = point[0];
                newData.position = localToWorld.MultiplyPoint3x4(newPoint);

                // BRASS SOULS: máscara vazia dispensa física; CheckBox evita alocações.
                if (valid && toolSettings.paintBlockMask != 0 &&
                    Physics.CheckBox(newData.position, Vector3.one * 0.2f, Quaternion.identity, toolSettings.paintBlockMask))
                {
                    valid = false;
                }
                if (EstaEmAreaSemGrama(newData.position, areasSemGrama))
                    valid = false;
                // Limite de inclinação

                Vector3 worldNormal = selection.transform.TransformDirection(normals[0]);

                if (worldNormal.y <= (1 + toolSettings.normalLimit) && worldNormal.y >= (1 - toolSettings.normalLimit))
                {

                    if (valid)
                    {
                        newData.color = GetRandomColor();
                        newData.length = new Vector2(toolSettings.sizeWidth, toolSettings.sizeLength) * lengthWidth[0];
                        newData.normal = worldNormal;
                        generatedData.Add(newData);
                    }
                }



            }

            sizes.Dispose();
            cumulativeSizes.Dispose();
            total.Dispose();
            meshColors.Dispose();
            meshTriangles.Dispose();
            meshVertices.Dispose();
            meshNormals.Dispose();
            point.Dispose();
            lengthWidth.Dispose();
            validPoints.Dispose();
            // BRASS SOULS: libera o buffer de normais que vazava a cada geração.
            normals.Dispose();

            grassComputeScript.SetGrassPaintedDataList = generatedData;
            RebuildMesh();
        }

        else if (selection.TryGetComponent(out Terrain terrain))
        {
            // Terrain



            float meshVolume = terrain.terrainData.size.x * terrain.terrainData.size.y * terrain.terrainData.size.z;
            int numPoints = Mathf.Min(Mathf.FloorToInt(meshVolume * toolSettings.generationDensity), toolSettings.grassAmountToGenerate);
            // BRASS SOULS: acumula localmente e publica uma vez, preservando objetos e ciclos.
            var generatedData = new List<GrassData>(numPoints);
            generatedData.AddRange(grassComputeScript.SetGrassPaintedDataList);


            // BRASS SOULS: lê o alphamap completo uma vez, sem cópias por ponto.
            TerrainData terrainData = terrain.terrainData;
            float[,,] maps = terrainData.GetAlphamaps(0, 0, terrainData.alphamapWidth, terrainData.alphamapHeight);
            Matrix4x4 localToWorld = terrain.transform.localToWorldMatrix;
            for (int j = 0; j < numPoints; j++)
            {
                GrassData newData = new();
                // BRASS SOULS: validade independente da posição aceita a origem do mundo.
                bool valid = true;
                Vector3 newPoint = default;
                Vector3 newNormal = default;
                GetRandomPointOnTerrain(localToWorld, terrain, terrainData.size, ref newPoint, ref newNormal, out float fx, out float fz);
                newData.position = newPoint;

                // BRASS SOULS: máscara vazia dispensa física; CheckBox evita alocações.
                if (valid && toolSettings.paintBlockMask != 0 &&
                    Physics.CheckBox(newData.position, Vector3.one * 0.2f, Quaternion.identity, toolSettings.paintBlockMask))
                {
                    valid = false;
                }


                if (EstaEmAreaSemGrama(newData.position, areasSemGrama))
                    valid = false;

                float getFadeMap = 0;
                // Camadas do Terrain
                for (int i = 0; i < maps.GetLength(2); i++)
                {
                    float layerValue = SampleTerrainLayer(maps, fx, fz, i);
                    getFadeMap += System.Convert.ToInt32(toolSettings.layerFading[i]) * layerValue;
                    if (layerValue > toolSettings.layerBlocking[i])
                    {
                        valid = false;
                    }
                }

                if (newNormal.y <= (1 + toolSettings.normalLimit) && newNormal.y >= (1 - toolSettings.normalLimit))
                {
                    float fade = Mathf.Clamp((getFadeMap), 0, 1f);
                    newData.color = GetRandomColor();
                    newData.length = new Vector2(toolSettings.sizeWidth, toolSettings.sizeLength * fade);
                    newData.normal = newNormal;
                    if (valid)
                    {
                        generatedData.Add(newData);
                    }
                }


            }
            grassComputeScript.SetGrassPaintedDataList = generatedData;
            RebuildMesh();
        }

    }

    // BRASS SOULS: recorte por caixas orientadas, sem consumir Random.
    static bool EstaEmAreaSemGrama(Vector3 ponto, Transform[] areas)
    {
        if (areas == null) return false;
        foreach (Transform area in areas)
        {
            if (area == null) continue;
            Vector3 local = area.InverseTransformPoint(ponto);
            if (Mathf.Abs(local.x) <= 0.5f && Mathf.Abs(local.y) <= 0.5f && Mathf.Abs(local.z) <= 0.5f)
                return true;
        }
        return false;
    }

    void OnDrawGizmosSelected()
    {
        if (areasSemGrama == null) return;
        Matrix4x4 matrix = Gizmos.matrix;
        foreach (Transform area in areasSemGrama)
        {
            if (area == null) continue;
            Gizmos.matrix = area.localToWorldMatrix;
            Gizmos.DrawWireCube(Vector3.zero, Vector3.one);
        }
        Gizmos.matrix = matrix;
    }

    void RebuildMesh()
    {

        grassComputeScript.Reset();


    }

    Vector3 GetRandomColor()
    {
        Color newRandomCol = new(toolSettings.AdjustedColor.r + (Random.Range(0, 1.0f) * toolSettings.rangeR), toolSettings.AdjustedColor.g + (Random.Range(0, 1.0f) * toolSettings.rangeG), toolSettings.AdjustedColor.b + (Random.Range(0, 1.0f) * toolSettings.rangeB), 1);
        Vector3 color = new(newRandomCol.r, newRandomCol.g, newRandomCol.b);
        return color;
    }

    static float SampleTerrainLayer(float[,,] maps, float fx, float fz, int layer)
    {
        int x0 = Mathf.FloorToInt(fx);
        int z0 = Mathf.FloorToInt(fz);
        int x1 = Mathf.Min(x0 + 1, maps.GetLength(1) - 1);
        int z1 = Mathf.Min(z0 + 1, maps.GetLength(0) - 1);
        return Mathf.Lerp(
            Mathf.Lerp(maps[z0, x0, layer], maps[z0, x1, layer], fx - x0),
            Mathf.Lerp(maps[z1, x0, layer], maps[z1, x1, layer], fx - x0), fz - z0);
    }

    void GetRandomPointOnTerrain(Matrix4x4 localToWorld, Terrain terrain, Vector3 size, ref Vector3 point, ref Vector3 normal, out float fx, out float fz)
    {
        point = new Vector3(Random.Range(0, size.x), 0, Random.Range(0, size.z));
        // Coordenadas normalizadas

        float pointSizeX = (point.x / size.x);
        float pointSizeZ = (point.z / size.z);

        // BRASS SOULS: bilinear alinhado ao Terrain deixa o corte da grama seguir a borda pintada abaixo de um texel.
        fx = Mathf.Clamp(pointSizeX * (terrain.terrainData.alphamapWidth - 1), 0, terrain.terrainData.alphamapWidth - 1);
        fz = Mathf.Clamp(pointSizeZ * (terrain.terrainData.alphamapHeight - 1), 0, terrain.terrainData.alphamapHeight - 1);

        normal = terrain.terrainData.GetInterpolatedNormal(pointSizeX, pointSizeZ);
        point = localToWorld.MultiplyPoint3x4(point);
        point.y = terrain.SampleHeight(point) + terrain.GetPosition().y;
    }


    public void CalcAreas(Mesh mesh)
    {
        sizes = GetTriSizes(mesh.triangles, mesh.vertices);
        cumulativeSizes = new NativeArray<float>(sizes.Length, Allocator.Temp);
        total = new NativeArray<float>(1, Allocator.Temp);

        for (int i = 0; i < sizes.Length; i++)
        {
            total[0] += sizes[i];
            cumulativeSizes[i] = total[0];
        }
    }

    // Compila o job de forma síncrona com Burst.
    [BurstCompile(CompileSynchronously = true)]
    private struct MyJob : IJob
    {
        [ReadOnly]
        public NativeArray<float> Sizes;

        [ReadOnly]
        public NativeArray<float> Total;

        [ReadOnly]
        public NativeArray<float> CumulativeSizes;

        [ReadOnly]
        public NativeArray<Color> MeshColors;

        [ReadOnly]
        public NativeArray<Vector4> MeshVertices;

        [ReadOnly]
        public NativeArray<Vector3> MeshNormals;

        [ReadOnly]
        public NativeArray<int> MeshTriangles;

        [WriteOnly]
        public NativeArray<Vector3> Point;

        // BRASS SOULS: separa rejeição de vértices de uma posição válida na origem.
        [WriteOnly]
        public NativeArray<bool> Valid;

        [WriteOnly]
        public NativeArray<float> LengthWidth;

        [WriteOnly]
        public NativeArray<Vector3> Normals;

        public SO_GrassToolSettings.VertexColorSetting VertexColorSettings;


        public SO_GrassToolSettings.VertexColorSetting VertexFade;

        public void Execute()
        {
            Valid[0] = false;
            float randomsample = Random.value * Total[0];
            int triIndex = -1;

            for (int i = 0; i < Sizes.Length; i++)
            {
                if (randomsample <= CumulativeSizes[i])
                {
                    triIndex = i;
                    break;
                }
            }
            if (triIndex == -1)
                return;

            switch (VertexColorSettings)
            {
                case SO_GrassToolSettings.VertexColorSetting.Red:
                    if (MeshColors[MeshTriangles[triIndex * 3]].r > 0.5f)
                    {
                        return;
                    }
                    break;
                case SO_GrassToolSettings.VertexColorSetting.Green:
                    if (MeshColors[MeshTriangles[triIndex * 3]].g > 0.5f)
                    {
                        return;
                    }
                    break;
                case SO_GrassToolSettings.VertexColorSetting.Blue:
                    if (MeshColors[MeshTriangles[triIndex * 3]].b > 0.5f)
                    {
                        return;
                    }
                    break;
            }

            switch (VertexFade)
            {
                case SO_GrassToolSettings.VertexColorSetting.Red:
                    float red = MeshColors[MeshTriangles[triIndex * 3]].r;
                    float red2 = MeshColors[MeshTriangles[triIndex * 3 + 1]].r;
                    float red3 = MeshColors[MeshTriangles[triIndex * 3 + 2]].r;

                    LengthWidth[0] = 1.0f - ((red + red2 + red3) * 0.3f);
                    break;
                case SO_GrassToolSettings.VertexColorSetting.Green:
                    float green = MeshColors[MeshTriangles[triIndex * 3]].g;
                    float green2 = MeshColors[MeshTriangles[triIndex * 3 + 1]].g;
                    float green3 = MeshColors[MeshTriangles[triIndex * 3 + 2]].g;

                    LengthWidth[0] = 1.0f - ((green + green2 + green3) * 0.3f);
                    break;
                case SO_GrassToolSettings.VertexColorSetting.Blue:
                    float blue = MeshColors[MeshTriangles[triIndex * 3]].b;
                    float blue2 = MeshColors[MeshTriangles[triIndex * 3 + 1]].b;
                    float blue3 = MeshColors[MeshTriangles[triIndex * 3 + 2]].b;

                    LengthWidth[0] = 1.0f - ((blue + blue2 + blue3) * 0.3f);
                    break;
                case SO_GrassToolSettings.VertexColorSetting.None:
                    LengthWidth[0] = 1.0f;
                    break;
            }

            Vector3 a = MeshVertices[MeshTriangles[triIndex * 3]];
            Vector3 b = MeshVertices[MeshTriangles[triIndex * 3 + 1]];
            Vector3 c = MeshVertices[MeshTriangles[triIndex * 3 + 2]];

            // Coordenadas baricêntricas aleatórias
            float r = Random.value;
            float s = Random.value;

            if (r + s >= 1)
            {
                r = 1 - r;
                s = 1 - s;
            }

            Normals[0] = MeshNormals[MeshTriangles[triIndex * 3 + 1]];

            // Converte o ponto para Vector3
            Vector3 pointOnMesh = a + r * (b - a) + s * (c - a);

            Point[0] = pointOnMesh;
            Valid[0] = true;

        }
    }

    public NativeArray<float> GetTriSizes(int[] tris, Vector3[] verts)
    {
        int triCount = tris.Length / 3;
        var sizes = new NativeArray<float>(triCount, Allocator.Temp);
        for (int i = 0; i < triCount; i++)
        {
            sizes[i] = .5f * Vector3.Cross(
                verts[tris[i * 3 + 1]] - verts[tris[i * 3]],
                verts[tris[i * 3 + 2]] - verts[tris[i * 3]]).magnitude;
        }
        return sizes;
    }
}
