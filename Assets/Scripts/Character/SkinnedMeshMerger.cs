using System;
using System.Collections.Generic;
using Unity.Collections;
using UnityEngine;
using UnityEngine.Rendering;

[DisallowMultipleComponent]
public sealed class SkinnedMeshMerger : MonoBehaviour
{
    private readonly List<SkinnedMeshRenderer> mergedSources = new List<SkinnedMeshRenderer>();
    private SkinnedMeshRenderer mergedRenderer;
    private Mesh mergedMesh;

    private void Awake()
    {
        Merge();
    }

    // Ao trocar partes depois do Awake, chame Merge() novamente.
    public void Merge()
    {
        ReleaseMerge();

        var sources = new List<SkinnedMeshRenderer>();
        Material material = null;
        foreach (var source in GetComponentsInChildren<SkinnedMeshRenderer>(false))
        {
            var mesh = source.sharedMesh;
            if (!source.enabled || !source.gameObject.activeInHierarchy || mesh == null ||
                mesh.vertexCount == 0 || mesh.blendShapeCount != 0)
                continue;

            var materials = source.sharedMaterials;
            if (materials.Length != 1 || materials[0] == null ||
                (material != null && materials[0] != material))
                continue;

            var bones = source.bones;
            if (bones.Length == 0 || bones.Length != mesh.bindposes.Length ||
                Array.Exists(bones, bone => bone == null))
                continue;

            bool trianglesOnly = true;
            for (int i = 0; i < mesh.subMeshCount; i++)
                trianglesOnly &= mesh.GetTopology(i) == MeshTopology.Triangles;
            if (!trianglesOnly)
                continue;

            material = materials[0];
            sources.Add(source);
        }

        if (sources.Count < 2)
            return;

        try
        {
            mergedMesh = BuildMesh(sources, out var bones);
            var first = sources[0];
            var body = new GameObject("Merged Body") { layer = first.gameObject.layer };
            body.transform.SetParent(transform, false);
            mergedRenderer = body.AddComponent<SkinnedMeshRenderer>();
            mergedRenderer.sharedMesh = mergedMesh;
            mergedRenderer.sharedMaterial = material;
            mergedRenderer.bones = bones;
            mergedRenderer.rootBone = CommonAncestor(bones);
            mergedRenderer.localBounds = CombinedBounds(sources, mergedRenderer.rootBone);
            mergedRenderer.shadowCastingMode = first.shadowCastingMode;
            mergedRenderer.receiveShadows = first.receiveShadows;
            mergedRenderer.updateWhenOffscreen = first.updateWhenOffscreen;
            mergedRenderer.skinnedMotionVectors = first.skinnedMotionVectors;
            mergedRenderer.quality = first.quality;
            mergedRenderer.lightProbeUsage = first.lightProbeUsage;
            mergedRenderer.reflectionProbeUsage = first.reflectionProbeUsage;
            mergedRenderer.probeAnchor = first.probeAnchor;
            mergedRenderer.renderingLayerMask = first.renderingLayerMask;
            mergedRenderer.motionVectorGenerationMode = first.motionVectorGenerationMode;
            mergedRenderer.allowOcclusionWhenDynamic = first.allowOcclusionWhenDynamic;
            mergedRenderer.sortingLayerID = first.sortingLayerID;
            mergedRenderer.sortingOrder = first.sortingOrder;

            foreach (var source in sources)
            {
                mergedSources.Add(source);
                source.enabled = false;
            }

            // O Animator só enxerga os renderers registrados na inicialização.
            if (Application.isPlaying)
            {
                var animator = GetComponentInParent<Animator>();
                if (animator != null) animator.Rebind();
            }
        }
        catch (Exception exception)
        {
            ReleaseMerge();
            Debug.LogWarning($"Não foi possível mesclar as partes de {name}: {exception.Message}", this);
        }
    }

    private Mesh BuildMesh(List<SkinnedMeshRenderer> sources, out Transform[] mergedBones)
    {
        var vertices = new List<Vector3>();
        var normals = new List<Vector3>();
        var tangents = new List<Vector4>();
        var colors = new List<Color>();
        var uvs = new List<Vector4>[4];
        var hasUV = new bool[4];
        bool hasNormals = false, hasTangents = false, hasColors = false;
        foreach (var source in sources)
        {
            var mesh = source.sharedMesh;
            hasNormals |= mesh.HasVertexAttribute(VertexAttribute.Normal);
            hasTangents |= mesh.HasVertexAttribute(VertexAttribute.Tangent);
            hasColors |= mesh.HasVertexAttribute(VertexAttribute.Color);
            for (int channel = 0; channel < uvs.Length; channel++)
                hasUV[channel] |= mesh.HasVertexAttribute(VertexAttribute.TexCoord0 + channel);
        }
        for (int channel = 0; channel < uvs.Length; channel++)
            uvs[channel] = new List<Vector4>();

        var indices = new List<int>();
        var bones = new List<Transform>();
        var bindposes = new List<Matrix4x4>();
        var boneIndices = new Dictionary<Transform, int>();
        var counts = new List<byte>();
        var weights = new List<BoneWeight1>();

        foreach (var source in sources)
        {
            var original = source.sharedMesh;
            var mesh = original.isReadable ? original : ReadGpuMesh(original);
            try
            {
                int offset = vertices.Count;
                var toMerged = transform.worldToLocalMatrix * source.transform.localToWorldMatrix;
                var toSource = toMerged.inverse;
                var normalMatrix = toSource.transpose;
                bool mirrored = toMerged.determinant < 0f;
                var positions = mesh.vertices;
                var sourceNormals = mesh.normals;
                var sourceTangents = mesh.tangents;
                var sourceColors = mesh.colors;
                for (int i = 0; i < mesh.vertexCount; i++)
                {
                    vertices.Add(toMerged.MultiplyPoint3x4(positions[i]));
                    if (hasNormals)
                        normals.Add(sourceNormals.Length == 0 ? Vector3.zero :
                            normalMatrix.MultiplyVector(sourceNormals[i]).normalized);
                    if (hasTangents)
                    {
                        var tangent = sourceTangents.Length == 0 ? new Vector4(1f, 0f, 0f, 1f) : sourceTangents[i];
                        var direction = toMerged.MultiplyVector(new Vector3(tangent.x, tangent.y, tangent.z)).normalized;
                        tangents.Add(new Vector4(direction.x, direction.y, direction.z, mirrored ? -tangent.w : tangent.w));
                    }
                    if (hasColors)
                        colors.Add(sourceColors.Length == 0 ? Color.white : sourceColors[i]);
                }
                var sourceUVs = new List<Vector4>();
                for (int channel = 0; channel < uvs.Length; channel++)
                {
                    if (!hasUV[channel])
                        continue;
                    mesh.GetUVs(channel, sourceUVs);
                    for (int i = 0; i < mesh.vertexCount; i++)
                        uvs[channel].Add(sourceUVs.Count == 0 ? Vector4.zero : sourceUVs[i]);
                }
                for (int submesh = 0; submesh < mesh.subMeshCount; submesh++)
                {
                    var triangles = mesh.GetTriangles(submesh);
                    for (int i = 0; i < triangles.Length; i += 3)
                    {
                        indices.Add(offset + triangles[i]);
                        indices.Add(offset + triangles[i + (mirrored ? 2 : 1)]);
                        indices.Add(offset + triangles[i + (mirrored ? 1 : 2)]);
                    }
                }

                var sourceBones = source.bones;
                var sourceBindposes = original.bindposes;
                var remap = new int[sourceBones.Length];
                for (int i = 0; i < sourceBones.Length; i++)
                {
                    // A bindpose de origem também precisa acompanhar a mudança de espaço dos vértices.
                    var bindpose = sourceBindposes[i] * toSource;
                    if (!boneIndices.TryGetValue(sourceBones[i], out int index))
                    {
                        index = bones.Count;
                        boneIndices.Add(sourceBones[i], index);
                        bones.Add(sourceBones[i]);
                        bindposes.Add(bindpose);
                    }
                    else if (!SameBindpose(bindposes[index], bindpose))
                        throw new InvalidOperationException($"Bindposes incompatíveis para {sourceBones[i].name}.");
                    remap[i] = index;
                }

                var sourceCounts = mesh.GetBonesPerVertex();
                var sourceWeights = mesh.GetAllBoneWeights();
                if (sourceCounts.Length != mesh.vertexCount)
                    throw new InvalidOperationException($"Pesos ausentes em {source.name}.");
                for (int i = 0; i < sourceCounts.Length; i++)
                    counts.Add(sourceCounts[i]);
                for (int i = 0; i < sourceWeights.Length; i++)
                {
                    var weight = sourceWeights[i];
                    weight.boneIndex = remap[weight.boneIndex];
                    weights.Add(weight);
                }
            }
            finally
            {
                if (mesh != original)
                    ReleaseObject(mesh);
            }
        }

        var result = new Mesh { name = "Merged Body", indexFormat = vertices.Count > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
        try
        {
            result.SetVertices(vertices);
            if (hasNormals) result.SetNormals(normals);
            if (hasTangents) result.SetTangents(tangents);
            if (hasColors) result.SetColors(colors);
            for (int channel = 0; channel < uvs.Length; channel++)
                if (hasUV[channel]) result.SetUVs(channel, uvs[channel]);
            result.SetTriangles(indices, 0);
            result.bindposes = bindposes.ToArray();
            using (var nativeCounts = new NativeArray<byte>(counts.ToArray(), Allocator.Temp))
            using (var nativeWeights = new NativeArray<BoneWeight1>(weights.ToArray(), Allocator.Temp))
                result.SetBoneWeights(nativeCounts, nativeWeights);
            mergedBones = bones.ToArray();
            return result;
        }
        catch
        {
            ReleaseObject(result);
            throw;
        }
    }

    // Os modelos Synty não são legíveis pela CPU no build; copie os buffers sem alterar o importador.
    private static Mesh ReadGpuMesh(Mesh source)
    {
        var result = new Mesh();
        var dataArray = Mesh.AllocateWritableMeshData(1);
        try
        {
            var data = dataArray[0];
            data.SetVertexBufferParams(source.vertexCount, source.GetVertexAttributes());
            for (int stream = 0; stream < source.vertexBufferCount; stream++)
            {
                using (var buffer = source.GetVertexBuffer(stream))
                {
                    var bytes = new byte[buffer.count * buffer.stride];
                    buffer.GetData(bytes);
                    data.GetVertexData<byte>(stream).CopyFrom(bytes);
                }
            }
            using (var buffer = source.GetIndexBuffer())
            {
                int indexSize = source.indexFormat == IndexFormat.UInt16 ? 2 : 4;
                data.SetIndexBufferParams(buffer.count * buffer.stride / indexSize, source.indexFormat);
                var bytes = new byte[buffer.count * buffer.stride];
                buffer.GetData(bytes);
                data.GetIndexData<byte>().CopyFrom(bytes);
            }
            data.subMeshCount = source.subMeshCount;
            for (int i = 0; i < source.subMeshCount; i++)
                data.SetSubMesh(i, source.GetSubMesh(i), MeshUpdateFlags.DontRecalculateBounds);
        }
        catch
        {
            dataArray.Dispose();
            ReleaseObject(result);
            throw;
        }
        try
        {
            Mesh.ApplyAndDisposeWritableMeshData(dataArray, result);
            return result;
        }
        catch
        {
            ReleaseObject(result);
            throw;
        }
    }

    private static bool SameBindpose(Matrix4x4 a, Matrix4x4 b)
    {
        for (int i = 0; i < 16; i++)
            if (Mathf.Abs(a[i] - b[i]) > 0.0001f * Mathf.Max(1f, Mathf.Abs(a[i]), Mathf.Abs(b[i])))
                return false;
        return true;
    }

    private static Transform CommonAncestor(Transform[] bones)
    {
        var root = bones[0];
        for (int i = 1; i < bones.Length; i++)
            while (root != null && bones[i] != root && !bones[i].IsChildOf(root))
                root = root.parent;
        return root;
    }

    private Bounds CombinedBounds(List<SkinnedMeshRenderer> sources, Transform root)
    {
        var toRoot = root != null ? root.worldToLocalMatrix : transform.worldToLocalMatrix;
        var bounds = new Bounds();
        bool initialized = false;
        foreach (var source in sources)
        {
            // Os bounds de uma SMR com rootBone estão no espaço desse bone, não no da malha.
            var toMerged = toRoot * (source.rootBone != null ? source.rootBone.localToWorldMatrix : source.transform.localToWorldMatrix);
            var sourceBounds = source.localBounds;
            for (int corner = 0; corner < 8; corner++)
            {
                var point = sourceBounds.center + Vector3.Scale(sourceBounds.extents,
                    new Vector3((corner & 1) == 0 ? -1f : 1f, (corner & 2) == 0 ? -1f : 1f, (corner & 4) == 0 ? -1f : 1f));
                point = toMerged.MultiplyPoint3x4(point);
                if (!initialized)
                {
                    bounds = new Bounds(point, Vector3.zero);
                    initialized = true;
                }
                else bounds.Encapsulate(point);
            }
        }
        return bounds;
    }

    private void OnDestroy()
    {
        if (mergedMesh != null) ReleaseObject(mergedMesh);
    }

    private void ReleaseMerge()
    {
        bool hadMergedRenderer = mergedRenderer != null;
        foreach (var source in mergedSources)
            if (source != null) source.enabled = true;
        mergedSources.Clear();
        if (mergedRenderer != null)
        {
            mergedRenderer.enabled = false;
            mergedRenderer.gameObject.SetActive(false);
            ReleaseObject(mergedRenderer.gameObject);
        }
        if (mergedMesh != null) ReleaseObject(mergedMesh);
        mergedRenderer = null;
        mergedMesh = null;

        if (hadMergedRenderer && Application.isPlaying)
        {
            var animator = GetComponentInParent<Animator>();
            if (animator != null) animator.Rebind();
        }
    }

    private static void ReleaseObject(UnityEngine.Object target)
    {
        if (Application.isPlaying) Destroy(target);
        else DestroyImmediate(target);
    }
}
