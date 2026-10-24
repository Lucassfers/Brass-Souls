using UnityEngine;
using UnityEngine.UI;

namespace BrassSouls.UI
{
    /// <summary>
    /// Ether "soul" smoke of the title logo, simulated live on the GPU: one continuous fluid whose only source is
    /// the blue inlay of the blade. Each step is one Blit with Hidden/BrassSouls/Ether Smoke Sim (curl-noise flow,
    /// buoyancy, peel-off, clamped cubic advection); the density texture is shown by a RawImage whose material
    /// (BrassSouls/UI/Ether Smoke) turns it into light. Cosmetic and local only: unscaled time, fixed step rate.
    /// </summary>
    public sealed class BrassSoulSmoke : MonoBehaviour
    {
        [Header("Output")]
        public RawImage smoke;
        public Shader simulation;

        [Header("Resolution")]
        [Tooltip("Texels across the smoke rect; the height follows its aspect.")]
        [Range(64, 512)] public int resolution = 256;
        [Tooltip("Simulation steps per second.")]
        [Range(10, 60)] public float stepRate = 30;

        [Header("Source: the blue inlay, normalised to this rect")]
        public float lineX = .5f;
        public float lineTop = .65f, lineBottom = .03f;
        [Tooltip("Below this height the inlay dims toward the tip, and so does the smoke.")]
        public float fadeFrom = .2f;
        [Tooltip("Width of the emitting line, logical units.")]
        public float lineWidth = .9f;

        [Header("Flow (logical units, seconds)")]
        [Tooltip("Smoke released per second along the inlay.")]
        public float emission = 1.7f;
        [Tooltip("0 = the inlay smokes evenly; 1 = only in breaths and puffs.")]
        [Range(0, 1)] public float breathing = .7f;
        public float buoyancy = 24;
        [Tooltip("Sideways push right next to the blade, so the smoke peels off both faces.")]
        public float peel = 7;
        [Tooltip("How far from the blade the sideways push reaches, logical units.")]
        public float peelReach = 16;
        [Tooltip("Speed of the swirls, logical units per second.")]
        public float turbulence = 32;
        [Tooltip("Size of the swirls, logical units.")]
        public float eddySize = 14;
        [Tooltip("Turbulence left right beside the inlay (0 = perfectly smooth, 1 = as wild as anywhere).")]
        [Range(0, 1)] public float laminar = .15f;
        [Range(0, 3)] public float dissipation = .8f;
        public int seed = 7;

        RenderTexture front, back;
        Material material;
        float accumulator, time;

        static readonly int SizeId = Shader.PropertyToID("_Size"), TimeId = Shader.PropertyToID("_SimTime"),
            DtId = Shader.PropertyToID("_Dt"), LineId = Shader.PropertyToID("_Line"),
            EmissionId = Shader.PropertyToID("_Emission"), BreathingId = Shader.PropertyToID("_Breathing"),
            LineWidthId = Shader.PropertyToID("_LineWidth"), BuoyancyId = Shader.PropertyToID("_Buoyancy"),
            PeelId = Shader.PropertyToID("_Peel"), PeelReachId = Shader.PropertyToID("_PeelReach"), TurbulenceId = Shader.PropertyToID("_Turbulence"),
            EddyId = Shader.PropertyToID("_EddySize"), LaminarId = Shader.PropertyToID("_Laminar"),
            DissipationId = Shader.PropertyToID("_Dissipation"), SeedId = Shader.PropertyToID("_Seed");

        void OnEnable()
        {
            if (!smoke || !simulation || !simulation.isSupported) { enabled = false; return; }
            var size = ((RectTransform)transform).rect.size;
            int width = resolution, height = Mathf.Max(2, Mathf.RoundToInt(resolution * size.y / Mathf.Max(1, size.x)));
            front = Create(width, height);
            back = Create(width, height);
            material = new Material(simulation) { hideFlags = HideFlags.HideAndDontSave };
            accumulator = 0;
            smoke.texture = front;
            smoke.color = Color.white;
        }

        void OnDisable()
        {
            if (smoke) { smoke.texture = null; smoke.color = Color.clear; }
            Release(ref front);
            Release(ref back);
            if (material) DestroyImmediate(material);
        }

        void Update()
        {
            accumulator += Time.unscaledDeltaTime;
            float dt = 1 / stepRate;
            int steps = 0;
            while (accumulator >= dt && steps < 3)
            {
                // Wrapped so the noise keeps its precision on a title screen left open for hours.
                time = Mathf.Repeat(time + dt, 600);
                Step(dt);
                accumulator -= dt;
                steps++;
            }
            accumulator = Mathf.Min(accumulator, dt); // never spiral after a hitch
            if (steps > 0) smoke.texture = front;
        }

        void Step(float dt)
        {
            var size = ((RectTransform)transform).rect.size;
            material.SetVector(SizeId, size);
            material.SetFloat(TimeId, time);
            material.SetFloat(DtId, dt);
            material.SetVector(LineId, new Vector4(lineX * size.x, lineBottom * size.y, lineTop * size.y, fadeFrom * size.y));
            material.SetFloat(EmissionId, emission);
            material.SetFloat(BreathingId, breathing);
            material.SetFloat(LineWidthId, lineWidth);
            material.SetFloat(BuoyancyId, buoyancy);
            material.SetFloat(PeelId, peel);
            material.SetFloat(PeelReachId, Mathf.Max(1, peelReach));
            material.SetFloat(TurbulenceId, turbulence);
            material.SetFloat(EddyId, Mathf.Max(1, eddySize));
            material.SetFloat(LaminarId, laminar);
            material.SetFloat(DissipationId, dissipation);
            material.SetFloat(SeedId, seed * .1173f);
            Graphics.Blit(front, back, material);
            (front, back) = (back, front);
        }

        static RenderTexture Create(int width, int height)
        {
            var format = SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.RHalf) ? RenderTextureFormat.RHalf : RenderTextureFormat.ARGBHalf;
            // Mips give the display shader its soft glow for free.
            var texture = new RenderTexture(width, height, 0, format)
            {
                name = "Soul Smoke", useMipMap = true, autoGenerateMips = true,
                filterMode = FilterMode.Trilinear, wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave
            };
            texture.Create();
            var active = RenderTexture.active;
            RenderTexture.active = texture;
            GL.Clear(false, true, Color.clear);
            RenderTexture.active = active;
            return texture;
        }

        static void Release(ref RenderTexture texture)
        {
            if (!texture) return;
            texture.Release();
            DestroyImmediate(texture);
            texture = null;
        }
    }
}
