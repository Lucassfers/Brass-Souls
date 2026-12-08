#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

// Aplica Critical Strike remastered; Parry_01 e Parry_Land_01 permanecem como estão.
// Rodar DEPOIS de "Brass Souls/Combate/Configurar Stance e Riposte" (que cria os estados e troca
// o Get_Up_01 pelo clipe provisório). É idempotente: pode ser rodado de novo sem duplicar nada.
public static class ParryRiposteAnimationSetup
{
    const string Controllers = "Assets/Data/Animator Controllers/";
    const string PlayerFolder = "Assets/Art/Animations/Player/Combat/";
    const string OverrideFolder = "Assets/Art/Animations/_Controller";
    const string AvatarModel = "Assets/Synty/PolygonFantasyHeroCharacters/Models/ModularCharacters.fbx";
    // FBX do pacote importado pelo usuário; usam o avatar do próprio pacote (ADC), não o do ModularCharacters.
    const string SoulsFolder = "Assets/animations/Souls-like Essentials/";
    const string SoulsAvatar = SoulsFolder + "ADC.fbx";
    const string CriticalFolder = "Assets/Addons/Nephilite Studios/Straight Sword Animation Set/Animations/Straight Sword Animations/Nephilim Animations (Remastered)/Straight Sword Critical Strike/";
    const string MeasurementPath = ".boss/relatorios/86-medida.txt";
    const float FramesPerSecond = 30f;
    const string UpperBodyLayer = "Upperbody Override";
    const string UndoName = "Aplicar Animações Parry e Riposte";

    // Quadros relativos ao início do take; impacto medido pela desaceleração da mão e tranco no peito.
    const int ImpactFrame = 22;
    const int RipostableFrame = 12;
    const float ParriedExitTime = 1f;

    sealed class ClipSpec
    {
        public string path, name;
        public float firstFrame, lastFrame;
        public bool bakeXZ;
        // false = "Based Upon: Center of Mass": o corpo começa em cima do transform do personagem.
        public bool keepOriginalXZ = true;
        public string avatarModel = AvatarModel;
        public AnimationEvent[] events = Array.Empty<AnimationEvent>();
    }

    static readonly ClipSpec Parry = new ClipSpec { path = PlayerFolder + "Parry_01.fbx", name = "Parry_01", lastFrame = 26, bakeXZ = true };
    static readonly ClipSpec ParryLand = new ClipSpec { path = SoulsFolder + "Parry_Parry.FBX", avatarModel = SoulsAvatar, name = "Parry_Land_01", lastFrame = 30, bakeXZ = true };
    static readonly ClipSpec Riposte = new ClipSpec { path = CriticalFolder + "core_main_riposte_01.fbx", name = "Riposte_01", bakeXZ = true, keepOriginalXZ = false };
    // Riposte_01: o take foi gravado com o ator ~1 m atrás da origem; com "Original" o corpo era desenhado
    // 1 m atrás do CharacterController e a espada não alcançava a vítima. Center of Mass recentraliza.
    static readonly ClipSpec Riposted = new ClipSpec { path = CriticalFolder + "core_main_riposte_victim_01.fbx", name = "Riposted_01", bakeXZ = false };
    // Clipe próprio (o Stance_Break_01 continua no StunnedLoop com o som de quebra de postura).
    // Sem PlayStanceBreakSoundFX: no parry quem toca o som é o jogador (PlayParrySoundFX).
    static readonly ClipSpec Parried = new ClipSpec { path = CriticalFolder + "core_main_stance_broken_f_01.fbx", name = "Parried_01", bakeXZ = false };
    static readonly ClipSpec GetUp = new ClipSpec { path = CriticalFolder + "core_main_riposte_getup_01.fbx", name = "Get_Up_01", bakeXZ = false };
    static readonly ClipSpec RiposteDeath = new ClipSpec { path = CriticalFolder + "core_riposte_death_01.fbx", name = "Riposte_Death_01", bakeXZ = false };
    static readonly ClipSpec[] Remastered = { Riposte, Riposted, GetUp, Parried, RiposteDeath };

    // Lê a duração integral do take; não herda o recorte do antigo Parry_Stabbed.
    static void PrepareSpecs()
    {
        foreach (var spec in Remastered)
        {
            var importer = AssetImporter.GetAtPath(spec.path) as ModelImporter;
            Require(importer != null && importer.defaultClipAnimations.Length == 1, "Esperado um take: " + spec.path);
            var take = importer.defaultClipAnimations[0];
            spec.firstFrame = take.firstFrame;
            spec.lastFrame = take.lastFrame;
            Require(spec.lastFrame > spec.firstFrame, "Take vazio: " + spec.path);
            Require(importer.sourceAvatar != null && importer.sourceAvatar.isHuman, "Avatar do pacote ausente: " + spec.path);
            spec.avatarModel = AssetDatabase.GetAssetPath(importer.sourceAvatar);
        }
        Riposted.events = new[] { FrameEvent("ApplyCriticalDamage", ImpactFrame, Riposted) };
        Parried.events = new[] { FrameEvent("EnableIsRipostable", RipostableFrame, Parried) };
    }

    static AnimationEvent FrameEvent(string name, int frame, ClipSpec spec)
    {
        Require(frame > 0 && frame < spec.lastFrame - spec.firstFrame, "Evento fora do take: " + spec.name);
        // ModelImporter usa tempo normalizado; AnimationClip em memória usa segundos.
        return new AnimationEvent { functionName = name, time = frame / (spec.lastFrame - spec.firstFrame) };
    }

    sealed class Location
    {
        public AnimatorState state;
        public AnimatorStateMachine machine;
        public string path;
    }

    struct PoseSample
    {
        public Vector3 root, hips, hand, chest;
        public Quaternion rootRotation, hipsRotation, handRotation;
    }

    [MenuItem("Tools/Brass Souls/Animações/Render riposte remastered")]
    public static void RenderRemastered()
    {
        RenderRemastered(false);
    }

    [MenuItem("Tools/Brass Souls/Animações/Resolver deslocamento riposte")]
    public static void ResolveRiposteOffset()
    {
        RenderRemastered(true);
    }

    static void RenderRemastered(bool solveOffset)
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling || AnimationMode.InAnimationMode())
        {
            Debug.LogError("Render: saia do Play/preview de animação e espere compilar.");
            return;
        }

        PreviewRenderUtility preview = null;
        var temporary = new List<Object>();
        bool animationMode = false;
        try
        {
            PrepareSpecs();
            const string modelPath = "Assets/Addons/Nephilite Studios/Straight Sword Animation Set/Models/Md_Char_Low_Poly_Man.fbx";
            Require(Riposte.avatarModel == modelPath && Riposted.avatarModel == modelPath,
                "Render requer o modelo dono do avatar Md_Char_Low_Poly_Man para os dois clipes.");
            string folder = Path.GetFullPath(Path.Combine(Application.dataPath, "..", ".boss/renders/riposte"));
            Directory.CreateDirectory(folder);
            // Cinco PNGs 1800x900, mais margem para os buffers temporários.
            Require(new DriveInfo(Path.GetPathRoot(folder)).AvailableFreeSpace > 64L * 1024 * 1024,
                "Render requer ao menos 64 MiB livres no disco de destino.");

            preview = new PreviewRenderUtility();
            preview.camera.orthographic = true;
            preview.camera.clearFlags = CameraClearFlags.SolidColor;
            preview.camera.backgroundColor = new Color(0.18f, 0.19f, 0.21f);
            preview.camera.nearClipPlane = 0.01f;
            preview.camera.farClipPlane = 50;
            preview.ambientColor = new Color(0.4f, 0.4f, 0.4f);
            preview.lights[0].type = LightType.Directional;
            preview.lights[0].intensity = 1.2f;
            preview.lights[0].transform.rotation = Quaternion.Euler(40, 25, 0);
            preview.lights[1].intensity = 0.6f;
            preview.lights[1].transform.rotation = Quaternion.Euler(320, 210, 0);

            var attackerRoot = new GameObject("Atacante — eixos do jogo") { hideFlags = HideFlags.HideAndDontSave };
            preview.AddSingleGO(attackerRoot);
            var victimRoot = new GameObject("Vítima — origem +Z") { hideFlags = HideFlags.HideAndDontSave };
            preview.AddSingleGO(victimRoot);
            var attacker = CreateRenderActor(Riposte, attackerRoot.transform, temporary);
            var victim = CreateRenderActor(Riposted, victimRoot.transform, temporary);
            var attackerMaterial = CreateRenderMaterial(new Color(0.3f, 0.6f, 0.85f), temporary);
            var victimMaterial = CreateRenderMaterial(new Color(0.85f, 0.5f, 0.3f), temporary);
            foreach (var actor in new[] { attacker, victim })
                foreach (var renderer in actor.GetComponentsInChildren<Renderer>())
                    renderer.sharedMaterials = Enumerable.Repeat(actor == attacker ? attackerMaterial : victimMaterial,
                        renderer.sharedMaterials.Length).ToArray();

            AnimationMode.StartAnimationMode();
            animationMode = true;
            SampleRenderPair(attacker, victim, temporary, ImpactFrame);

            var hand = attacker.GetBoneTransform(HumanBodyBones.RightHand);
            var forearm = attacker.GetBoneTransform(HumanBodyBones.RightLowerArm);
            Require(hand != null && forearm != null, "Braço direito ausente no atacante.");
            // Referência permitida: lâmina de 0,9 m seguindo cotovelo -> mão, sem supor os eixos do FBX da espada.
            var blade = GameObject.CreatePrimitive(PrimitiveType.Cube);
            blade.name = "Referência de lâmina — 0,9 m";
            blade.hideFlags = HideFlags.HideAndDontSave;
            preview.AddSingleGO(blade);
            Object.DestroyImmediate(blade.GetComponent<Collider>());
            // Definir em espaço global antes de parentear preserva 0,9 m mesmo com escala no rig.
            blade.transform.localScale = new Vector3(0.025f, 0.025f, 0.9f);
            blade.transform.SetParent(hand, true);
            UpdateRenderBlade(blade.transform, hand, forearm);
            blade.GetComponent<Renderer>().sharedMaterial = CreateRenderMaterial(new Color(0.95f, 0.95f, 0.7f), temporary);

            // O wrapper representa o CharacterManager; o filho amostrado mantém o root motion XZ do Animator.
            Vector3[] offsets = { new Vector3(0.1f, 0, 0.8f), new Vector3(0.1f, 0, 0.95f),
                new Vector3(0.1f, 0, 1.1f), new Vector3(0.1f, 0, 1.2f), new Vector3(0.1f, 0, 1.35f) };
            int[] frames = solveOffset ? new[] { ImpactFrame, 15, 30 } : new[] { ImpactFrame };
            string offsetReport = null;
            if (solveOffset)
            {
                var spine = victim.GetBoneTransform(HumanBodyBones.Spine);
                var chest = victim.GetBoneTransform(HumanBodyBones.Chest);
                Require(spine != null && chest != null, "Spine/Chest ausentes na vítima.");
                Vector3 target = (spine.position + chest.position) * 0.5f;
                Vector3 offset = SolveRenderOffset(attackerRoot.transform, victimRoot.transform, blade.transform, target);
                PositionRenderAttacker(attackerRoot.transform, victimRoot.transform, offset);
                Vector3 delta = blade.transform.position - target;
                float error = new Vector2(delta.x, delta.z).magnitude;
                if (error > 0.0001f)
                    Debug.LogWarning("Solver: melhor offset ainda tem erro horizontal de " +
                        error.ToString("G9", CultureInfo.InvariantCulture) + " m; conferir relatório e renders.");
                offsets = new[] { offset };
                offsetReport = "Riposte remastered — offset resolvido no q22 (30 fps), metros\n" +
                    "Grade global X/Z [-4,4] m, passo 0.1 m; cinco refinamentos até passo 0.000001 m. Y=0.\n" +
                    "Posicionamento e rotação compartilhados com Render riposte remastered.\n" +
                    "Eixos locais da vítima; alvo = (Spine + Chest)/2; lâmina = mão + direção(cotovelo -> mão)*0.45 m.\n" +
                    "Offset (X,Y,Z): " + V(offset) + "\n" +
                    "Coincidência horizontal (tolerância 0.0001 m): " + (error <= 0.0001f ? "SIM" : "NÃO — melhor aproximação na busca") + "\n" +
                    "Alvo mundial: " + V(target) + "; meio da lâmina mundial: " + V(blade.transform.position) + "\n" +
                    FormattableString.Invariant($"Resíduo mundial X/Z: ({delta.x:F9}, {delta.z:F9}); erro horizontal: {error:F9} m; diferença Y (não otimizada): {delta.y:F6} m.\n") +
                    "Mesmo offset nos q15/q22/q30; esquerda lateral, direita cima; azul atacante, laranja vítima.\n";
            }
            // Mesma escala e centro em todas as imagens para facilitar a comparação visual.
            var bounds = new Bounds(victimRoot.transform.position, Vector3.zero);
            foreach (int frame in frames)
            {
                SampleRenderPair(attacker, victim, temporary, frame);
                UpdateRenderBlade(blade.transform, hand, forearm);
                foreach (Vector3 offset in offsets)
                {
                    PositionRenderAttacker(attackerRoot.transform, victimRoot.transform, offset);
                    foreach (var renderer in attackerRoot.GetComponentsInChildren<Renderer>()
                        .Concat(victimRoot.GetComponentsInChildren<Renderer>()))
                        bounds.Encapsulate(renderer.bounds);
                }
            }
            float size = Mathf.Max(bounds.extents.x, Mathf.Max(bounds.extents.y, bounds.extents.z)) * 1.15f;
            preview.camera.orthographicSize = Mathf.Max(1, size);
            foreach (int frame in frames)
            {
                SampleRenderPair(attacker, victim, temporary, frame);
                UpdateRenderBlade(blade.transform, hand, forearm);
                foreach (Vector3 offset in offsets)
                {
                    PositionRenderAttacker(attackerRoot.transform, victimRoot.transform, offset);
                    Texture2D side = null, top = null, combined = null;
                    try
                    {
                        side = RenderRiposteView(preview, bounds.center, Vector3.right, Vector3.up);
                        top = RenderRiposteView(preview, bounds.center, Vector3.up, Vector3.forward);
                        combined = new Texture2D(side.width + top.width, side.height, TextureFormat.RGB24, false)
                            { hideFlags = HideFlags.HideAndDontSave };
                        combined.SetPixels(0, 0, side.width, side.height, side.GetPixels());
                        combined.SetPixels(side.width, 0, top.width, top.height, top.GetPixels());
                        combined.Apply();
                        string name = solveOffset
                            ? "offset_resolvido" + (frame == ImpactFrame ? "" : "_q" + frame) + ".png"
                            : "offset_" + offset.z.ToString("0.##", CultureInfo.InvariantCulture) + ".png";
                        File.WriteAllBytes(Path.Combine(folder, name), combined.EncodeToPNG());
                    }
                    finally
                    {
                        if (combined != null) Object.DestroyImmediate(combined);
                        if (top != null) Object.DestroyImmediate(top);
                        if (side != null) Object.DestroyImmediate(side);
                    }
                }
            }
            if (solveOffset)
            {
                string path = Path.GetFullPath(Path.Combine(Application.dataPath, "..", ".boss/relatorios/86-offset.txt"));
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                File.WriteAllText(path, offsetReport, new UTF8Encoding(false));
                Debug.Log("Offset resolvido: " + path + "\n" + offsetReport);
            }
            Debug.Log("Render riposte " + (solveOffset ? "q22/q15/q30" : "q22") + " concluído: " + folder + "; esquerda: lateral; direita: cima; azul: atacante; laranja: vítima; lâmina de referência: 0,9 m.");
        }
        catch (Exception exception) { Debug.LogError("Render riposte abortado: " + exception); }
        finally
        {
            if (animationMode) AnimationMode.StopAnimationMode();
            if (preview != null) preview.Cleanup();
            for (int i = temporary.Count - 1; i >= 0; i--)
                if (temporary[i] != null) Object.DestroyImmediate(temporary[i]);
        }
    }

    static Animator CreateRenderActor(ClipSpec spec, Transform parent, List<Object> temporary)
    {
        var model = (GameObject)PrefabUtility.InstantiatePrefab(RequireAsset<GameObject>(spec.avatarModel), parent.gameObject.scene);
        model.hideFlags = HideFlags.HideAndDontSave;
        model.transform.SetParent(parent, false);
        model.transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
        var animator = model.GetComponent<Animator>() ?? model.AddComponent<Animator>();
        animator.avatar = AssetDatabase.LoadAllAssetsAtPath(spec.avatarModel).OfType<Avatar>().FirstOrDefault();
        Require(animator.avatar != null && animator.avatar.isValid && animator.avatar.isHuman, "Avatar de render inválido.");
        animator.fireEvents = false;
        animator.applyRootMotion = true;
        animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
        var controller = new AnimatorController { hideFlags = HideFlags.HideAndDontSave };
        temporary.Add(controller);
        controller.AddLayer("Render");
        foreach (var layer in controller.layers)
        {
            layer.stateMachine.hideFlags = HideFlags.HideAndDontSave;
            temporary.Add(layer.stateMachine);
        }
        animator.runtimeAnimatorController = controller;
        animator.Rebind();
        return animator;
    }

    static void SampleRenderPair(Animator attacker, Animator victim, List<Object> temporary, int frame)
    {
        // Sempre partir dos mesmos wrappers; a amostragem preserva o root motion no filho.
        foreach (var actor in new[] { attacker, victim })
        {
            actor.transform.parent.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            actor.transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
        }
        AnimationMode.BeginSampling();
        try
        {
            SampleRenderActor(attacker.gameObject, Riposte, temporary, frame);
            SampleRenderActor(victim.gameObject, Riposted, temporary, frame);
        }
        finally { AnimationMode.EndSampling(); }
    }

    static void UpdateRenderBlade(Transform blade, Transform hand, Transform forearm)
    {
        Vector3 direction = (hand.position - forearm.position).normalized;
        Require(direction.sqrMagnitude > 0.9f, "Direção do antebraço inválida.");
        blade.SetPositionAndRotation(hand.position + direction * 0.45f, Quaternion.LookRotation(direction));
    }

    static Vector3 SolveRenderOffset(Transform attacker, Transform victim, Transform blade, Vector3 target)
    {
        Vector3 best = new Vector3(0.1f, 0, 0.8f);
        float bestError = float.PositiveInfinity;
        // A rotação depende de X/Z: cada candidato passa pelo posicionamento real do render.
        // Cobertura global seguida de refinamento local, sem presumir uma orientação de 180 graus.
        float step = 0.1f;
        for (int pass = 0; pass <= 5; pass++)
        {
            Vector3 center = pass == 0 ? Vector3.zero : best;
            int radius = pass == 0 ? 40 : 10;
            for (int x = -radius; x <= radius; x++)
                for (int z = -radius; z <= radius; z++)
                {
                    Vector3 candidate = center + new Vector3(x * step, 0, z * step);
                    // Na origem não existe direção para encarar a vítima.
                    if (candidate.sqrMagnitude < 0.00000001f) continue;
                    PositionRenderAttacker(attacker, victim, candidate);
                    Vector3 delta = blade.position - target;
                    float error = delta.x * delta.x + delta.z * delta.z;
                    if (error < bestError)
                    {
                        bestError = error;
                        best = candidate;
                    }
                }
            step *= 0.1f;
        }
        Require(!float.IsNaN(bestError) && !float.IsInfinity(bestError), "Nenhum offset válido encontrado.");
        return best;
    }

    static void SampleRenderActor(GameObject model, ClipSpec spec, List<Object> temporary, int frame)
    {
        var source = AssetDatabase.LoadAllAssetsAtPath(spec.path).OfType<AnimationClip>()
            .Single(c => !c.name.StartsWith("__preview__", StringComparison.Ordinal));
        Require(Mathf.Abs(source.frameRate - FramesPerSecond) < 0.01f, "Esperado 30 fps: " + spec.path);
        Require(Mathf.Abs(source.length * FramesPerSecond - (spec.lastFrame - spec.firstFrame)) < 0.1f,
            "Clipe recortado: restaure o take integral antes de renderizar " + spec.path);
        Require(frame >= 0 && frame / FramesPerSecond < source.length, "q" + frame + " fora do clipe: " + spec.path);
        var clip = Object.Instantiate(source);
        temporary.Add(clip);
        clip.hideFlags = HideFlags.HideAndDontSave;
        AnimationUtility.SetAnimationEvents(clip, Array.Empty<AnimationEvent>());
        // Mesmas opções SETUP do SampleClip: atacante XZ baked; vítima XZ livre; Y e rotação baked.
        var settings = AnimationUtility.GetAnimationClipSettings(clip);
        settings.loopTime = false;
        settings.loopBlend = false;
        settings.keepOriginalOrientation = true;
        settings.keepOriginalPositionXZ = spec.keepOriginalXZ;
        settings.keepOriginalPositionY = true;
        settings.loopBlendOrientation = true;
        settings.loopBlendPositionY = true;
        settings.loopBlendPositionXZ = spec.bakeXZ;
        settings.heightFromFeet = false;
        AnimationUtility.SetAnimationClipSettings(clip, settings);
        AnimationMode.SampleAnimationClip(model, clip, frame / FramesPerSecond);
    }

    static void PositionRenderAttacker(Transform attacker, Transform victim, Vector3 offset)
    {
        // ForceMoveEnemyCharacterToRipostePosition aplica o vetor no referencial da vítima.
        attacker.position = victim.TransformPoint(new Vector3(offset.x, 0, offset.z));
        Vector3 facing = victim.position - attacker.position;
        facing.y = 0;
        attacker.rotation = Quaternion.LookRotation(facing);
    }

    static Material CreateRenderMaterial(Color color, List<Object> temporary)
    {
        var shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
        Require(shader != null, "Shader de preview ausente.");
        var material = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
        temporary.Add(material);
        if (material.HasProperty("_BaseColor")) material.SetColor("_BaseColor", color);
        if (material.HasProperty("_Color")) material.SetColor("_Color", color);
        return material;
    }

    static Texture2D RenderRiposteView(PreviewRenderUtility preview, Vector3 center, Vector3 direction, Vector3 up)
    {
        preview.camera.transform.SetPositionAndRotation(center + direction * 10, Quaternion.LookRotation(-direction, up));
        preview.BeginStaticPreview(new Rect(0, 0, 900, 900));
        preview.Render(true);
        return preview.EndStaticPreview();
    }

    [MenuItem("Tools/Brass Souls/Animações/Medir riposte remastered")]
    public static void MeasureRemastered()
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling || AnimationMode.InAnimationMode())
        {
            Debug.LogError("Medição: saia do Play/preview de animação e espere compilar.");
            return;
        }
        var report = new StringBuilder("Riposte remastered — medição a 30 fps, metros e graus\n");
        try
        {
            PrepareSpecs();
            var authored = new Dictionary<ClipSpec, PoseSample[]>();
            var samples = new Dictionary<ClipSpec, PoseSample[]>();
            foreach (var spec in Remastered)
            {
                authored[spec] = SampleClip(spec, report, true);
                samples[spec] = SampleClip(spec, report, false);
            }

            var attacker = samples[Riposte];
            var victim = samples[Riposted];
            var parried = samples[Parried];
            int end = Mathf.Min(attacker.Length, victim.Length) - 2;
            // Primeiro avanço da mão: restringe a busca à primeira metade para excluir retirada/recuperação.
            int peak = Enumerable.Range(2, Mathf.Max(1, end / 2 - 2))
                .OrderByDescending(f => HandForwardSpeed(attacker, f)).First();
            int impact = Enumerable.Range(peak, Mathf.Min(7, end - peak))
                .OrderByDescending(f => HandForwardSpeed(attacker, f) - HandForwardSpeed(attacker, f + 1)).First();
            int recoil = Enumerable.Range(1, Mathf.Max(1, parried.Length / 2 - 1))
                .OrderByDescending(f => (parried[f].hips - parried[f - 1].hips).magnitude).First();
            float recoilSpeed = (parried[recoil].hips - parried[recoil - 1].hips).magnitude;
            int settled = recoil + 1;
            while (settled < parried.Length - 3 && Enumerable.Range(settled, 3)
                .Any(f => (parried[f].hips - parried[f - 1].hips).magnitude > recoilSpeed * 0.25f)) settled++;

            report.AppendLine($"\nSUGESTÕES HEURÍSTICAS: pico de avanço da mão q{peak}; desaceleração/impacto q{impact}; fim do recuo q{settled} (3 amostras <=25% do pico q{recoil}).");
            report.AppendLine($"CONFIGURAÇÃO: impacto q{ImpactFrame}; ripostável q{RipostableFrame}; ParriedExitTime={ParriedExitTime}.");
            report.AppendLine("Maiores desacelerações da mão na primeira metade (q; avanço m/s; desaceleração m/s²; aceleração peito vítima m/s²):");
            foreach (int f in Enumerable.Range(2, end / 2 - 2)
                .OrderByDescending(f => HandForwardSpeed(attacker, f) - HandForwardSpeed(attacker, f + 1)).Take(10))
                report.AppendLine(FormattableString.Invariant($"{f}; {HandForwardSpeed(attacker, f):F4}; {(HandForwardSpeed(attacker, f) - HandForwardSpeed(attacker, f + 1)) * FramesPerSecond:F4}; {Acceleration(victim, f):F4}"));

            int chosen = impact;
            Quaternion facing = Quaternion.Euler(0, 180, 0);
            // A RPC chama o método NA VÍTIMA e move O ATACANTE. Ambos se encaram (180°).
            // Não há lâmina nos pontos medidos: 0,45 m à frente da mão é hipótese explícita de meia lâmina.
            Vector3 proposed = victim[chosen].chest - facing * (attacker[chosen].hand + Vector3.forward * 0.45f);
            proposed.y = 0;
            var sourceAttacker = authored[Riposte][chosen];
            var sourceVictim = authored[Riposted][chosen];
            Vector3 rootDelta = Quaternion.Inverse(sourceVictim.rootRotation) * (sourceAttacker.root - sourceVictim.root);
            report.AppendLine($"\nPOSICIONAMENTO NO IMPACTO SUGERIDO (q{chosen}):");
            report.AppendLine("Raiz atacante menos vítima, eixos da vítima: " + V(rootDelta));
            report.AppendLine("Diferença entre quadris (espaço amostrado da origem): " + V(sourceAttacker.hips - sourceVictim.hips));
            report.AppendLine("Ângulo entre raízes da origem: " + Quaternion.Angle(sourceAttacker.rootRotation, sourceVictim.rootRotation).ToString("F3", CultureInfo.InvariantCulture));
            report.AppendLine("Origem comum NÃO comprovada: Humanoid pode recentralizar os takes; raiz coincidente não prova exportação conjunta.");
            report.AppendLine("Deslocamento PROPOSTO do atacante nos eixos da vítima: " + V(proposed) + "; peitoV - Ry(180) * (mãoA + (0,0,0.45)), Y=0. Validar com arma/avatar do jogo.");
            report.AppendLine("Continuidade da vítima: diferença de quadril fim Riposted/início GetUp " + V(victim[victim.Length - 1].hips - samples[GetUp][0].hips) + "; início morte " + V(victim[victim.Length - 1].hips - samples[RiposteDeath][0].hips));
            report.AppendLine("A medição clona os clipes em memória: ORIGEM libera raiz XYZ/rotação, SETUP prevê o bake final. Não reimporta FBX nem altera controllers persistentes.");
            report.AppendLine("Root motion no setup: atacante baked XZ; vítima, parried, levantar e morte com XZ livre; Y/rotação baked.");
            string path = Path.GetFullPath(Path.Combine(Application.dataPath, "..", MeasurementPath));
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            File.WriteAllText(path, report.ToString(), new UTF8Encoding(false));
            Debug.Log("Medição concluída: " + path + $"; sugestões q{impact}/q{settled}; deslocamento proposto " + V(proposed));
        }
        catch (Exception exception) { Debug.LogError("Medição abortada: " + exception); }
    }

    static float HandForwardSpeed(PoseSample[] samples, int frame)
    {
        return (Quaternion.Inverse(samples[0].rootRotation) * (samples[frame].hand - samples[frame - 1].hand)).z * FramesPerSecond;
    }

    static float Acceleration(PoseSample[] samples, int frame)
    {
        return (samples[frame + 1].chest - 2 * samples[frame].chest + samples[frame - 1].chest).magnitude * FramesPerSecond * FramesPerSecond;
    }

    static string V(Vector3 value)
    {
        return FormattableString.Invariant($"({value.x:F5}, {value.y:F5}, {value.z:F5})");
    }

    static PoseSample[] SampleClip(ClipSpec spec, StringBuilder report, bool authored)
    {
        var source = AssetDatabase.LoadAllAssetsAtPath(spec.path).OfType<AnimationClip>()
            .Single(c => !c.name.StartsWith("__preview__", StringComparison.Ordinal));
        Require(Mathf.Abs(source.frameRate - FramesPerSecond) < 0.01f, "Esperado 30 fps: " + spec.path);
        Require(Mathf.Abs(source.length * FramesPerSecond - (spec.lastFrame - spec.firstFrame)) < 0.1f, "Clipe recortado: restaure o take integral antes de medir " + spec.path);
        var scene = EditorSceneManager.NewPreviewScene();
        GameObject model = null;
        AnimationClip clip = null;
        AnimatorController controller = null;
        bool animationMode = false;
        try
        {
            model = (GameObject)PrefabUtility.InstantiatePrefab(RequireAsset<GameObject>(spec.avatarModel), scene);
            model.hideFlags = HideFlags.HideAndDontSave;
            model.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            var animator = model.GetComponent<Animator>() ?? model.AddComponent<Animator>();
            animator.avatar = AssetDatabase.LoadAllAssetsAtPath(spec.avatarModel).OfType<Avatar>().FirstOrDefault();
            Require(animator.avatar != null && animator.avatar.isValid && animator.avatar.isHuman, "Rig humanoide inválido: " + spec.avatarModel);
            animator.fireEvents = false;
            animator.applyRootMotion = true;
            animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            // Controller temporário evita o caso inválido de SampleAnimationClip com Animator sem controller.
            controller = new AnimatorController { hideFlags = HideFlags.HideAndDontSave };
            controller.AddLayer("Medição");
            controller.layers[0].stateMachine.hideFlags = HideFlags.HideAndDontSave;
            animator.runtimeAnimatorController = controller;
            animator.Rebind();
            var hips = animator.GetBoneTransform(HumanBodyBones.Hips);
            var hand = animator.GetBoneTransform(HumanBodyBones.RightHand);
            var chest = animator.GetBoneTransform(HumanBodyBones.Chest);
            Require(hips != null && hand != null && chest != null, "Ossos obrigatórios ausentes: " + spec.path);
            clip = Object.Instantiate(source);
            clip.hideFlags = HideFlags.HideAndDontSave;
            AnimationUtility.SetAnimationEvents(clip, Array.Empty<AnimationEvent>());
            var settings = AnimationUtility.GetAnimationClipSettings(clip);
            settings.loopTime = false;
            settings.loopBlend = false;
            settings.keepOriginalOrientation = true;
            settings.keepOriginalPositionXZ = authored || spec.keepOriginalXZ;
            settings.keepOriginalPositionY = true;
            settings.loopBlendOrientation = !authored;
            settings.loopBlendPositionY = !authored;
            settings.loopBlendPositionXZ = !authored && spec.bakeXZ;
            settings.heightFromFeet = false;
            AnimationUtility.SetAnimationClipSettings(clip, settings);
            AnimationMode.StartAnimationMode();
            animationMode = true;
            int last = Mathf.RoundToInt(spec.lastFrame - spec.firstFrame);
            var samples = new PoseSample[last + 1];
            report.AppendLine($"\n{spec.name} / {(authored ? "ORIGEM" : "SETUP")}: {spec.path}; take {spec.firstFrame}–{spec.lastFrame}; avatar {spec.avatarModel}; escala {V(model.transform.localScale)}");
            report.AppendLine("q; segundos; raiz; rotação raiz; quadril; rotação quadril; mão direita; rotação mão; peito; velocidade mão m/s; velocidade quadril m/s");
            for (int f = 0; f <= last; f++)
            {
                AnimationMode.BeginSampling();
                try { AnimationMode.SampleAnimationClip(model, clip, Mathf.Min(f / FramesPerSecond, clip.length - 0.00001f)); }
                finally { AnimationMode.EndSampling(); }
                samples[f] = new PoseSample { root = model.transform.position, rootRotation = model.transform.rotation,
                    hips = hips.position, hipsRotation = hips.rotation, hand = hand.position, handRotation = hand.rotation, chest = chest.position };
                var s = samples[f];
                float handSpeed = f == 0 ? 0 : (s.hand - samples[f - 1].hand).magnitude * FramesPerSecond;
                float hipSpeed = f == 0 ? 0 : (s.hips - samples[f - 1].hips).magnitude * FramesPerSecond;
                report.AppendLine(FormattableString.Invariant($"{f}; {f / FramesPerSecond:F5}; {V(s.root)}; {V(s.rootRotation.eulerAngles)}; {V(s.hips)}; {V(s.hipsRotation.eulerAngles)}; {V(s.hand)}; {V(s.handRotation.eulerAngles)}; {V(s.chest)}; {handSpeed:F5}; {hipSpeed:F5}"));
            }
            Require(samples.Skip(1).Any(s => Vector3.Distance(s.hand, samples[0].hand) > 0.001f), "Amostragem sem movimento: " + spec.path);
            return samples;
        }
        finally
        {
            if (animationMode) AnimationMode.StopAnimationMode();
            if (clip != null) Object.DestroyImmediate(clip);
            if (model != null) Object.DestroyImmediate(model);
            if (controller != null)
            {
                foreach (var layer in controller.layers) Object.DestroyImmediate(layer.stateMachine);
                Object.DestroyImmediate(controller);
            }
            EditorSceneManager.ClosePreviewScene(scene);
        }
    }

    static void ConfigureDeath(Location riposted, Location getUp, StringBuilder report)
    {
        var death = EnsureState(riposted.machine, RiposteDeath.name, LoadMotion(RiposteDeath), riposted.state, new Vector3(850, 260));
        Require(death.transitions.Length == 0, "Riposte_Death_01 deve terminar parado, sem saídas.");
        var alive = riposted.state.transitions.Single(t => t.destinationState == getUp.state);
        var existing = riposted.state.transitions.Where(t => t.destinationState == death).ToArray();
        Require(existing.Length <= 1, "Saída de morte duplicada em Riposted_01.");
        Undo.RegisterCompleteObjectUndo(riposted.state, UndoName);
        var transition = existing.Length == 1 ? existing[0] : riposted.state.AddTransition(death);
        if (existing.Length == 0) Undo.RegisterCreatedObjectUndo(transition, UndoName);
        Undo.RecordObject(transition, UndoName);
        transition.hasExitTime = true;
        // Decide na mesma saída já usada para levantar, a partir do isDead replicado.
        transition.exitTime = alive.exitTime;
        transition.hasFixedDuration = alive.hasFixedDuration;
        transition.duration = alive.duration;
        transition.offset = 0;
        transition.canTransitionToSelf = false;
        transition.interruptionSource = TransitionInterruptionSource.None;
        transition.conditions = new[] { new AnimatorCondition { parameter = "isDead", mode = AnimatorConditionMode.If } };
        EditorUtility.SetDirty(transition);
        EditorUtility.SetDirty(riposted.state);
        report.AppendLine("Riposted_01 -> Riposte_Death_01 no fim se isDead; saída Get_Up_01 viva preservada. Usa o bool já sincronizado, sem nova RPC.");
    }

    [MenuItem("Brass Souls/Combate/Aplicar Animações Parry e Riposte")]
    public static void Apply()
    {
        Run(true);
    }


    // O autoaplicador antigo não pode migrar os FBX antes da revisão explícita pelo menu.
    public static bool Run(bool reviewed = false)
    {
        if (!reviewed) return false;
        if (EditorApplication.isPlayingOrWillChangePlaymode)
        {
            Debug.LogError("Parry/Riposte: execute fora do Play Mode.");
            return false;
        }

        var report = new StringBuilder("Animações Parry/Riposte — relatório\n");
        report.AppendLine("Impacto medido q22; ripostável q12. Deslocamento ainda PROVISÓRIO: revisar os renders e " + MeasurementPath + " antes de aplicar ao jogo.");
        Undo.IncrementCurrentGroup();
        int group = Undo.GetCurrentGroup();
        Undo.SetCurrentGroupName(UndoName);
        try
        {
            PrepareSpecs();
            var humanoid = RequireAsset<AnimatorController>(Controllers + "Humanoid.controller");
            var enemy = RequireAsset<AnimatorController>(Controllers + "Enemy.controller");
            var riposteState = Find(humanoid, "Riposte_01");
            var ripostedState = Find(enemy, "Riposted_01");
            var getUpState = Find(enemy, "Get_Up_01");
            var parriedState = Find(enemy, "Parried_01");
            Require(enemy.parameters.Any(p => p.name == "isDead" && p.type == AnimatorControllerParameterType.Bool), "Enemy sem bool isDead.");
            Require(ripostedState.state.transitions.Any(t => t.destinationState == getUpState.state &&
                t.conditions.Any(c => c.parameter == "isDead" && c.mode == AnimatorConditionMode.IfNot)), "Saída viva de Riposted incompatível.");
            foreach (var spec in Remastered)
            {
                var avatar = AssetDatabase.LoadAllAssetsAtPath(spec.avatarModel).OfType<Avatar>().FirstOrDefault();
                Require(avatar != null && avatar.isHuman, "Avatar humanoide ausente: " + spec.avatarModel);
                ImportClip(spec, avatar, report);
            }

            var riposteClip = LoadMotion(Riposte);
            var ripostedClip = LoadMotion(Riposted);
            var getUpClip = LoadMotion(GetUp);
            SetMotion(riposteState, riposteClip, report);
            SetMotion(ripostedState, ripostedClip, report);
            SetMotion(getUpState, getUpClip, report);
            var parriedClip = LoadMotion(Parried);
            SetMotion(parriedState, parriedClip, report);
            SetExitTime(parriedState, ParriedExitTime, report);

            ConfigureDeath(ripostedState, getUpState, report);
            report.AppendLine("Parry_01 e Parry_Land_01 preservados, incluindo importação, eventos e transições.");

            CheckOverrides(new Object[] { riposteClip, ripostedClip, getUpClip, parriedClip, LoadMotion(RiposteDeath) }, report);

            EditorUtility.SetDirty(humanoid);
            EditorUtility.SetDirty(enemy);
            AssetDatabase.SaveAssetIfDirty(humanoid);
            AssetDatabase.SaveAssetIfDirty(enemy);
            report.AppendLine($"EnableIsRipostable: q{RipostableFrame} ({RipostableFrame / FramesPerSecond:F3} s); ApplyCriticalDamage: q{ImpactFrame} ({ImpactFrame / FramesPerSecond:F3} s).");
            report.AppendLine("Deslocamento: WorldUtilityManager.GetRipostingPositionBasedOnWeaponClass; conferir " + MeasurementPath);
            report.AppendLine("Concluído. Reimportações não têm reversão completa pelo Undo; estados e transições foram registrados.");
            Debug.Log(report.ToString());
            return true;
        }
        catch (Exception exception)
        {
            Debug.LogError(report + "\nABORTADO: " + exception.Message + "\n" + exception.StackTrace);
            return false;
        }
        finally { Undo.CollapseUndoOperations(group); }
    }

    // ---------------------------------------------------------------- verificação (sem exceções)
    public static bool ClipsImported()
    {
        // Compatibilidade com ParryRiposteAutoApply: migração somente manual, inclusive após reiniciar o editor.
        return Remastered.All(s => AssetImporter.GetAtPath(s.path) is ModelImporter) && Missing().Count == 0;
    }

    // Estados criados pelo StanceRiposteSetup (Henrique).
    public static bool BaseStatesExist()
    {
        var humanoid = AssetDatabase.LoadAssetAtPath<AnimatorController>(Controllers + "Humanoid.controller");
        var enemy = AssetDatabase.LoadAssetAtPath<AnimatorController>(Controllers + "Enemy.controller");
        if (humanoid == null || enemy == null) return false;
        return Count(humanoid, "Riposte_01") == 1 && new[] { "Riposted_01", "Parried_01", "Stance_Break_01", "Get_Up_01" }
            .All(n => Count(enemy, n) == 1);
    }

    // O que ainda falta aplicar; lista vazia = tudo certo.
    public static List<string> Missing()
    {
        var missing = new List<string>();
        var humanoid = AssetDatabase.LoadAssetAtPath<AnimatorController>(Controllers + "Humanoid.controller");
        var enemy = AssetDatabase.LoadAssetAtPath<AnimatorController>(Controllers + "Enemy.controller");
        if (humanoid == null || enemy == null)
        {
            missing.Add("controllers");
            return missing;
        }
        var upper = humanoid.layers.FirstOrDefault(l => l.name == UpperBodyLayer);
        foreach (var spec in new[] { Parry, ParryLand })
        {
            var state = upper?.stateMachine.states.Select(c => c.state).FirstOrDefault(st => st.name == spec.name);
            if (state == null || !UsesClip(state, spec)) missing.Add(UpperBodyLayer + "." + spec.name);
        }
        CheckState(humanoid, Riposte, missing);
        foreach (var spec in new[] { Riposted, Parried, GetUp, RiposteDeath })
            CheckState(enemy, spec, missing);
        return missing;
    }

    static void CheckState(AnimatorController controller, ClipSpec spec, List<string> missing)
    {
        var hits = new List<Location>();
        for (int i = 0; i < controller.layers.Length; i++)
            FindRecursive(controller.layers[i].stateMachine, controller.layers[i].name, spec.name, hits);
        if (hits.Count != 1 || !UsesClip(hits[0].state, spec)) missing.Add(controller.name + "." + spec.name);
    }

    static bool UsesClip(AnimatorState state, ClipSpec spec)
    {
        return state.motion != null && AssetDatabase.GetAssetPath(state.motion) == spec.path && state.motion.name == spec.name;
    }

    static int Count(AnimatorController controller, string name)
    {
        var hits = new List<Location>();
        for (int i = 0; i < controller.layers.Length; i++)
            FindRecursive(controller.layers[i].stateMachine, controller.layers[i].name, name, hits);
        return hits.Count;
    }

    static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }

    static T RequireAsset<T>(string path) where T : Object
    {
        T asset = AssetDatabase.LoadAssetAtPath<T>(path);
        Require(asset != null, "Asset obrigatório ausente/incompatível: " + path);
        return asset;
    }

    static string Signature(ModelImporter importer, ModelImporterClipAnimation clip)
    {
        var events = string.Join(";", (clip.events ?? Array.Empty<AnimationEvent>()).Select(e => e.functionName + "@" + e.time.ToString("F5")));
        return $"{importer.animationType}|{importer.avatarSetup}|{(importer.sourceAvatar != null ? importer.sourceAvatar.name : "")}|" +
               $"{clip.name}|{clip.takeName}|{clip.firstFrame}|{clip.lastFrame}|{clip.loopTime}|{clip.lockRootRotation}|" +
               $"{clip.lockRootHeightY}|{clip.lockRootPositionXZ}|{clip.keepOriginalOrientation}|{clip.keepOriginalPositionY}|" +
               $"{clip.keepOriginalPositionXZ}|{clip.heightFromFeet}|{events}";
    }

    static void ImportClip(ClipSpec spec, Avatar avatar, StringBuilder report)
    {
        var importer = AssetImporter.GetAtPath(spec.path) as ModelImporter;
        Require(importer != null, "FBX remastered ausente: " + spec.path);
        var clips = importer.clipAnimations;
        if (clips.Length == 0) clips = importer.defaultClipAnimations;
        Require(clips.Length >= 1, "FBX sem take de animação: " + spec.path);
        var clip = clips.FirstOrDefault(c => c.name == spec.name) ?? clips[0];
        string before = Signature(importer, clip);

        clip.name = spec.name;
        clip.firstFrame = spec.firstFrame;
        clip.lastFrame = spec.lastFrame;
        clip.loopTime = false;
        clip.loopPose = false;
        clip.lockRootRotation = true;
        clip.lockRootHeightY = true;
        clip.lockRootPositionXZ = spec.bakeXZ;
        clip.keepOriginalOrientation = true;
        clip.keepOriginalPositionY = true;
        clip.keepOriginalPositionXZ = spec.keepOriginalXZ;
        clip.heightFromFeet = false;
        var names = new HashSet<string>(spec.events.Select(e => e.functionName));
        clip.events = (clip.events ?? Array.Empty<AnimationEvent>())
            .Where(e => !names.Contains(e.functionName)).Concat(spec.events).OrderBy(e => e.time).ToArray();

        bool importerChanged = importer.animationType != ModelImporterAnimationType.Human ||
            importer.avatarSetup != ModelImporterAvatarSetup.CopyFromOther || importer.sourceAvatar != avatar;
        if (!importerChanged && Signature(importer, clip) == before && importer.clipAnimations.Length == 1)
        {
            report.AppendLine($"FBX: {spec.path}; {spec.name} já configurado.");
            return;
        }
        Undo.RegisterCompleteObjectUndo(importer, UndoName);
        importer.animationType = ModelImporterAnimationType.Human;
        importer.avatarSetup = ModelImporterAvatarSetup.CopyFromOther;
        importer.sourceAvatar = avatar;
        importer.importAnimation = true;
        importer.clipAnimations = new[] { clip };
        EditorUtility.SetDirty(importer);
        importer.SaveAndReimport();
        report.AppendLine($"FBX: {spec.path}; clipe {spec.name} {spec.firstFrame}–{spec.lastFrame}, root XZ {(spec.bakeXZ ? "baked" : "root motion")}, eventos [{string.Join(", ", clip.events.Select(e => e.functionName + "@" + e.time.ToString("F3")))}].");
    }

    static AnimationClip LoadMotion(ClipSpec spec)
    {
        var clips = AssetDatabase.LoadAllAssetsAtPath(spec.path).OfType<AnimationClip>()
            .Where(c => c.name == spec.name).ToArray();
        Require(clips.Length == 1, $"AnimationClip ausente ou ambíguo: {spec.path} / {spec.name}.");
        return clips[0];
    }

    static Location Find(AnimatorController controller, string name)
    {
        var hits = new List<Location>();
        for (int i = 0; i < controller.layers.Length; i++)
            FindRecursive(controller.layers[i].stateMachine, controller.layers[i].name, name, hits);
        Require(hits.Count == 1, $"Estado {name} ausente ou ambíguo em {controller.name}. Rode antes \"Configurar Stance e Riposte\".");
        return hits[0];
    }

    static void FindRecursive(AnimatorStateMachine machine, string path, string name, List<Location> hits)
    {
        foreach (var child in machine.states)
            if (child.state.name == name)
                hits.Add(new Location { state = child.state, machine = machine, path = path + "." + name });
        foreach (var child in machine.stateMachines)
            FindRecursive(child.stateMachine, path + "." + child.stateMachine.name, name, hits);
    }

    // Troca só o motion; transições e behaviours ficam. Exit times normalizados acompanham a nova duração.
    static void SetMotion(Location location, AnimationClip clip, StringBuilder report)
    {
        var state = location.state;
        var old = state.motion as AnimationClip;
        float oldLength = old != null ? old.length : 0f;
        if (state.motion != clip)
        {
            Undo.RecordObject(state, UndoName);
            state.motion = clip;
            state.speed = 1;
            EditorUtility.SetDirty(state);
        }
        var exits = string.Join(", ", state.transitions.Where(t => t.hasExitTime)
            .Select(t => $"{(t.destinationState != null ? t.destinationState.name : t.isExit ? "Exit" : "?")}@{t.exitTime:F2} ({t.exitTime * clip.length:F2} s)"));
        report.AppendLine($"{location.path}: {(old != null ? old.name : "vazio")} ({oldLength:F2} s) -> {clip.name} ({clip.length:F2} s); saídas mantidas: {exits}.");
    }

    // Ajusta só o exit time das saídas incondicionais (destino e duração ficam como o setup do Henrique deixou).
    static void SetExitTime(Location location, float exitTime, StringBuilder report)
    {
        foreach (var transition in location.state.transitions.Where(t => t.hasExitTime && t.conditions.Length == 0))
        {
            if (Mathf.Approximately(transition.exitTime, exitTime)) continue;
            Undo.RecordObject(transition, UndoName);
            transition.exitTime = exitTime;
            EditorUtility.SetDirty(transition);
        }
        report.AppendLine($"{location.path}: speed 1, exit time {exitTime:F2}.");
    }

    static AnimatorState EnsureState(AnimatorStateMachine machine, string name, AnimationClip clip, AnimatorState neighbor, Vector3 position)
    {
        var matches = machine.states.Where(s => s.state.name == name).ToArray();
        Require(matches.Length <= 1, "Estado duplicado: " + name);
        Undo.RegisterCompleteObjectUndo(machine, UndoName);
        var state = matches.Length == 1 ? matches[0].state : machine.AddState(name, position);
        if (matches.Length == 0) Undo.RegisterCreatedObjectUndo(state, UndoName);
        Undo.RecordObject(state, UndoName);
        state.motion = clip;
        state.speed = 1;
        state.speedParameterActive = false;
        state.timeParameterActive = false;
        state.writeDefaultValues = neighbor.writeDefaultValues;
        EditorUtility.SetDirty(state);
        EditorUtility.SetDirty(machine);
        return state;
    }

    // Os overrides de arma trocam clipes do controller base; clipes novos não aparecem neles,
    // então os estados novos tocam iguais com o Medium Shield e o Straight Sword.
    static void CheckOverrides(Object[] clips, StringBuilder report)
    {
        foreach (string path in AssetDatabase.FindAssets("t:AnimatorOverrideController", new[] { OverrideFolder })
            .Select(AssetDatabase.GUIDToAssetPath).OrderBy(p => p, StringComparer.Ordinal))
        {
            var controller = AssetDatabase.LoadAssetAtPath<AnimatorOverrideController>(path);
            var overrides = new List<KeyValuePair<AnimationClip, AnimationClip>>();
            controller.GetOverrides(overrides);
            var hit = overrides.Where(o => o.Value != null && clips.Contains(o.Key)).Select(o => o.Key.name).ToArray();
            report.AppendLine(hit.Length == 0
                ? $"Override {path}: não substitui os clipes novos."
                : $"ATENÇÃO: override {path} substitui {string.Join(", ", hit)}.");
        }
    }
}
#endif
