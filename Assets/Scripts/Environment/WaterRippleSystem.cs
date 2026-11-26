using System.Collections.Generic;
using StylizedWater3;
using UnityEngine;
using UnityEngine.Rendering;

/// <summary>
/// Anéis de ondulação na água (tutorial "Interactive Water" da Minions Art) em volta de todo CharacterManager dentro dela.
/// Os anéis são carimbados por CommandBuffer numa RT vista de cima que segue a câmera; o ForwardPass do Stylized Water 3
/// lê essa RT (WaterRipples.hlsl) e desenha o anel como espuma de interseção. Puramente visual e local; não passa pela rede.
/// </summary>
[DisallowMultipleComponent]
public class WaterRippleSystem : MonoBehaviour
{
    const int MaxRipples = 256;
    static readonly int RippleRTId = Shader.PropertyToID("_BrassRippleRT");
    static readonly int RippleAreaId = Shader.PropertyToID("_BrassRippleArea");
    static readonly int StampVPId = Shader.PropertyToID("_BrassRippleStampVP");
    static readonly int RippleGlowId = Shader.PropertyToID("_BrassRippleGlow");

    [SerializeField, Tooltip("Material do carimbo (Hidden/BrassSouls/Water Ripple Stamp).")]
    Material stampMaterial;
    [SerializeField, Min(64), Tooltip("Resolução da textura de ondas.")]
    int resolution = 512;
    [SerializeField, Min(1f), Tooltip("Meia largura, em metros, da área coberta em volta da câmera (tamanho ortográfico do tutorial).")]
    float halfSize = 15f;
    [SerializeField, Range(0f, 1f), Tooltip("Corte do anel: acima deste valor vira espuma.")]
    float cutoff = 0.4f;
    [SerializeField, Min(0f), Tooltip("Brilho próprio do anel (emissão), para ler à noite. 0 = só espuma iluminada.")]
    float glow = 0.35f;
    [SerializeField, Min(0.05f), Tooltip("Metros andados entre um anel e outro.")]
    float spacing = 0.25f;
    [SerializeField, Min(0.05f), Tooltip("Segundos entre anéis com o personagem parado.")]
    float idleInterval = 0.66f;
    [SerializeField, Tooltip("Vida de cada anel em segundos (mín., máx.).")]
    Vector2 lifetime = new Vector2(2f, 3f);
    [SerializeField, Tooltip("Diâmetro final do anel em metros (mín., máx.).")]
    Vector2 size = new Vector2(3f, 4f);
    [SerializeField, Tooltip("Tamanho ao longo da vida, como fração do diâmetro final.")]
    AnimationCurve sizeOverLife = new AnimationCurve(
        new Keyframe(0f, 0.07f), new Keyframe(0.07f, 0.15f), new Keyframe(0.76f, 0.62f), new Keyframe(1f, 1f));
    [SerializeField, Tooltip("Intensidade ao longo da vida.")]
    AnimationCurve alphaOverLife = new AnimationCurve(
        new Keyframe(0f, 0f), new Keyframe(0.05f, 1f), new Keyframe(0.45f, 1f), new Keyframe(1f, 0f));
    [SerializeField, Min(0f), Tooltip("Pés até esta profundidade abaixo da superfície ainda geram anéis.")]
    float maxDepth = 2f;
    [SerializeField, Min(0f), Tooltip("Pés até esta altura acima da superfície ainda geram anéis.")]
    float surfaceMargin = 0.25f;

    struct Ripple
    {
        public Vector2 position;
        public float birth, life, diameter, rotation;
    }

    class Tracked
    {
        public Vector2 lastPosition;
        public float distance, lastEmit;
        public bool inWater;
    }

    // shortcut: buffer circular fixo; com muitos personagens correndo na água os anéis mais antigos somem antes da hora. Aumentar MaxRipples se aparecer.
    readonly Ripple[] ripples = new Ripple[MaxRipples];
    int nextRipple;
    readonly Dictionary<CharacterManager, Tracked> characters = new Dictionary<CharacterManager, Tracked>();
    readonly List<CharacterManager> removeBuffer = new List<CharacterManager>();
    float nextRefresh;

    RenderTexture rt;
    Mesh mesh;
    CommandBuffer cmd;
    readonly List<Vector3> vertices = new List<Vector3>();
    readonly List<Vector2> uvs = new List<Vector2>();
    readonly List<Color> colors = new List<Color>();
    readonly List<int> indices = new List<int>();

    void Awake()
    {
        // Servidor dedicado não desenha nada.
        if (SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null) enabled = false;
    }

    void LateUpdate()
    {
        float now = Time.time;
        if (now >= nextRefresh) RefreshCharacters(now);
        foreach (KeyValuePair<CharacterManager, Tracked> pair in characters) UpdateCharacter(pair.Key, pair.Value, now);

        // A câmera do jogo não tem a tag MainCamera; Camera.main só serve fora do gameplay.
        Camera cam = PlayerCamera.instance != null ? PlayerCamera.instance.cameraObject : Camera.main;
        if (cam == null) return;

        Vector3 forward = cam.transform.forward;
        forward.y = 0f;
        Vector3 center = cam.transform.position + forward.normalized * (halfSize * 0.5f);
        float texel = 2f * halfSize / resolution; // centro preso ao texel para o anel não tremer
        RenderRipples(new Vector2(Mathf.Round(center.x / texel) * texel, Mathf.Round(center.z / texel) * texel), now);
    }

    void OnDisable()
    {
        Shader.SetGlobalVector(RippleAreaId, Vector4.zero);
        if (rt != null) rt.Release();
        Free(rt);
        Free(mesh);
        cmd?.Release();
        rt = null;
        mesh = null;
        cmd = null;
    }

    void RefreshCharacters(float now)
    {
        nextRefresh = now + 1f;
        removeBuffer.Clear();
        foreach (CharacterManager character in characters.Keys)
            if (character == null) removeBuffer.Add(character);
        foreach (CharacterManager character in removeBuffer) characters.Remove(character);

        foreach (CharacterManager character in FindObjectsByType<CharacterManager>(FindObjectsSortMode.None))
            if (!characters.ContainsKey(character))
                characters.Add(character, new Tracked { lastPosition = XZ(character.transform.position), lastEmit = float.NegativeInfinity });
    }

    void UpdateCharacter(CharacterManager character, Tracked state, float now)
    {
        if (character == null || !character.isActiveAndEnabled || character.isDead.Value)
        {
            state.inWater = false;
            return;
        }

        Vector3 feet = character.transform.position;
        Vector2 position = XZ(feet);
        if (!TryGetSurface(feet, out float surfaceY))
        {
            state.inWater = false;
            state.lastPosition = position;
            return;
        }

        state.distance += Vector2.Distance(position, state.lastPosition);
        state.lastPosition = position;
        bool emit = !state.inWater || state.distance >= spacing || now - state.lastEmit >= idleInterval;
        state.inWater = true;
        if (!emit) return;

        state.distance = Mathf.Min(Mathf.Max(0f, state.distance - spacing), spacing);
        state.lastEmit = now;
        Emit(new Vector3(feet.x, surfaceY, feet.z), now);
    }

    bool TryGetSurface(Vector3 feet, out float surfaceY)
    {
        foreach (WaterObject water in WaterObject.Instances)
        {
            if (water == null || water.meshFilter == null || water.meshRenderer == null || !water.meshRenderer.enabled) continue;
            Mesh shared = water.meshFilter.sharedMesh;
            if (shared == null) continue;

            // Só água plana e horizontal (rio, tanques); cascatas ficam de fora.
            Transform t = water.transform;
            if (shared.bounds.size.y * Mathf.Abs(t.lossyScale.y) >= 0.5f || Vector3.Dot(t.up, Vector3.up) <= 0.95f) continue;

            Bounds b = water.meshRenderer.bounds;
            if (feet.x < b.min.x || feet.x > b.max.x || feet.z < b.min.z || feet.z > b.max.z) continue;

            float y = t.TransformPoint(shared.bounds.center).y;
            if (feet.y >= y - maxDepth && feet.y <= y + surfaceMargin)
            {
                surfaceY = y;
                return true;
            }
        }

        surfaceY = 0f;
        return false;
    }

    void Emit(Vector3 position, float now)
    {
        ripples[nextRipple] = new Ripple
        {
            position = new Vector2(position.x, position.z),
            birth = now,
            life = Random.Range(lifetime.x, lifetime.y),
            diameter = Random.Range(size.x, size.y),
            rotation = Random.Range(0f, 2f * Mathf.PI),
        };
        nextRipple = (nextRipple + 1) % MaxRipples;
    }

    void RenderRipples(Vector2 centerXZ, float now)
    {
        if (stampMaterial == null) return;

        vertices.Clear();
        uvs.Clear();
        colors.Clear();
        indices.Clear();
        for (int i = 0; i < MaxRipples; i++)
        {
            Ripple r = ripples[i];
            float t = (now - r.birth) / r.life;
            if (!(t >= 0f && t < 1f)) continue; // morto, futuro ou vazio (vida 0 dá NaN)

            float half = r.diameter * sizeOverLife.Evaluate(t) * 0.5f;
            Vector3 ax = new Vector3(Mathf.Cos(r.rotation), Mathf.Sin(r.rotation), 0f) * half;
            Vector3 ay = new Vector3(-ax.y, ax.x, 0f);
            Vector3 c = new Vector3(r.position.x - centerXZ.x, r.position.y - centerXZ.y, 0f);
            Color color = new Color(1f, 1f, 1f, alphaOverLife.Evaluate(t));

            int v = vertices.Count;
            vertices.Add(c - ax - ay);
            vertices.Add(c + ax - ay);
            vertices.Add(c + ax + ay);
            vertices.Add(c - ax + ay);
            uvs.Add(new Vector2(0f, 0f));
            uvs.Add(new Vector2(1f, 0f));
            uvs.Add(new Vector2(1f, 1f));
            uvs.Add(new Vector2(0f, 1f));
            for (int k = 0; k < 4; k++) colors.Add(color);
            indices.Add(v);
            indices.Add(v + 1);
            indices.Add(v + 2);
            indices.Add(v);
            indices.Add(v + 2);
            indices.Add(v + 3);
        }

        // Ninguém na água: o shader do rio pula a amostragem e nada é desenhado.
        if (vertices.Count == 0)
        {
            Shader.SetGlobalVector(RippleAreaId, Vector4.zero);
            return;
        }

        if (rt == null)
        {
            rt = new RenderTexture(resolution, resolution, 0, RenderTextureFormat.ARGBHalf)
            {
                name = "BrassRippleRT",
                wrapMode = TextureWrapMode.Clamp,
                filterMode = FilterMode.Bilinear,
                useMipMap = false,
            };
            rt.Create();
            mesh = new Mesh { name = "BrassRipples" };
            mesh.MarkDynamic();
            cmd = new CommandBuffer { name = "Brass Water Ripples" };
        }

        mesh.Clear();
        mesh.SetVertices(vertices);
        mesh.SetUVs(0, uvs);
        mesh.SetColors(colors);
        mesh.SetTriangles(indices, 0);

        cmd.Clear();
        cmd.SetRenderTarget(rt);
        cmd.ClearRenderTarget(false, true, Color.clear);
        cmd.SetGlobalMatrix(StampVPId, GL.GetGPUProjectionMatrix(Matrix4x4.Ortho(-halfSize, halfSize, -halfSize, halfSize, -1f, 1f), true));
        cmd.DrawMesh(mesh, Matrix4x4.identity, stampMaterial, 0, 0);
        Graphics.ExecuteCommandBuffer(cmd);

        Shader.SetGlobalTexture(RippleRTId, rt);
        Shader.SetGlobalFloat(RippleGlowId, glow);
        Shader.SetGlobalVector(RippleAreaId, new Vector4(centerXZ.x, centerXZ.y, halfSize, cutoff));
    }

    static Vector2 XZ(Vector3 v) => new Vector2(v.x, v.z);

    static void Free(Object o)
    {
        if (o == null) return;
        if (Application.isPlaying) Destroy(o);
        else DestroyImmediate(o);
    }
}
