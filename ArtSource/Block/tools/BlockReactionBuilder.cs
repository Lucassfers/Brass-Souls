// Reações de bloqueio: ferramentas isoladas, sem alterações em cenas ou fontes.
// Compilar em memória via CodeDom/reflexão: System, System.Core, netstandard,
// UnityEngine*, UnityEditor*; não adicionar mscorlib explicitamente.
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

public static class BlockReactionBuilder
{
    const string SourceDir = "Assets/Addons/Nephilite Studios/Straight Sword Animation Set/Animations/Straight Sword Animations/Nephilim Animations (Remastered)/Straight Sword Off Hand/";
    const string ClipDir = "Assets/Art/Animations/Player/Shield/";
    const string PlayerPath = "Assets/Prefabs/Characters/Player.prefab";
    const string WeaponDir = "Assets/Prefabs/Items/Weapons/";
    const float FPS = 30f;
    const int TW = 400, TH = 480;
    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    static StringBuilder sb;
    static Animator animator;
    static HumanPoseHandler handler;
    static GameObject player, shield, sword;
    static Transform chest, lUp, lFore, lHand, rHand;
    static int NM;
    static string[] mn, cn;
    static Mesh shieldMesh;
    static Vector3[] shieldVerts;
    static Vector3 pAtt, swordP, handAxis;
    static Quaternion rAtt, swordQ;
    static Vector3 swordScale;
    static Camera cam;
    static RenderTexture rt;
    static List<UnityEngine.Object> transient = new List<UnityEngine.Object>();
    static HumanPose guard;
    static Quaternion guardChestRotation;

    static string F3(float v) { return v.ToString("F3", Inv); }
    static string V3(Vector3 v) { return "(" + F3(v.x) + "," + F3(v.y) + "," + F3(v.z) + ")"; }
    static Transform Bone(HumanBodyBones b) { return animator.GetBoneTransform(b); }
    static int MI(string name) { int i = Array.IndexOf(mn, name); if (i < 0) throw new Exception("musculo inexistente: " + name); return i; }
    static float Ev(Dictionary<string, AnimationCurve> d, string k, float t) { AnimationCurve c; return d.TryGetValue(k, out c) ? c.Evaluate(t) : 0f; }

    static Dictionary<string, AnimationCurve> Load(string path, out AnimationClip clip)
    {
        clip = null;
        foreach (var o in AssetDatabase.LoadAllAssetsAtPath(path)) { var c = o as AnimationClip; if (c != null && !c.name.StartsWith("__preview")) { clip = c; break; } }
        if (clip == null) throw new Exception("clip nao encontrado: " + path);
        var d = new Dictionary<string, AnimationCurve>();
        foreach (var b in AnimationUtility.GetCurveBindings(clip)) if (b.type == typeof(Animator)) d[b.propertyName] = AnimationUtility.GetEditorCurve(clip, b);
        return d;
    }

    static HumanPose Sample(Dictionary<string, AnimationCurve> d, float t)
    {
        var p = new HumanPose(); p.muscles = new float[NM];
        p.bodyPosition = new Vector3(Ev(d, "RootT.x", t), Ev(d, "RootT.y", t), Ev(d, "RootT.z", t));
        p.bodyRotation = new Quaternion(Ev(d, "RootQ.x", t), Ev(d, "RootQ.y", t), Ev(d, "RootQ.z", t), Ev(d, "RootQ.w", t)).normalized;
        for (int i = 0; i < NM; i++) p.muscles[i] = Ev(d, cn[i], t);
        return p;
    }

    static HumanPose Clone(HumanPose a) { var p = new HumanPose(); p.muscles = (float[])a.muscles.Clone(); p.bodyPosition = a.bodyPosition; p.bodyRotation = a.bodyRotation; return p; }

    static bool IsLeftArmMuscle(string n)
    {
        return n.StartsWith("Left Shoulder") || n.StartsWith("Left Arm") || n.StartsWith("Left Forearm") || n.StartsWith("Left Hand")
            || n.StartsWith("Left Thumb") || n.StartsWith("Left Index") || n.StartsWith("Left Middle") || n.StartsWith("Left Ring") || n.StartsWith("Left Little");
    }

    // o que a layer com máscara faz no jogo: braço e dedos esquerdos vêm da pose, o resto da base
    static HumanPose Overlay(HumanPose b, HumanPose arm)
    {
        var p = Clone(b);
        for (int i = 0; i < NM; i++) if (IsLeftArmMuscle(mn[i])) p.muscles[i] = arm.muscles[i];
        return p;
    }

    static void Apply(HumanPose p)
    {
        player.transform.position = Vector3.zero; player.transform.rotation = Quaternion.identity;
        handler.SetHumanPose(ref p);
        player.transform.position = Vector3.zero; player.transform.rotation = Quaternion.identity;
    }

    static void IK2(Transform a, Transform b, Transform c, Vector3 tp, Vector3 hp)
    {
        Vector3 ap = a.position, bp = b.position, cp = c.position;
        float lab = (bp - ap).magnitude, lbc = (cp - bp).magnitude;
        float lat = Mathf.Clamp((tp - ap).magnitude, Mathf.Abs(lab - lbc) + 1e-4f, lab + lbc - 1e-4f);
        Vector3 ba = ap - bp, bc = cp - bp;
        Vector3 axis = Vector3.Cross(ba, bc);
        if (axis.sqrMagnitude < 1e-8f) axis = Vector3.Cross(bp - ap, hp - ap);
        axis.Normalize();
        float cur = Vector3.Angle(ba, bc);
        float want = Mathf.Acos(Mathf.Clamp((lab * lab + lbc * lbc - lat * lat) / (2f * lab * lbc), -1f, 1f)) * Mathf.Rad2Deg;
        b.rotation = Quaternion.AngleAxis(want - cur, axis) * b.rotation;
        a.rotation = Quaternion.FromToRotation(c.position - ap, tp - ap) * a.rotation;
        Vector3 n = (tp - ap).normalized;
        Vector3 curDir = Vector3.ProjectOnPlane(b.position - ap, n), wantDir = Vector3.ProjectOnPlane(hp - ap, n);
        if (curDir.sqrMagnitude > 1e-8f && wantDir.sqrMagnitude > 1e-8f) a.rotation = Quaternion.AngleAxis(Vector3.SignedAngle(curDir, wantDir, n), n) * a.rotation;
    }

    // a torção em torno do antebraço vai para o antebraço (o punho humanoid só tem 2 graus de liberdade)
    static void SetHandRot(Transform fore, Transform hand, Quaternion want)
    {
        Vector3 ax = (hand.position - fore.position).normalized;
        Quaternion delta = want * Quaternion.Inverse(hand.rotation);
        Vector3 pr = Vector3.Project(new Vector3(delta.x, delta.y, delta.z), ax);
        var twist = new Quaternion(pr.x, pr.y, pr.z, delta.w);
        float m = Mathf.Sqrt(twist.x * twist.x + twist.y * twist.y + twist.z * twist.z + twist.w * twist.w);
        if (m > 1e-5f) fore.rotation = new Quaternion(twist.x / m, twist.y / m, twist.z / m, twist.w / m) * fore.rotation;
        hand.rotation = want;
    }

    static Vector3 ClosestOnSeg(Vector3 a, Vector3 b, Vector3 p) { Vector3 ab = b - a; float t = Mathf.Clamp01(Vector3.Dot(p - a, ab) / ab.sqrMagnitude); return a + ab * t; }

    static float BodyPenetration(Matrix4x4 sh, Vector3[] verts)
    {
        var caps = new List<KeyValuePair<Vector3[], float>>();
        Func<HumanBodyBones, HumanBodyBones, float, bool> add = (x, y, r) => { var a = Bone(x); var b = Bone(y); if (a != null && b != null) caps.Add(new KeyValuePair<Vector3[], float>(new[] { a.position, b.position }, r)); return true; };
        add(HumanBodyBones.Hips, HumanBodyBones.Chest, 0.15f); add(HumanBodyBones.Chest, HumanBodyBones.Neck, 0.14f); add(HumanBodyBones.Neck, HumanBodyBones.Head, 0.07f);
        add(HumanBodyBones.LeftUpperLeg, HumanBodyBones.LeftLowerLeg, 0.085f); add(HumanBodyBones.LeftLowerLeg, HumanBodyBones.LeftFoot, 0.06f);
        add(HumanBodyBones.RightUpperLeg, HumanBodyBones.RightLowerLeg, 0.085f); add(HumanBodyBones.RightLowerLeg, HumanBodyBones.RightFoot, 0.06f);
        add(HumanBodyBones.RightUpperArm, HumanBodyBones.RightLowerArm, 0.06f); add(HumanBodyBones.RightLowerArm, HumanBodyBones.RightHand, 0.05f);
        float worst = -1f;
        for (int i = 0; i < verts.Length; i += 1)
        {
            Vector3 pw = sh.MultiplyPoint3x4(verts[i]);
            foreach (var c in caps) { float pen = c.Value - (pw - ClosestOnSeg(c.Key[0], c.Key[1], pw)).magnitude; if (pen > worst) worst = pen; }
        }
        return worst;
    }

    static Matrix4x4 ShieldMatrix() { return Matrix4x4.TRS(HandWorld(pAtt), lHand.rotation * rAtt, Vector3.one); }

    static Vector3 HandWorld(Vector3 p) { return lHand.position + lHand.rotation * p; }

    class Reaction
    {
        public string name, label;
        public AnimationClip source, clip;
        public Dictionary<string, AnimationCurve> data;
        public int count, envelopePeak, sourcePeak;
        public float peak;
        public float amplitude, tilt, penetration, headDistance, minHand, minHandHip, maxWrist;
        public float maxNormalAngle, maxCorrection;
        public float damping, maxLateral, armStart, twistBefore, twistAfter, speedError;
        public float dampingError, fingerError;
        public int preservedCurves;
        public Vector3 chestStart;
        public Quaternion chestRotationStart;
        public HumanPose[] sourcePoses;
        public bool[] reachClamped;
        public bool saved;
        public List<string> failures = new List<string>();
        public float[] envelope;
        public Vector3[] corrections;
        public Vector3 g, hint;
        public Quaternion gq;
        public float penetrationTime;
        public bool accepted;
        public Vector3 peakDelta;
        public int[] frames;
    }

    public static string Run(string mode, string outDir)
    {
        if (EditorApplication.isPlaying) throw new InvalidOperationException("Editor em Play Mode: interrompido.");
        if (EditorApplication.isCompiling) throw new InvalidOperationException("Editor compilando: tente novamente depois.");
        if (mode != "render" && mode != "save") throw new ArgumentException("Modo deve ser render ou save.");
        if (string.IsNullOrEmpty(outDir)) outDir = ".boss/renders";
        string destination = Path.GetFullPath(outDir);
        string expected = Path.GetFullPath(".boss/renders");
        if (!string.Equals(destination.TrimEnd('/', '\\'), expected.TrimEnd('/', '\\'), StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException("Destino permitido: .boss/renders.");
        if (new DriveInfo(Path.GetPathRoot(destination)).AvailableFreeSpace < 100 * 1024 * 1024)
            throw new IOException("Menos de 100 MB disponíveis para os renders.");
        Directory.CreateDirectory(destination);
        Directory.CreateDirectory(".boss/bloq");
        sb = new StringBuilder(); transient.Clear();
        sb.AppendLine("REAÇÕES DE GUARDA — " + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", Inv));
        sb.AppendLine("Modo: " + mode + "; Unity: " + Application.unityVersion + "; 30 fps; preview scene; sem Play Mode.");
        sb.AppendLine("Alvos no espaço do root com posição/yaw do root motion; rotação 75% guarda + 25% UpperChest. Metros, sem escala dos ossos.");
        sb.AppendLine("Penetração: cápsulas do ShieldPoseBuilder, todos os vértices do escudo. Distância à cabeça: superfície triangular até o bone Head.");
        sb.AppendLine("Continuidade contra off_guard_idle[0] + Shield_Guard_L[0]. Preservar todas as curvas exceto braço esquerdo e os seis músculos amortecidos em Medium/Heavy/Colossal.");
        var scene = EditorSceneManager.NewPreviewScene();
        try
        {
            SetupPlayer(scene);
            SetupRender(scene);
            string[] labels = { "Ping", "Light", "Medium", "Heavy", "Colossal" };
            string[] sources = { "ping", "light", "medium", "heavy", "stun" };
            var reactions = new List<Reaction>();
            int savedCount = 0;
            for (int i = 0; i < labels.Length; i++)
            {
                var r = new Reaction(); r.label = labels[i].ToLowerInvariant(); r.name = "Block_" + labels[i] + "_01";
                r.data = Load(SourceDir + "straight_sword_off_guard_block_" + sources[i] + "_01.fbx", out r.source);
                r.count = Mathf.RoundToInt(r.source.length * FPS) + 1;
                sb.AppendLine("\n" + r.name + ": fonte=" + r.source.name + "; duração=" + F3(r.source.length) + "; frames=0.." + (r.count - 1));
                r.amplitude = new[] { 0.035f, 0.06f, 0.09f, 0.12f, 0.15f }[i];
                r.tilt = new[] { 4f, 6f, 9f, 12f, 15f }[i];
                r.damping = new[] { 1f, 1f, 0.8f, 0.6f, 0.5f }[i];
                Prepare(r);
                r.clip = Generate(r);
                Measure(r);
                r.accepted = IsSafe(r);

                transient.Add(r.clip);
                reactions.Add(r);
            }
            // Aprovação individual: uma reprovação não impede os demais clipes.
            foreach (var r in reactions)
            {
                if (mode == "save" && r.accepted)
                {
                    r.saved = SaveClip(r);
                    if (r.saved) savedCount++;
                }
                Report(r);
                RenderSet(r.clip, r.frames, Path.Combine(destination, "bloq-" + r.label + ".png"));
                if (r.label == "colossal")
                {
                    float minY = float.PositiveInfinity, minHip = float.PositiveInfinity; int at = 0;
                    for (int f = 0; f < r.count; f++)
                    {
                        Apply(SourcePose(r, TimeAt(r, f), false));
                        if (lHand.position.y < minY) { minY = lHand.position.y; at = f; }
                        minHip = Mathf.Min(minHip, lHand.position.y - Bone(HumanBodyBones.Hips).position.y);
                    }
                    sb.AppendLine("  Colossal original: altura mínima da mão=" + F3(minY) + " m (frame " + at + "); mínimo mão-quadril=" + F3(minHip) + " m; abaixa abaixo dos quadris=" + (minHip < 0f));
                }
            }
            sb.AppendLine("\nCONCLUÍDO: " + savedCount + " assets gravados e verificados; 5 PNGs. Candidatos reprovados não substituem os assets anteriores.");
        }
        catch (Exception e) { sb.AppendLine("\nINTERROMPIDO: " + e); throw; }
        finally
        {
            File.WriteAllText(".boss/bloq/relatorio.txt", sb.ToString(), new UTF8Encoding(false));
            if (cam != null) cam.targetTexture = null;
            if (rt != null) { rt.Release(); UnityEngine.Object.DestroyImmediate(rt); rt = null; }
            if (handler != null) { handler.Dispose(); handler = null; }
            EditorSceneManager.ClosePreviewScene(scene);
            foreach (var o in transient) if (o != null && !EditorUtility.IsPersistent(o)) UnityEngine.Object.DestroyImmediate(o);
            transient.Clear();
        }
        return sb.ToString();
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
        lUp = Bone(HumanBodyBones.LeftUpperArm); lFore = Bone(HumanBodyBones.LeftLowerArm); lHand = Bone(HumanBodyBones.LeftHand);
        rHand = Bone(HumanBodyBones.RightHand); chest = Bone(HumanBodyBones.UpperChest);
        if (chest == null) throw new InvalidOperationException("Avatar sem UpperChest.");
        AnimationClip idle, arm;
        var dIdle = Load(SourceDir + "straight_sword_off_guard_idle_01.fbx", out idle);
        var dArm = Load(ClipDir + "Shield_Guard_L.anim", out arm);
        guard = Overlay(Sample(dIdle, 0), Sample(dArm, 0));
        var straight = Clone(guard); straight.muscles[MI("Left Hand Down-Up")] = 0; straight.muscles[MI("Left Hand In-Out")] = 0;
        Apply(straight); handAxis = Quaternion.Inverse(lHand.rotation) * (lHand.position - lFore.position).normalized;
        Apply(guard); guardChestRotation = chest.rotation;
        Transform leftSlot = null, rightSlot = null;
        foreach (var t in player.GetComponentsInChildren<Transform>(true))
        { if (t.name == "LeftHandWeaponSlot") leftSlot = t; if (t.name == "RightHandWeaponSlot") rightSlot = t; }
        if (leftSlot == null || rightSlot == null) throw new Exception("Slots das armas ausentes.");
        shield = CopyWeaponMesh(scene, "Weapon_Medium_Shield_01.prefab", leftSlot, lHand, out pAtt, out rAtt, out swordScale);
        if ((swordScale - Vector3.one).magnitude > 0.001f) throw new Exception("Escala inesperada do escudo.");
        shieldMesh = shield.GetComponent<MeshFilter>().sharedMesh; shieldVerts = shieldMesh.vertices;
        sword = CopyWeaponMesh(scene, "Weapon_Straight_Sword_01.prefab", rightSlot, rHand, out swordP, out swordQ, out swordScale);
        UpdateWeapons();
        sb.AppendLine("Player.prefab: avatar=" + animator.avatar.name + "; humanScale=" + F3(animator.humanScale) + "; escudo=" + shieldMesh.name + "; escala da mão=" + V3(lHand.lossyScale));
        sb.AppendLine("Root dos renders: deslocamento retargetado pelo Animator no avatar do Player; pode diferir do averageSpeed importado do avatar da fonte.");
    }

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

    static void UpdateWeapons()
    {
        shield.transform.SetPositionAndRotation(HandWorld(pAtt), lHand.rotation * rAtt);
        sword.transform.SetPositionAndRotation(rHand.position + rHand.rotation * swordP, rHand.rotation * swordQ);
    }

    static Vector3 ChestLocal(Vector3 p) { return Quaternion.Inverse(chest.rotation) * (p - chest.position); }
    static Vector3 ChestWorld(Vector3 p) { return chest.position + chest.rotation * p; }
    static float TimeAt(Reaction r, int f) { return Mathf.Min(f / FPS, r.source.length); }
    static bool ReplaceBinding(EditorCurveBinding b)
    {
        if (b.type != typeof(Animator) || b.path != "") return false;
        string n = b.propertyName;
        return n.StartsWith("Left Shoulder") || n.StartsWith("Left Arm") || n.StartsWith("Left Forearm") || n.StartsWith("Left Hand") || n.StartsWith("LeftHand.") || n.StartsWith("LeftHandT.") || n.StartsWith("LeftHandQ.");
    }

    static bool IsDamped(string n)
    {
        return n == "Spine Twist Left-Right" || n == "Chest Twist Left-Right" || n == "UpperChest Twist Left-Right"
            || n == "Spine Left-Right" || n == "Chest Left-Right" || n == "UpperChest Left-Right";
    }

    static Quaternion RootYaw()
    {
        Vector3 forward = Vector3.ProjectOnPlane(player.transform.forward, Vector3.up);
        return Quaternion.LookRotation(forward.normalized, Vector3.up);
    }

    static Vector3 RootLocal(Vector3 p) { return Quaternion.Inverse(RootYaw()) * (p - player.transform.position); }

    // Avaliar o Animator real em passos de meio frame, sem Play Mode nem cena persistente.
    static void EvaluateClip(AnimationClip clip, int count, Action<int, float> visit)
    {
        player.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
        animator.applyRootMotion = true;
        var graph = PlayableGraph.Create("Verificar bloqueio"); graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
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

    static HumanPose SourcePose(Reaction r, float t, bool damp)
    {
        var p = Sample(r.data, t);
        int k = Mathf.Clamp(Mathf.RoundToInt(t * FPS * 2f), 0, r.sourcePoses.Length - 1);
        // RootT/Q são body motion humanoid; não são o transform do root locomotor.
        // O Animator fornece o body no espaço do root retargetado para este avatar.
        p.bodyPosition = r.sourcePoses[k].bodyPosition;
        p.bodyRotation = r.sourcePoses[k].bodyRotation;
        if (damp) for (int i = 0; i < NM; i++) if (IsDamped(mn[i]))
        {
            float v0 = Ev(r.data, cn[i], 0);
            p.muscles[i] = v0 + r.damping * (p.muscles[i] - v0);
        }
        return p;
    }

    static bool IsSafe(Reaction r) { return r.failures.Count == 0; }

    static void Prepare(Reaction r)
    {
        r.sourcePoses = new HumanPose[2 * (r.count - 1) + 1];
        EvaluateClip(r.source, r.count, (k, t) =>
        {
            var pose = new HumanPose(); handler.GetHumanPose(ref pose);
            r.sourcePoses[k] = Clone(pose);
        });
        r.reachClamped = new bool[r.count];
        Apply(SourcePose(r, 0, false));
        Vector3 s0 = ChestLocal(lHand.position);
        var magnitude = new float[r.count]; float maximum = 0f;
        for (int f = 0; f < r.count; f++)
        {
            Apply(SourcePose(r, TimeAt(r, f), false));
            magnitude[f] = (ChestLocal(lHand.position) - s0).magnitude;
            if (magnitude[f] > maximum) { maximum = magnitude[f]; r.sourcePeak = f; }
        }
        r.envelopePeak = r.sourcePeak > 4 ? 3 : Mathf.Max(1, r.sourcePeak);
        r.envelope = new float[r.count]; r.corrections = new Vector3[r.count];
        for (int f = 0; f < r.count - 2; f++)
        {
            if (f <= r.envelopePeak)
            {
                float u = (float)f / r.envelopePeak;
                r.envelope[f] = 1f - (1f - u) * (1f - u);
            }
            else
            {
                float sum = 0f; int n = 0;
                for (int j = Mathf.Max(0, f - 1); j <= Mathf.Min(r.count - 1, f + 1); j++) { sum += magnitude[j]; n++; }
                r.envelope[f] = maximum > 1e-7f ? Mathf.Min(0.999f, sum / (n * maximum)) : 0f;
            }
        }
        Apply(Overlay(SourcePose(r, 0, true), guard));
        r.g = lHand.position; r.hint = ChestLocal(lFore.position);
        r.gq = lHand.rotation;
        r.chestStart = chest.position; r.chestRotationStart = chest.rotation;
        for (int f = 2; f < r.count; f++)
            r.corrections[f] = FindCorrection(r, TimeAt(r, f), r.envelope[f], Vector3.zero);
        r.corrections = SmoothCorrections(r.corrections);
        // A correção do frame 1 é apenas a rampa do valor necessário no frame 2.
        r.corrections[0] = Vector3.zero;
        r.corrections[1] = r.corrections[2] * 0.5f;
        for (int k = 0; k < r.sourcePoses.Length; k++)
        {
            float t = Mathf.Min(k / (2f * FPS), r.source.length);
            Apply(SourcePose(r, t, false)); r.twistBefore = Mathf.Max(r.twistBefore, ChestTwist());
            Apply(SourcePose(r, t, true)); r.twistAfter = Mathf.Max(r.twistAfter, ChestTwist());
        }
    }

    static float ChestTwist()
    {
        // Extrair só a torção em Y, removendo a orientação anatômica do osso na guarda.
        Quaternion q = chest.rotation * Quaternion.Inverse(guardChestRotation);
        float angle = 2f * Mathf.Atan2(q.y, q.w) * Mathf.Rad2Deg;
        return Mathf.Abs(Mathf.DeltaAngle(0, angle));
    }

    static Vector3[] SmoothCorrections(Vector3[] input)
    {
        var expanded = new Vector3[input.Length]; var output = new Vector3[input.Length];
        // Nenhuma janela lê ou escreve antes do frame 2. O frame 2 mantém o valor necessário.
        for (int f = 2; f < input.Length; f++)
            for (int j = Mathf.Max(2, f - 3); j <= Mathf.Min(input.Length - 1, f + 3); j++)
                expanded[f] = Vector3.Max(expanded[f], input[j]);
        output[2] = input[2];
        for (int f = 3; f < input.Length; f++)
        {
            for (int j = -2; j <= 2; j++) output[f] += expanded[Mathf.Clamp(f + j, 2, input.Length - 1)];
            output[f] /= 5f;
        }
        return output;
    }

    static void Target(Reaction r, float envelope, Vector3 correction, out Vector3 target, out Quaternion want, out bool clamped)
    {
        Quaternion delta = chest.rotation * Quaternion.Inverse(r.chestRotationStart);
        Vector3 offset = r.g - r.chestStart;
        target = r.g + (chest.position - r.chestStart) + 0.25f * (delta * offset - offset)
            + new Vector3(0f, 0.25f * r.amplitude, -r.amplitude) * envelope + correction;
        Quaternion recoil = Quaternion.AngleAxis(0.3f * r.tilt * envelope, Vector3.up)
            * Quaternion.AngleAxis(-r.tilt * envelope, Vector3.right);
        want = recoil * Quaternion.Slerp(r.gq, delta * r.gq, 0.25f);
        float reach = 0.97f * (Vector3.Distance(lUp.position, lFore.position) + Vector3.Distance(lFore.position, lHand.position));
        Vector3 fromShoulder = target - lUp.position;
        clamped = fromShoulder.magnitude > reach;
        if (clamped) target = lUp.position + fromShoulder.normalized * reach;
    }

    static HumanPose Solve(Reaction r, float t, float envelope, Vector3 correction)
    {
        var original = SourcePose(r, t, true); Apply(Overlay(original, guard));
        // Evitar qualquer round-trip ou IK no frame zero: a guarda é exata.
        if (t <= 0f) return Overlay(original, guard);
        Vector3 target; Quaternion want; bool clamped;
        Target(r, envelope, correction, out target, out want, out clamped);
        IK2(lUp, lFore, lHand, target, ChestWorld(r.hint));
        // Distribuir a orientação no cotovelo/ombro antes de torcer o antebraço.
        // Girar em torno de ombro-mão preserva o alvo e os comprimentos dos ossos.
        Vector3 desiredAxis = want * handAxis;
        Vector3 pivotAxis = (lHand.position - lUp.position).normalized;
        Quaternion upper = lUp.rotation;
        float wrist = Vector3.Angle(desiredAxis, lHand.position - lFore.position);
        if (wrist > 21.5f)
        {
            float best = wrist, angle = 0f;
            for (int step = 1; step <= 90; step++)
            {
                for (int sign = -1; sign <= 1; sign += 2)
                {
                    float candidate = step * 2f * sign;
                    lUp.rotation = Quaternion.AngleAxis(candidate, pivotAxis) * upper;
                    float bend = Vector3.Angle(desiredAxis, lHand.position - lFore.position);
                    if (bend < best) { best = bend; angle = candidate; }
                }
                if (best <= 21.5f) break;
            }
            lUp.rotation = Quaternion.AngleAxis(angle, pivotAxis) * upper;
        }
        SetHandRot(lFore, lHand, want);
        var solved = new HumanPose(); handler.GetHumanPose(ref solved);
        // O round-trip humanoid não pode modificar o corpo amortecido, root nem dedos.
        var result = Clone(original);
        for (int i = 0; i < NM; i++) if (IsLeftArmMuscle(mn[i]))
            result.muscles[i] = cn[i].StartsWith("LeftHand.") ? guard.muscles[i] : solved.muscles[i];
        Apply(result);
        return result;
    }

    static float HeadDistance(Matrix4x4 m)
    {
        Vector3 local = m.inverse.MultiplyPoint3x4(Bone(HumanBodyBones.Head).position);
        float distance = float.PositiveInfinity; int[] triangles = shieldMesh.triangles;
        for (int j = 0; j < triangles.Length; j += 3)
            distance = Mathf.Min(distance, TriangleDistance(local, shieldVerts[triangles[j]], shieldVerts[triangles[j + 1]], shieldVerts[triangles[j + 2]]));
        return distance;
    }

    static Vector3 FindCorrection(Reaction r, float t, float envelope, Vector3 initial)
    {
        Vector3 best = initial; float bestViolation = float.PositiveInfinity;
        // Primeiro frente em passos de 5 mm; altura extra somente se frente não liberar.
        for (int up = 0; up <= 40; up++)
        {
            for (int forward = 0; forward <= 80; forward++)
            {
                Vector3 correction = initial + new Vector3(0f, up * 0.005f, forward * 0.005f);
                Solve(r, t, envelope, correction);
                var m = ShieldMatrix();
                float pen = BodyPenetration(m, shieldVerts), head = HeadDistance(m);
                float violation = Mathf.Max(pen + 0.012f, 0.062f - head);
                if (violation < bestViolation) { bestViolation = violation; best = correction; }
                if (violation <= 0f) return correction;
            }
        }
        // O melhor candidato será medido e reprovado se necessário, sem abortar os demais.
        return best;
    }

    static AnimationClip Generate(Reaction r)
    {
        // Clonar também os dados nativos do humanoid evita arredondar o averageSpeed
        // quase zero do Ping ao reconstruir um asset vazio. A fonte permanece intacta.
        var clip = UnityEngine.Object.Instantiate(r.source); clip.name = r.name; clip.frameRate = FPS;
        foreach (var b in AnimationUtility.GetCurveBindings(r.source))
            AnimationUtility.SetEditorCurve(clip, b, AnimationUtility.GetEditorCurve(r.source, b));
        foreach (var b in AnimationUtility.GetObjectReferenceCurveBindings(r.source))
            AnimationUtility.SetObjectReferenceCurve(clip, b, AnimationUtility.GetObjectReferenceCurve(r.source, b));
        AnimationUtility.SetAnimationEvents(clip, AnimationUtility.GetAnimationEvents(r.source));
        foreach (var b in AnimationUtility.GetCurveBindings(clip)) if (ReplaceBinding(b)) AnimationUtility.SetEditorCurve(clip, b, null);
        if (r.damping < 1f) foreach (var b in AnimationUtility.GetCurveBindings(clip))
        {
            if (b.path != "" || b.type != typeof(Animator) || !IsDamped(b.propertyName)) continue;
            var curve = AnimationUtility.GetEditorCurve(clip, b); float v0 = curve.Evaluate(0);
            var damped = curve.keys;
            for (int j = 0; j < damped.Length; j++)
            {
                damped[j].value = v0 + r.damping * (damped[j].value - v0);
                damped[j].inTangent *= r.damping; damped[j].outTangent *= r.damping;
            }
            curve.keys = damped; AnimationUtility.SetEditorCurve(clip, b, curve);
        }
        var keys = new Keyframe[NM][];
        for (int i = 0; i < NM; i++) if (IsLeftArmMuscle(mn[i])) keys[i] = new Keyframe[r.count];
        for (int f = 0; f < r.count; f++)
        {
            float t = TimeAt(r, f);
            Apply(Overlay(SourcePose(r, t, true), guard));
            Vector3 target; Quaternion want; bool clamped;
            Target(r, r.envelope[f], r.corrections[f], out target, out want, out clamped);
            r.reachClamped[f] = clamped;
            var solved = Solve(r, t, r.envelope[f], r.corrections[f]);
            for (int i = 0; i < NM; i++) if (keys[i] != null)
            {
                keys[i][f] = new Keyframe(t, solved.muscles[i]);
            }
        }
        for (int i = 0; i < NM; i++) if (keys[i] != null)
        {
            var curve = new AnimationCurve(keys[i]);
            for (int k = 0; k < curve.length; k++)
            { AnimationUtility.SetKeyLeftTangentMode(curve, k, AnimationUtility.TangentMode.ClampedAuto); AnimationUtility.SetKeyRightTangentMode(curve, k, AnimationUtility.TangentMode.ClampedAuto); }
            AnimationUtility.SetEditorCurve(clip, EditorCurveBinding.FloatCurve("", typeof(Animator), cn[i]), curve);
        }
        var settings = AnimationUtility.GetAnimationClipSettings(r.source); settings.loopTime = false;
        AnimationUtility.SetAnimationClipSettings(clip, settings);
        return clip;
    }

    static Dictionary<string, AnimationCurve> Curves(AnimationClip clip)
    {
        var d = new Dictionary<string, AnimationCurve>();
        foreach (var b in AnimationUtility.GetCurveBindings(clip)) if (b.type == typeof(Animator)) d[b.propertyName] = AnimationUtility.GetEditorCurve(clip, b);
        return d;
    }

    // Distância exata ponto-triângulo, incluindo interiores das faces grandes.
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

    static void Measure(Reaction r)
    {
        r.failures.Clear();
        r.penetration = -1; r.headDistance = float.PositiveInfinity; r.minHand = float.PositiveInfinity;
        r.minHandHip = float.PositiveInfinity; r.maxWrist = 0; r.peak = 0; r.peakDelta = Vector3.zero;
        r.maxNormalAngle = 0f; r.maxLateral = 0; r.maxCorrection = 0; r.armStart = 0;
        r.dampingError = 0; r.fingerError = 0; r.preservedCurves = 0;
        foreach (var correction in r.corrections) r.maxCorrection = Mathf.Max(r.maxCorrection, correction.magnitude);
        var d = Curves(r.clip); var first = Sample(d, 0);
        for (int i = 0; i < NM; i++) if (IsLeftArmMuscle(mn[i]))
            r.armStart = Mathf.Max(r.armStart, Mathf.Abs(first.muscles[i] - guard.muscles[i]));
        if (r.armStart > 0.02f) r.failures.Add("frame 0: continuidade braço=" + F3(r.armStart) + " > 0,02");
        Vector3 start = Vector3.zero;
        EvaluateClip(r.clip, r.count, (k, t) =>
        {
            // Verificar também a transformação prescrita das curvas, sem tolerar
            // que a geometria aprovada esconda alterações fora do escopo.
            for (int i = 0; i < NM; i++)
            {
                if (IsDamped(mn[i]))
                {
                    float v0 = Ev(r.data, cn[i], 0);
                    float expected = v0 + r.damping * (Ev(r.data, cn[i], t) - v0);
                    r.dampingError = Mathf.Max(r.dampingError, Mathf.Abs(Ev(d, cn[i], t) - expected));
                }
                if (cn[i].StartsWith("LeftHand."))
                    r.fingerError = Mathf.Max(r.fingerError, Mathf.Abs(Ev(d, cn[i], t) - guard.muscles[i]));
            }
            var m = ShieldMatrix(); Vector3 center = RootLocal(m.MultiplyPoint3x4(shieldMesh.bounds.center));
            if (k == 0) start = center;
            Vector3 delta = center - start;
            float lateral = Mathf.Abs(delta.x);
            Vector3 normal = Vector3.ProjectOnPlane(lHand.rotation * rAtt * Vector3.forward, Vector3.up);
            float angle = normal.sqrMagnitude > 1e-8f ? Vector3.Angle(RootYaw() * Vector3.forward, normal) : 180f;
            float pen = BodyPenetration(m, shieldVerts), head = HeadDistance(m);
            float wrist = Vector3.Angle(lHand.rotation * handAxis, lHand.position - lFore.position);
            float hip = lHand.position.y - Bone(HumanBodyBones.Hips).position.y;
            r.maxNormalAngle = Mathf.Max(r.maxNormalAngle, angle); r.maxLateral = Mathf.Max(r.maxLateral, lateral);
            if (delta.magnitude > r.peakDelta.magnitude) { r.peakDelta = delta; r.peak = k / 2f; }
            if (pen > r.penetration) { r.penetration = pen; r.penetrationTime = t; }
            r.headDistance = Mathf.Min(r.headDistance, head); r.maxWrist = Mathf.Max(r.maxWrist, wrist);
            r.minHand = Mathf.Min(r.minHand, RootLocal(lHand.position).y); r.minHandHip = Mathf.Min(r.minHandHip, hip);
            var reasons = new List<string>();
            if (angle > 25f) reasons.Add("normal=" + F3(angle) + " > 25 graus");
            if (lateral > 0.12f) reasons.Add("lateral=" + F3(lateral) + " > 0,12 m");
            if (pen > -0.01f) reasons.Add("penetração=" + F3(pen) + " > -0,01 m");
            if (head < 0.06f) reasons.Add("cabeça=" + F3(head) + " < 0,06 m");
            if (wrist > 22f) reasons.Add("punho=" + F3(wrist) + " > 22 graus");
            if (hip < 0f) reasons.Add("mão abaixo do quadril=" + F3(hip));
            if (reasons.Count > 0) r.failures.Add("frame " + F3(k / 2f) + ": " + string.Join("; ", reasons.ToArray()));
        });
        float speedDifference = (r.clip.averageSpeed - r.source.averageSpeed).magnitude;
        float sourceSpeed = r.source.averageSpeed.magnitude;
        r.speedError = sourceSpeed > 0f ? speedDifference / sourceSpeed : (speedDifference == 0f ? 0f : float.PositiveInfinity);
        if (r.speedError > 0.02f) r.failures.Add("averageSpeed: erro=" + F3(100 * r.speedError) + "% > 2%");
        if (r.dampingError > 0.00001f) r.failures.Add("Amortecimento divergente: erro=" + r.dampingError.ToString("G9", Inv));
        if (r.fingerError > 0.00001f) r.failures.Add("Dedos divergentes da guarda: erro=" + r.fingerError.ToString("G9", Inv));
        foreach (var b in AnimationUtility.GetCurveBindings(r.clip))
            if (b.type == typeof(Animator) && (b.propertyName.StartsWith("LeftHandT.") || b.propertyName.StartsWith("LeftHandQ.")))
                r.failures.Add("Alvo IK antigo não removido: " + b.propertyName);
        if (!r.clip.isHumanMotion || r.clip.name != r.name || r.clip.isLooping) r.failures.Add("Nome/tipo/loop inválido");
        foreach (var b in AnimationUtility.GetCurveBindings(r.source))
        {
            if (ReplaceBinding(b) || (r.damping < 1f && b.type == typeof(Animator) && b.path == "" && IsDamped(b.propertyName))) continue;
            var a = AnimationUtility.GetEditorCurve(r.source, b); var c = AnimationUtility.GetEditorCurve(r.clip, b);
            bool same = c != null && a.length == c.length;
            if (same) { var ak = a.keys; var ck = c.keys; for (int j = 0; j < ak.Length; j++) if (!ak[j].Equals(ck[j])) same = false; }
            if (!same) r.failures.Add("Curva preservada divergente: " + b.propertyName);
            else r.preservedCurves++;
        }
        int last = r.count - 1;
        r.frames = new[] { 0, 1, 2, 3, 4, 6, (r.envelopePeak + last) / 2, last };
        r.accepted = IsSafe(r);
    }

    static bool SaveClip(Reaction r)
    {
        string path = ClipDir + r.name + ".anim";
        var settings = AnimationUtility.GetAnimationClipSettings(r.source); settings.loopTime = false;
        var existing = AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
        byte[] previousBytes = File.Exists(path) ? File.ReadAllBytes(path) : null;
        AnimationClip candidate = r.clip;
        if (existing != null) { EditorUtility.CopySerialized(r.clip, existing); AnimationUtility.SetAnimationClipSettings(existing, settings); EditorUtility.SetDirty(existing); }
        else { AssetDatabase.CreateAsset(r.clip, path); existing = r.clip; AnimationUtility.SetAnimationClipSettings(existing, settings); }
        // Salvar só este asset: SaveAssets afetaria outras tarefas com assets sujos.
        AssetDatabase.SaveAssetIfDirty(existing);
        AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
        r.clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
        Measure(r);
        if (r.accepted) return true;
        // Restaurar apenas nossa tentativa se a importação mudar o resultado aprovado.
        if (previousBytes != null)
        {
            File.WriteAllBytes(path, previousBytes);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
        }
        r.clip = candidate;
        return false;
    }

    static void Report(Reaction r)
    {
        sb.AppendLine("\nVERIFICAÇÃO " + r.name + " (" + (r.saved ? "asset gravado e reimportado" : "candidato em memória; asset anterior mantido") + ")");
        sb.AppendLine("  Estado=" + (r.accepted ? "APROVADO" : "REPROVADO; NÃO GRAVADO") + "; amostragem: todos os frames + meios de frame pelo Animator com root motion.");
        var d = Curves(r.clip);
        sb.AppendLine("  Continuidade braço/frame 0=" + F3(r.armStart) + "; limite=0,02. Correção frame 0=" + V3(r.corrections[0]) + "; frame 1=" + V3(r.corrections[1]) + "; frame 2=" + V3(r.corrections[2]));
        ReportContinuity("início (corpo; informativo)", Sample(d, 0)); ReportContinuity("fim (corpo; informativo)", Sample(d, r.clip.length));
        sb.AppendLine("  averageSpeed origem=" + r.source.averageSpeed.ToString("F9") + "; " + (r.saved ? "asset gravado" : "candidato") + "=" + r.clip.averageSpeed.ToString("F9") + " m/s; erro relativo=" + (100 * r.speedError).ToString("F4", Inv) + "%; limite=2% (sem piso no denominador).");
        sb.AppendLine("  Curvas preservadas idênticas chave a chave=" + r.preservedCurves + " (incluindo RootT/Q); erro máximo amortecimento=" + r.dampingError.ToString("G9", Inv) + "; erro dedos=" + r.fingerError.ToString("G9", Inv) + "; LeftHandT/Q removidas; loop=False.");
        sb.AppendLine("  Envelope: pico=" + r.envelopePeak + "; pico original de m(t)=" + r.sourcePeak + "; A=" + F3(r.amplitude) + " m; R=" + F3(r.tilt) + " graus; últimos dois frames e=0.");
        sb.AppendLine("  Torção máxima UpperChest/root antes=" + F3(r.twistBefore) + "; depois=" + F3(r.twistAfter) + " graus; k=" + F3(r.damping) + "; torção Y relativa à orientação anatômica da guarda.");
        var clamped = new List<string>(); for (int f = 0; f < r.count; f++) if (r.reachClamped[f]) clamped.Add(f.ToString());
        sb.AppendLine("  Alcance limitado a 0,97: " + clamped.Count + "/" + r.count + " frames; frames=" + string.Join(", ", clamped.ToArray()));
        sb.AppendLine("  Deslocamento máximo centro/root=" + V3(r.peakDelta) + " m; frame=" + F3(r.peak) + "; lateral absoluto máximo=" + F3(r.maxLateral) + " m (limite 0,12).");
        sb.AppendLine("  Ângulo máximo normal horizontal/forward root=" + F3(r.maxNormalAngle) + " graus (limite 25); correção máxima colisão=" + F3(r.maxCorrection) + " m.");
        sb.AppendLine("  Penetração máxima=" + F3(r.penetration) + " m (limite -0,01); frame=" + F3(r.penetrationTime * FPS) + "; cabeça mínima=" + F3(r.headDistance) + " m (limite 0,06); punho máximo=" + F3(r.maxWrist) + " graus (limite 22).");
        sb.AppendLine("  Altura mínima mão/root=" + F3(r.minHand) + " m; mão-quadril mínimo=" + F3(r.minHandHip) + " m.");
        foreach (var failure in r.failures) sb.AppendLine("  FALHA " + failure);
        sb.AppendLine("  Renders: frames=" + string.Join(", ", Array.ConvertAll(r.frames, x => x.ToString())) + "; linhas: 3/4 frontal-esquerdo; lateral esquerda; FRONTAL pura no forward do root. Grade=0,5 m.");
    }

    static string PenetrationPart()
    {
        HumanBodyBones[] a = { HumanBodyBones.Hips, HumanBodyBones.Chest, HumanBodyBones.Neck, HumanBodyBones.LeftUpperLeg, HumanBodyBones.LeftLowerLeg, HumanBodyBones.RightUpperLeg, HumanBodyBones.RightLowerLeg, HumanBodyBones.RightUpperArm, HumanBodyBones.RightLowerArm };
        HumanBodyBones[] b = { HumanBodyBones.Chest, HumanBodyBones.Neck, HumanBodyBones.Head, HumanBodyBones.LeftLowerLeg, HumanBodyBones.LeftFoot, HumanBodyBones.RightLowerLeg, HumanBodyBones.RightFoot, HumanBodyBones.RightLowerArm, HumanBodyBones.RightHand };
        float[] radius = { 0.15f, 0.14f, 0.07f, 0.085f, 0.06f, 0.085f, 0.06f, 0.06f, 0.05f };
        float worst = -100; int at = 0; var m = ShieldMatrix();
        for (int i = 0; i < a.Length; i++) foreach (var v in shieldVerts)
        {
            Vector3 p = m.MultiplyPoint3x4(v);
            float pen = radius[i] - (p - ClosestOnSeg(Bone(a[i]).position, Bone(b[i]).position, p)).magnitude;
            if (pen > worst) { worst = pen; at = i; }
        }
        return a[at] + " -> " + b[at] + ", " + F3(worst) + " m";
    }

    static void ReportContinuity(string label, HumanPose p)
    {
        var indices = new List<int>(); for (int i = 0; i < NM; i++) if (!IsLeftArmMuscle(mn[i])) indices.Add(i);
        indices.Sort((a, b) => Mathf.Abs(p.muscles[b] - guard.muscles[b]).CompareTo(Mathf.Abs(p.muscles[a] - guard.muscles[a])));
        float maximum = Mathf.Abs(p.muscles[indices[0]] - guard.muscles[indices[0]]);
        sb.AppendLine("  Continuidade " + label + ": máximo=" + F3(maximum) + "; alvo <=0,05: " + (maximum <= 0.05f ? "PASS" : "FORA DO ALVO"));
        if (maximum > 0.05f) for (int k = 0; k < 3; k++)
        { int i = indices[k]; sb.AppendLine("    " + mn[i] + ": delta=" + F3(p.muscles[i] - guard.muscles[i]) + "; gerado=" + F3(p.muscles[i]) + "; guarda=" + F3(guard.muscles[i])); }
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

    static void RenderSet(AnimationClip clip, int[] frames, string filename)
    {
        var sheet = new Texture2D(8 * TW, 3 * TH, TextureFormat.RGB24, false);
        try
        {
            // Enquadramento constante: cerca de 75% da altura, seguindo só o root.
            cam.orthographicSize = 1.08f;
            for (int row = 0; row < 3; row++)
            {
                player.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                animator.applyRootMotion = true;
                var graph = PlayableGraph.Create("BlockReactionPreview"); graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                try
                {
                    var playable = AnimationClipPlayable.Create(graph, clip); playable.SetApplyFootIK(false); playable.SetApplyPlayableIK(false);
                    var output = AnimationPlayableOutput.Create(graph, "Player", animator); output.SetSourcePlayable(playable);
                    graph.Play(); graph.Evaluate(0);
                    int current = 0;
                    for (int col = 0; col < 8; col++)
                    {
                        while (current < frames[col])
                        {
                            Vector3 previousPosition = player.transform.position;
                            Quaternion previousRotation = player.transform.rotation;
                            graph.Evaluate(1f / FPS);
                            // O prefab tem OnAnimatorMove. Na cópia de preview os scripts estão
                            // desativados; aplicar explicitamente o delta extraído pelo Animator.
                            player.transform.SetPositionAndRotation(previousPosition + animator.deltaPosition, previousRotation * animator.deltaRotation);
                            current++;
                        }
                        Vector3 target = player.transform.position + new Vector3(0, 0.9f, 0);
                        cam.transform.position = target + RootYaw() * (row == 0 ? new Vector3(-4.5f, 0.55f, 4.5f) : row == 1 ? new Vector3(-6f, 0.45f, 0) : new Vector3(0, 0, 6f));
                        cam.transform.LookAt(target);
                        UpdateWeapons(); cam.Render();
                        RenderTexture.active = rt; sheet.ReadPixels(new Rect(0, 0, TW, TH), col * TW, (2 - row) * TH); RenderTexture.active = null;
                    }
                    if (row == 0) sb.AppendLine("  Root final render " + clip.name + "=" + V3(player.transform.position) + " m; arquivo=" + Path.GetFileName(filename));
                }
                finally { graph.Destroy(); animator.applyRootMotion = false; }
            }
            sheet.Apply(); File.WriteAllBytes(filename, sheet.EncodeToPNG());
        }
        finally { RenderTexture.active = null; UnityEngine.Object.DestroyImmediate(sheet); }
    }
}
