// Guard break do player com escudo (estilo Elden Ring): o golpe arremessa o escudo para fora, o peito abre,
// o corpo cambaleia para trás e volta já sem guarda. Corpo/pernas/raiz = Nephilite off_guard_break_01 intocado.
// Braço esquerdo = delta de músculo da fonte sobre Shield_Guard_L, cruzando para Shield_Carry_L no fim; punho travado.
// Compilar em memória via CodeDom (System, System.Core, netstandard, UnityEngine*, UnityEditor*; sem mscorlib).
// Run("render", ".boss/renders") ou Run("save", ".boss/renders").
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;
using UnityEngine.SceneManagement;

public static class GuardBreakBuilder
{
    const string SourcePath = "Assets/Addons/Nephilite Studios/Straight Sword Animation Set/Animations/Straight Sword Animations/Nephilim Animations (Remastered)/Straight Sword Off Hand/straight_sword_off_guard_break_01.fbx";
    const string ClipDir = "Assets/Art/Animations/Player/Shield/";
    const string ClipName = "Guard_Break_01";
    const string PlayerPath = "Assets/Prefabs/Characters/Player.prefab";
    const string WeaponDir = "Assets/Prefabs/Items/Weapons/";
    const string ReportPath = ".boss/bloq/guardbreak-relatorio.txt";
    const float FPS = 30f;
    const int TW = 400, TH = 480;
    static readonly int[] RenderFrames = { 0, 2, 4, 6, 10, 20, 35, 56 };
    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    static StringBuilder sb;
    static Animator animator;
    static HumanPoseHandler handler;
    static GameObject player, shield, sword;
    static Transform lHand, rHand;
    static int NM;
    static string[] mn, cn;
    static Mesh shieldMesh;
    static Vector3[] shieldVerts;
    static Vector3 pAtt, swordP;
    static Quaternion rAtt, swordQ;
    static Camera cam;
    static RenderTexture rt;
    static List<UnityEngine.Object> transient = new List<UnityEngine.Object>();
    static float[] guardM, carryM;

    class Result
    {
        public float k; public int peak;
        public float pen = -1f, penAt, head = float.PositiveInfinity, headAt, ground = float.PositiveInfinity, groundAt;
        public float maxAngle, maxAngleAt, maxDeltaAt, armStart, armEnd, speedError;
        public Vector3 maxDelta;
        public List<string> failures = new List<string>(), clamps = new List<string>(), rows = new List<string>();
    }

    static string F3(float v) { return v.ToString("F3", Inv); }
    static string V3(Vector3 v) { return "(" + F3(v.x) + "," + F3(v.y) + "," + F3(v.z) + ")"; }
    static Transform Bone(HumanBodyBones b) { return animator.GetBoneTransform(b); }
    static float Ev(Dictionary<string, AnimationCurve> d, string k, float t) { AnimationCurve c; return d.TryGetValue(k, out c) ? c.Evaluate(t) : 0f; }
    static float Smooth(float x) { x = Mathf.Clamp01(x); return x * x * (3f - 2f * x); }

    static bool IsLeftArmMuscle(string n)
    {
        return n.StartsWith("Left Shoulder") || n.StartsWith("Left Arm") || n.StartsWith("Left Forearm") || n.StartsWith("Left Hand")
            || n.StartsWith("Left Thumb") || n.StartsWith("Left Index") || n.StartsWith("Left Middle") || n.StartsWith("Left Ring") || n.StartsWith("Left Little");
    }
    static bool IsArmChain(string n) { return n.StartsWith("Left Shoulder") || n.StartsWith("Left Arm") || n.StartsWith("Left Forearm"); }
    // punho e dedos não recebem delta da fonte: o escudo é rígido com o antebraço (punho dobrado = antebraço atravessa a placa)
    static bool IsLocked(string n) { return IsLeftArmMuscle(n) && !IsArmChain(n); }

    static bool ReplaceBinding(EditorCurveBinding b)
    {
        if (b.type != typeof(Animator) || b.path != "") return false;
        string n = b.propertyName;
        return n.StartsWith("Left Shoulder") || n.StartsWith("Left Arm") || n.StartsWith("Left Forearm") || n.StartsWith("Left Hand") || n.StartsWith("LeftHand.") || n.StartsWith("LeftHandT.") || n.StartsWith("LeftHandQ.");
    }

    static Dictionary<string, AnimationCurve> Curves(AnimationClip clip)
    {
        var d = new Dictionary<string, AnimationCurve>();
        foreach (var b in AnimationUtility.GetCurveBindings(clip)) if (b.type == typeof(Animator)) d[b.propertyName] = AnimationUtility.GetEditorCurve(clip, b);
        return d;
    }

    static Dictionary<string, AnimationCurve> Load(string path, out AnimationClip clip)
    {
        clip = null;
        foreach (var o in AssetDatabase.LoadAllAssetsAtPath(path)) { var c = o as AnimationClip; if (c != null && !c.name.StartsWith("__preview")) { clip = c; break; } }
        if (clip == null) throw new Exception("clip nao encontrado: " + path);
        return Curves(clip);
    }

    static float[] Muscles(Dictionary<string, AnimationCurve> d, float t)
    {
        var m = new float[NM]; for (int i = 0; i < NM; i++) m[i] = Ev(d, cn[i], t); return m;
    }

    public static string Run(string mode, string outDir)
    {
        if (EditorApplication.isPlaying) throw new InvalidOperationException("Editor em Play Mode: interrompido.");
        if (EditorApplication.isCompiling) throw new InvalidOperationException("Editor compilando: tente novamente depois.");
        if (mode != "render" && mode != "save") throw new ArgumentException("Modo deve ser render ou save.");
        string destination = Path.GetFullPath(string.IsNullOrEmpty(outDir) ? ".boss/renders" : outDir);
        Directory.CreateDirectory(destination); Directory.CreateDirectory(".boss/bloq");
        sb = new StringBuilder(); transient.Clear();
        sb.AppendLine("GUARD BREAK — " + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", Inv) + "; modo=" + mode + "; Unity " + Application.unityVersion + "; 30 fps; preview scene.");
        sb.AppendLine("braço(t) = (1-s)(G + k(N(t)-N0)) + s(C + k(N(t)-Nf)); s=0 até o pico, smoothstep até o fim. Punho/dedos = lerp(G,C,s).");
        var scene = EditorSceneManager.NewPreviewScene();
        try
        {
            SetupPlayer(scene);
            SetupRender(scene);
            AnimationClip source; var d = Load(SourcePath, out source);
            sb.AppendLine("Fonte=" + source.name + "; duração=" + F3(source.length) + "; averageSpeed=" + source.averageSpeed.ToString("F4"));
            Result r = null; AnimationClip clip = null;
            for (int step = 0; step <= 4; step++)
            {
                if (clip != null) UnityEngine.Object.DestroyImmediate(clip);
                r = new Result(); r.k = 1f - 0.1f * step;
                clip = Generate(source, d, r); transient.Add(clip);
                Measure(clip, source, r);
                sb.AppendLine("Tentativa k=" + F3(r.k) + ": " + (r.failures.Count == 0 ? "PASSOU" : r.failures.Count + " falhas; primeira: " + r.failures[0]));
                if (r.failures.Count == 0) break;
            }
            bool saved = false;
            if (mode == "save" && r.failures.Count == 0)
            {
                clip = SaveClip(clip, source); saved = true;
                var again = new Result(); again.k = r.k; again.peak = r.peak; again.clamps = r.clamps;
                Measure(clip, source, again); r = again;
            }
            Report(r, saved);
            RenderSet(clip, Path.Combine(destination, "guardbreak.png"));
            RenderSet(source, Path.Combine(destination, "guardbreak-src.png"));
            sb.AppendLine("\nCONCLUÍDO: " + (saved ? "asset gravado em " + ClipDir + ClipName + ".anim" : "nada gravado") + "; renders guardbreak.png e guardbreak-src.png.");
        }
        catch (Exception e) { sb.AppendLine("\nINTERROMPIDO: " + e); throw; }
        finally
        {
            File.WriteAllText(ReportPath, sb.ToString(), new UTF8Encoding(false));
            if (cam != null) cam.targetTexture = null;
            if (rt != null) { rt.Release(); UnityEngine.Object.DestroyImmediate(rt); rt = null; }
            if (handler != null) { handler.Dispose(); handler = null; }
            EditorSceneManager.ClosePreviewScene(scene);
            foreach (var o in transient) if (o != null && !EditorUtility.IsPersistent(o)) UnityEngine.Object.DestroyImmediate(o);
            transient.Clear();
        }
        return sb.ToString();
    }

    static AnimationClip Generate(AnimationClip source, Dictionary<string, AnimationCurve> d, Result r)
    {
        // Instantiate mantém os dados nativos do humanoid (averageSpeed); a fonte fica intacta.
        var clip = UnityEngine.Object.Instantiate(source); clip.name = ClipName; clip.frameRate = FPS;
        foreach (var b in AnimationUtility.GetCurveBindings(source))
            AnimationUtility.SetEditorCurve(clip, b, AnimationUtility.GetEditorCurve(source, b));
        AnimationUtility.SetAnimationEvents(clip, AnimationUtility.GetAnimationEvents(source));
        foreach (var b in AnimationUtility.GetCurveBindings(clip)) if (ReplaceBinding(b)) AnimationUtility.SetEditorCurve(clip, b, null);

        int count = Mathf.RoundToInt(source.length * FPS) + 1, last = count - 1;
        float best = -1f;
        for (int f = 0; f < count; f++)
        {
            float t = Mathf.Min(f / FPS, source.length), sum = 0f;
            for (int i = 0; i < NM; i++) if (IsArmChain(mn[i])) sum += Mathf.Abs(Ev(d, cn[i], t) - Ev(d, cn[i], 0));
            if (sum > best) { best = sum; r.peak = f; }
        }
        r.peak = Mathf.Min(r.peak, 30);

        for (int i = 0; i < NM; i++)
        {
            if (!IsLeftArmMuscle(mn[i])) continue;
            float n0 = Ev(d, cn[i], 0), nf = Ev(d, cn[i], source.length);
            // não passar do que o animador usou (intervalo da fonte, incluindo G e C, +0,2)
            float lo = Mathf.Min(guardM[i], carryM[i]), hi = Mathf.Max(guardM[i], carryM[i]);
            for (int f = 0; f < count; f++) { float v = Ev(d, cn[i], Mathf.Min(f / FPS, source.length)); lo = Mathf.Min(lo, v); hi = Mathf.Max(hi, v); }
            lo -= 0.2f; hi += 0.2f;
            var keys = new Keyframe[count]; int clamped = 0;
            for (int f = 0; f < count; f++)
            {
                float t = Mathf.Min(f / FPS, source.length);
                float s = f <= r.peak ? 0f : Smooth((f - r.peak) / (float)(last - r.peak));
                float v;
                if (IsLocked(mn[i])) v = Mathf.Lerp(guardM[i], carryM[i], s);
                else
                {
                    float n = Ev(d, cn[i], t);
                    v = (1f - s) * (guardM[i] + r.k * (n - n0)) + s * (carryM[i] + r.k * (n - nf));
                    float c = Mathf.Clamp(v, lo, hi); if (c != v) clamped++; v = c;
                }
                keys[f] = new Keyframe(t, v);
            }
            if (clamped > 0) r.clamps.Add(mn[i] + " (" + clamped + " frames)");
            var curve = new AnimationCurve(keys);
            for (int k = 0; k < curve.length; k++)
            { AnimationUtility.SetKeyLeftTangentMode(curve, k, AnimationUtility.TangentMode.ClampedAuto); AnimationUtility.SetKeyRightTangentMode(curve, k, AnimationUtility.TangentMode.ClampedAuto); }
            AnimationUtility.SetEditorCurve(clip, EditorCurveBinding.FloatCurve("", typeof(Animator), cn[i]), curve);
        }
        var settings = AnimationUtility.GetAnimationClipSettings(source); settings.loopTime = false;
        AnimationUtility.SetAnimationClipSettings(clip, settings);
        return clip;
    }

    static void Measure(AnimationClip clip, AnimationClip source, Result r)
    {
        var d = Curves(clip);
        for (int i = 0; i < NM; i++) if (IsLeftArmMuscle(mn[i]))
        {
            r.armStart = Mathf.Max(r.armStart, Mathf.Abs(Ev(d, cn[i], 0) - guardM[i]));
            r.armEnd = Mathf.Max(r.armEnd, Mathf.Abs(Ev(d, cn[i], clip.length) - carryM[i]));
        }
        if (r.armStart > 0.02f) r.failures.Add("braço frame 0 vs Shield_Guard_L=" + F3(r.armStart) + " > 0,02");
        if (r.armEnd > 0.02f) r.failures.Add("braço último frame vs Shield_Carry_L=" + F3(r.armEnd) + " > 0,02");
        int count = Mathf.RoundToInt(clip.length * FPS) + 1;
        Vector3 start = Vector3.zero;
        EvaluateClip(clip, count, (k, t) =>
        {
            var m = ShieldMatrix();
            Vector3 center = RootLocal(m.MultiplyPoint3x4(shieldMesh.bounds.center));
            if (k == 0) start = center;
            Vector3 delta = center - start;
            Vector3 normal = Vector3.ProjectOnPlane(lHand.rotation * rAtt * Vector3.forward, Vector3.up);
            float angle = normal.sqrMagnitude > 1e-8f ? Vector3.Angle(RootYaw() * Vector3.forward, normal) : 90f;
            float pen = BodyPenetration(m), head = HeadDistance(m), ground = float.PositiveInfinity;
            foreach (var v in shieldVerts) ground = Mathf.Min(ground, m.MultiplyPoint3x4(v).y - player.transform.position.y);
            float frame = k / 2f;
            if (pen > r.pen) { r.pen = pen; r.penAt = frame; }
            if (head < r.head) { r.head = head; r.headAt = frame; }
            if (ground < r.ground) { r.ground = ground; r.groundAt = frame; }
            if (angle > r.maxAngle) { r.maxAngle = angle; r.maxAngleAt = frame; }
            if (delta.magnitude > r.maxDelta.magnitude) { r.maxDelta = delta; r.maxDeltaAt = frame; }
            if (k % 4 == 0) r.rows.Add("  f" + (k / 2) + ": normal/forward=" + F3(angle) + "°; centro Δ=" + V3(delta) + "; pen=" + F3(pen) + "; cabeça=" + F3(head));
            var reasons = new List<string>();
            if (pen > -0.01f) reasons.Add("penetração=" + F3(pen));
            if (head < 0.06f) reasons.Add("cabeça=" + F3(head));
            if (ground < 0.05f) reasons.Add("chão=" + F3(ground));
            if (reasons.Count > 0) r.failures.Add("frame " + F3(frame) + ": " + string.Join("; ", reasons.ToArray()));
        });
        float sourceSpeed = source.averageSpeed.magnitude;
        r.speedError = sourceSpeed > 0f ? (clip.averageSpeed - source.averageSpeed).magnitude / sourceSpeed : 0f;
        if (r.speedError > 0.02f) r.failures.Add("averageSpeed erro=" + F3(100 * r.speedError) + "% > 2%");
        if (!clip.isHumanMotion || clip.isLooping) r.failures.Add("clipe não humanoid ou em loop");
    }

    static void Report(Result r, bool saved)
    {
        sb.AppendLine("\nVERIFICAÇÃO " + ClipName + " (" + (saved ? "asset gravado e reimportado" : "candidato em memória") + "): " + (r.failures.Count == 0 ? "APROVADO" : "REPROVADO"));
        sb.AppendLine("  pico do braço da fonte=frame " + r.peak + "; ganho k=" + F3(r.k));
        sb.AppendLine("  músculos cortados pelo intervalo da fonte: " + (r.clamps.Count == 0 ? "nenhum" : string.Join(", ", r.clamps.ToArray())));
        sb.AppendLine("  continuidade braço: frame 0 vs Guard=" + F3(r.armStart) + "; último vs Carry=" + F3(r.armEnd) + " (limite 0,02)");
        sb.AppendLine("  normal da face vs forward do root: máximo=" + F3(r.maxAngle) + "° no frame " + F3(r.maxAngleAt));
        sb.AppendLine("  centro do escudo: deslocamento máximo=" + V3(r.maxDelta) + " m no frame " + F3(r.maxDeltaAt) + " (root: +X direita, +Y cima, +Z frente)");
        sb.AppendLine("  penetração máxima=" + F3(r.pen) + " m (f" + F3(r.penAt) + "; limite -0,01); cabeça mínima=" + F3(r.head) + " m (f" + F3(r.headAt) + "; limite 0,06); chão mínimo=" + F3(r.ground) + " m (f" + F3(r.groundAt) + "; limite 0,05)");
        sb.AppendLine("  averageSpeed erro=" + (100 * r.speedError).ToString("F4", Inv) + "%");
        foreach (var row in r.rows) sb.AppendLine(row);
        int shown = 0; foreach (var f in r.failures) { if (shown++ >= 12) { sb.AppendLine("  ... +" + (r.failures.Count - 12) + " falhas"); break; } sb.AppendLine("  FALHA " + f); }
    }

    static AnimationClip SaveClip(AnimationClip clip, AnimationClip source)
    {
        string path = ClipDir + ClipName + ".anim";
        var settings = AnimationUtility.GetAnimationClipSettings(source); settings.loopTime = false;
        var existing = AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
        // CopySerialized zera o averageSpeed até reaplicar os settings
        if (existing != null) { EditorUtility.CopySerialized(clip, existing); existing.name = ClipName; AnimationUtility.SetAnimationClipSettings(existing, settings); EditorUtility.SetDirty(existing); }
        else { AssetDatabase.CreateAsset(clip, path); existing = clip; AnimationUtility.SetAnimationClipSettings(existing, settings); }
        AssetDatabase.SaveAssetIfDirty(existing);
        AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
        return AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
    }

    static void SetupPlayer(Scene scene)
    {
        player = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(PlayerPath));
        SceneManager.MoveGameObjectToScene(player, scene);
        foreach (var b in player.GetComponentsInChildren<MonoBehaviour>(true)) b.enabled = false;
        foreach (var c in player.GetComponentsInChildren<Camera>(true)) c.enabled = false;
        foreach (var s in player.GetComponentsInChildren<SkinnedMeshRenderer>(true)) s.updateWhenOffscreen = true;
        player.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
        animator = player.GetComponent<Animator>(); animator.runtimeAnimatorController = null;
        animator.cullingMode = AnimatorCullingMode.AlwaysAnimate; animator.applyRootMotion = false;
        handler = new HumanPoseHandler(animator.avatar, player.transform);
        mn = HumanTrait.MuscleName; NM = mn.Length; cn = new string[NM];
        string[] sides = { "Left", "Right" }, fingers = { "Thumb", "Index", "Middle", "Ring", "Little" };
        for (int i = 0; i < NM; i++)
        {
            cn[i] = mn[i];
            foreach (var s in sides) foreach (var f in fingers)
            { string prefix = s + " " + f + " "; if (mn[i].StartsWith(prefix)) cn[i] = s + "Hand." + f + "." + mn[i].Substring(prefix.Length); }
        }
        lHand = Bone(HumanBodyBones.LeftHand); rHand = Bone(HumanBodyBones.RightHand);
        AnimationClip g, c2;
        guardM = Muscles(Load(ClipDir + "Shield_Guard_L.anim", out g), 0);
        carryM = Muscles(Load(ClipDir + "Shield_Carry_L.anim", out c2), 0);
        Transform leftSlot = null, rightSlot = null;
        foreach (var t in player.GetComponentsInChildren<Transform>(true))
        { if (t.name == "LeftHandWeaponSlot") leftSlot = t; if (t.name == "RightHandWeaponSlot") rightSlot = t; }
        if (leftSlot == null || rightSlot == null) throw new Exception("Slots das armas ausentes.");
        Vector3 scale;
        shield = CopyWeaponMesh(scene, "Weapon_Medium_Shield_01.prefab", leftSlot, lHand, out pAtt, out rAtt, out scale);
        if ((scale - Vector3.one).magnitude > 0.001f) throw new Exception("Escala inesperada do escudo.");
        shieldMesh = shield.GetComponent<MeshFilter>().sharedMesh; shieldVerts = shieldMesh.vertices;
        sword = CopyWeaponMesh(scene, "Weapon_Straight_Sword_01.prefab", rightSlot, rHand, out swordP, out swordQ, out scale);
    }

    // mesma matriz do slot no jogo (slot filho da mão), copiada uma vez
    static GameObject CopyWeaponMesh(Scene scene, string filename, Transform slot, Transform hand, out Vector3 pos, out Quaternion rot, out Vector3 scale)
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(WeaponDir + filename);
        if (prefab == null) throw new Exception("Arma ausente: " + filename);
        var mesh = prefab.GetComponentInChildren<MeshFilter>(true);
        var renderer = mesh.GetComponent<MeshRenderer>();
        Matrix4x4 m = slot.localToWorldMatrix * prefab.transform.worldToLocalMatrix * mesh.transform.localToWorldMatrix;
        pos = Quaternion.Inverse(hand.rotation) * ((Vector3)m.GetColumn(3) - hand.position);
        rot = Quaternion.Inverse(hand.rotation) * m.rotation; scale = m.lossyScale;
        var go = new GameObject(filename); SceneManager.MoveGameObjectToScene(go, scene);
        go.AddComponent<MeshFilter>().sharedMesh = mesh.sharedMesh;
        go.AddComponent<MeshRenderer>().sharedMaterials = renderer.sharedMaterials;
        go.transform.localScale = scale;
        return go;
    }

    static Matrix4x4 ShieldMatrix() { return Matrix4x4.TRS(lHand.position + lHand.rotation * pAtt, lHand.rotation * rAtt, Vector3.one); }

    static void UpdateWeapons()
    {
        shield.transform.SetPositionAndRotation(lHand.position + lHand.rotation * pAtt, lHand.rotation * rAtt);
        sword.transform.SetPositionAndRotation(rHand.position + rHand.rotation * swordP, rHand.rotation * swordQ);
    }

    static Quaternion RootYaw()
    {
        Vector3 forward = Vector3.ProjectOnPlane(player.transform.forward, Vector3.up);
        return Quaternion.LookRotation(forward.normalized, Vector3.up);
    }
    static Vector3 RootLocal(Vector3 p) { return Quaternion.Inverse(RootYaw()) * (p - player.transform.position); }

    // Animator real em meios de frame, com root motion aplicado à mão (scripts do prefab desligados)
    static void EvaluateClip(AnimationClip clip, int count, Action<int, float> visit)
    {
        player.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
        animator.applyRootMotion = true;
        var graph = PlayableGraph.Create("Verificar guard break"); graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
        try
        {
            var playable = AnimationClipPlayable.Create(graph, clip);
            playable.SetApplyFootIK(false); playable.SetApplyPlayableIK(false);
            var output = AnimationPlayableOutput.Create(graph, "Player", animator); output.SetSourcePlayable(playable);
            graph.Play(); graph.Evaluate(0);
            for (int k = 0; k <= 2 * (count - 1); k++)
            {
                float t = Mathf.Min(k / (2f * FPS), clip.length);
                if (k > 0)
                {
                    Vector3 pos = player.transform.position; Quaternion rot = player.transform.rotation;
                    graph.Evaluate(t - Mathf.Min((k - 1) / (2f * FPS), clip.length));
                    player.transform.SetPositionAndRotation(pos + animator.deltaPosition, rot * animator.deltaRotation);
                }
                visit(k, t);
            }
        }
        finally { graph.Destroy(); animator.applyRootMotion = false; }
    }

    static Vector3 ClosestOnSeg(Vector3 a, Vector3 b, Vector3 p) { Vector3 ab = b - a; float t = Mathf.Clamp01(Vector3.Dot(p - a, ab) / ab.sqrMagnitude); return a + ab * t; }

    // cápsulas do corpo (as mesmas do ShieldPoseBuilder/BlockReactionBuilder); positivo = escudo dentro do corpo
    static float BodyPenetration(Matrix4x4 sh)
    {
        HumanBodyBones[] a = { HumanBodyBones.Hips, HumanBodyBones.Chest, HumanBodyBones.Neck, HumanBodyBones.LeftUpperLeg, HumanBodyBones.LeftLowerLeg, HumanBodyBones.RightUpperLeg, HumanBodyBones.RightLowerLeg, HumanBodyBones.RightUpperArm, HumanBodyBones.RightLowerArm };
        HumanBodyBones[] b = { HumanBodyBones.Chest, HumanBodyBones.Neck, HumanBodyBones.Head, HumanBodyBones.LeftLowerLeg, HumanBodyBones.LeftFoot, HumanBodyBones.RightLowerLeg, HumanBodyBones.RightFoot, HumanBodyBones.RightLowerArm, HumanBodyBones.RightHand };
        float[] radius = { 0.15f, 0.14f, 0.07f, 0.085f, 0.06f, 0.085f, 0.06f, 0.06f, 0.05f };
        float worst = -1f;
        for (int c = 0; c < a.Length; c++)
        {
            Vector3 p0 = Bone(a[c]).position, p1 = Bone(b[c]).position;
            foreach (var v in shieldVerts) { Vector3 pw = sh.MultiplyPoint3x4(v); worst = Mathf.Max(worst, radius[c] - (pw - ClosestOnSeg(p0, p1, pw)).magnitude); }
        }
        return worst;
    }

    static float HeadDistance(Matrix4x4 m)
    {
        Vector3 local = m.inverse.MultiplyPoint3x4(Bone(HumanBodyBones.Head).position);
        float distance = float.PositiveInfinity; int[] tri = shieldMesh.triangles;
        for (int j = 0; j < tri.Length; j += 3)
            distance = Mathf.Min(distance, TriangleDistance(local, shieldVerts[tri[j]], shieldVerts[tri[j + 1]], shieldVerts[tri[j + 2]]));
        return distance;
    }

    static float TriangleDistance(Vector3 p, Vector3 a, Vector3 b, Vector3 c)
    {
        Vector3 ab = b - a, ac = c - a, ap = p - a;
        float d1 = Vector3.Dot(ab, ap), d2 = Vector3.Dot(ac, ap);
        if (d1 <= 0 && d2 <= 0) return ap.magnitude;
        Vector3 bp = p - b; float d3 = Vector3.Dot(ab, bp), d4 = Vector3.Dot(ac, bp);
        if (d3 >= 0 && d4 <= d3) return bp.magnitude;
        float vc = d1 * d4 - d3 * d2;
        if (vc <= 0 && d1 >= 0 && d3 <= 0) return (p - (a + ab * (d1 / (d1 - d3)))).magnitude;
        Vector3 cp = p - c; float d5 = Vector3.Dot(ab, cp), d6 = Vector3.Dot(ac, cp);
        if (d6 >= 0 && d5 <= d6) return cp.magnitude;
        float vb = d5 * d2 - d1 * d6;
        if (vb <= 0 && d2 >= 0 && d6 <= 0) return (p - (a + ac * (d2 / (d2 - d6)))).magnitude;
        float va = d3 * d6 - d5 * d4;
        if (va <= 0 && d4 >= d3 && d5 >= d6) return (p - (b + (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6))))).magnitude;
        float denom = va + vb + vc;
        if (Mathf.Abs(denom) < 1e-12f) return Mathf.Min(ap.magnitude, Mathf.Min(bp.magnitude, cp.magnitude));
        return (p - (a + ab * (vb / denom) + ac * (vc / denom))).magnitude;
    }

    static void SetupRender(Scene scene)
    {
        for (int i = 0; i < 2; i++)
        {
            var go = new GameObject("Luz de preview"); SceneManager.MoveGameObjectToScene(go, scene);
            var light = go.AddComponent<Light>(); light.type = LightType.Directional; light.intensity = i == 0 ? 1.3f : 0.7f;
            go.transform.rotation = i == 0 ? Quaternion.Euler(35, 160, 0) : Quaternion.Euler(20, -30, 0);
        }
        var shader = Shader.Find("Universal Render Pipeline/Lit"); if (shader == null) shader = Shader.Find("Standard");
        var groundMat = new Material(shader); groundMat.color = new Color(0.19f, 0.22f, 0.24f); transient.Add(groundMat);
        var gridMat = new Material(shader); gridMat.color = new Color(0.40f, 0.46f, 0.49f); transient.Add(gridMat);
        Cube(scene, "Chão", new Vector3(0, -0.06f, 0), new Vector3(14, 0.1f, 14), groundMat);
        for (int k = -14; k <= 14; k++)
        {
            Cube(scene, "Grade X", new Vector3(k * 0.5f, -0.004f, 0), new Vector3(0.009f, 0.003f, 14), gridMat);
            Cube(scene, "Grade Z", new Vector3(0, -0.004f, k * 0.5f), new Vector3(14, 0.003f, 0.009f), gridMat);
        }
        var camera = new GameObject("Câmera de preview"); SceneManager.MoveGameObjectToScene(camera, scene);
        cam = camera.AddComponent<Camera>(); cam.scene = scene; cam.cameraType = CameraType.Preview; cam.enabled = false;
        cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(0.28f, 0.31f, 0.35f);
        cam.orthographic = true; cam.nearClipPlane = 0.02f; cam.farClipPlane = 50;
        rt = new RenderTexture(TW, TH, 24); cam.targetTexture = rt;
    }

    static void Cube(Scene scene, string name, Vector3 position, Vector3 scale, Material material)
    {
        var go = GameObject.CreatePrimitive(PrimitiveType.Cube); SceneManager.MoveGameObjectToScene(go, scene); go.name = name;
        go.transform.position = position; go.transform.localScale = scale; go.GetComponent<Renderer>().sharedMaterial = material;
        UnityEngine.Object.DestroyImmediate(go.GetComponent<Collider>());
    }

    // 8 colunas (RenderFrames) x 3 linhas: 3/4 frontal-esquerdo, lateral esquerda, frontal pura (vista do inimigo)
    static void RenderSet(AnimationClip clip, string filename)
    {
        var sheet = new Texture2D(8 * TW, 3 * TH, TextureFormat.RGB24, false);
        try
        {
            cam.orthographicSize = 1.08f;
            for (int row = 0; row < 3; row++)
            {
                player.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                animator.applyRootMotion = true;
                var graph = PlayableGraph.Create("GuardBreakPreview"); graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                try
                {
                    var playable = AnimationClipPlayable.Create(graph, clip); playable.SetApplyFootIK(false); playable.SetApplyPlayableIK(false);
                    var output = AnimationPlayableOutput.Create(graph, "Player", animator); output.SetSourcePlayable(playable);
                    graph.Play(); graph.Evaluate(0);
                    int current = 0;
                    for (int col = 0; col < 8; col++)
                    {
                        while (current < RenderFrames[col])
                        {
                            Vector3 previousPosition = player.transform.position; Quaternion previousRotation = player.transform.rotation;
                            graph.Evaluate(1f / FPS);
                            player.transform.SetPositionAndRotation(previousPosition + animator.deltaPosition, previousRotation * animator.deltaRotation);
                            current++;
                        }
                        Vector3 target = player.transform.position + new Vector3(0, 0.9f, 0);
                        cam.transform.position = target + RootYaw() * (row == 0 ? new Vector3(-4.5f, 0.55f, 4.5f) : row == 1 ? new Vector3(-6f, 0.45f, 0) : new Vector3(0, 0, 6f));
                        cam.transform.LookAt(target);
                        UpdateWeapons(); cam.Render();
                        RenderTexture.active = rt; sheet.ReadPixels(new Rect(0, 0, TW, TH), col * TW, (2 - row) * TH); RenderTexture.active = null;
                    }
                }
                finally { graph.Destroy(); animator.applyRootMotion = false; }
            }
            sheet.Apply(); File.WriteAllBytes(filename, sheet.EncodeToPNG());
        }
        finally { RenderTexture.active = null; UnityEngine.Object.DestroyImmediate(sheet); }
    }
}
