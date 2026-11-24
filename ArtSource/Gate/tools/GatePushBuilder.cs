// Push_Gate_01: o jogador empurra o Portão da Colheita com as duas mãos.
// Coreografia: passo e mãos no portão; empurra devagar (com tremor de força) e a ferrugem escorrega num solavanco;
// agacha e encosta para tomar impulso; o tranco final estende tudo de uma vez; o portão dispara e ele acompanha
// com um passo de embalo antes de voltar ao idle.
// As folhas seguem ArenaGateInteractable.AnguloDaAbertura, a mesma curva do jogo: as mãos ficam presas à folha.
// Base: CaldeiraActivateBuilder (IK de duas mãos, punho <= 22°, passos sem deslize, validação, estado no controller).
// Fora de Assets: compilado em memória pelo execute_code (CodeDom por reflexão). Run("render" | "save" | "verify", pasta).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;
using UnityEngine.SceneManagement;

public static class GatePushBuilder
{
    const string IdlePath = "Assets/Addons/Nephilite Studios/Straight Sword Animation Set/Animations/core/core_main_idle_01.fbx";
    const string ModelPath = "Assets/Synty/PolygonFantasyHeroCharacters/Models/ModularCharacters.fbx";
    const string PlayerPrefabPath = "Assets/Prefabs/Characters/Player.prefab";
    const string OutClipPath = "Assets/Art/Animations/Humanoid/_Core/Interaction/Push_Gate_01.anim";
    const string ControllerPath = "Assets/Data/Animator Controllers/Humanoid.controller";
    const string ClipName = "Push_Gate_01";
    const float FPS = 30f;
    static readonly float Duration = ArenaGateInteractable.DuracaoDaAbertura;

    // Geometria (espaço de reprodução: raiz no Socket_Empurrar, olhando +Z para a arena)
    const float D0 = .80f;        // face das folhas (o corpo inclinado precisa de espaço: ombros vão ~25 cm à frente)
    const float HINGE = 3.17f;    // x das dobradiças
    const float LEAF_T = .45f;    // espessura da folha (dobradiça no canto de trás)
    const float HAND_X = .30f;    // mãos na largura dos ombros, a 30 cm do encontro das folhas
    const float HAND_Y = 1.30f;   // altura do contato (peito/ombro com o corpo inclinado)
    const float ADV = .82f;       // avanço total

    public static float[] tempos;    // prévia: instantes e vistas (null = padrão)
    public static string[] vistas;
    public static bool maoDireitaAberta = true;    // as duas mãos espalmadas no portão (pedido do usuário)

    // ---- chaves do corpo (tempo, avanço do CoM, descida do quadril, inclinação, cabeça baixa, tremor) ----
    static readonly float[] KT  = { 0f, .40f, .70f, 1.00f, 1.12f, 1.40f, 2.15f, 2.45f, 2.75f, 2.95f, 3.15f, 3.45f, 3.90f, 4.20f, 4.50f };
    static readonly float[] KZ  = { 0f, .06f, .09f, .13f, .16f, .23f, .31f, .37f, .39f, .52f, .62f, .74f, .80f, .82f, .82f };
    static readonly float[] KY  = { 0f, -.05f, -.10f, -.11f, -.12f, -.11f, -.12f, -.17f, -.18f, -.07f, -.05f, -.03f, -.01f, 0f, 0f };
    static readonly float[] KL  = { 0f, 14f, 28f, 31f, 36f, 32f, 34f, 38f, 39f, 22f, 26f, 14f, 4f, 0f, 0f };   // vai quase toda para o giro do quadril
    static readonly float[] KN  = { 0f, 2f, 8f, 10f, 4f, 8f, 12f, -6f, -8f, 4f, 6f, 2f, 0f, 0f, 0f };
    static readonly float[] KTR = { 0f, 0f, .5f, .8f, .2f, .6f, 1f, .2f, 0f, 0f, 0f, 0f, 0f, 0f, 0f };

    // ---- passos: pé (0 esq, 1 dir), início, fim, avanço z, altura ----
    static readonly float[,] STEPS = {
        { 0, .10f, .42f, .24f, .08f },   // esquerdo à frente: base de empurrar
        { 1, 1.16f, 1.40f, .14f, .07f }, // direito acompanha quando a ferrugem escorrega
        { 0, 2.20f, 2.46f, .14f, .06f }, // esquerdo planta mais à frente para o tranco
        { 1, 3.00f, 3.40f, .68f, .10f }, // direito: passada larga do embalo
        { 0, 3.50f, 3.90f, .44f, .06f }, // esquerdo fecha a base
    };

    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    static StringBuilder sb;
    static Animator animator; static HumanPoseHandler handler; static float HS; static int NM; static string[] mn, cn;
    static GameObject player;
    static HumanPose idle, idleLimited; static AnimationClip idleClip;
    static Vector3 toeOffset;   // da articulação do pé direito até a ponta da bota, no chão
    static Vector3[] feet = new Vector3[2], fingerLocal = new Vector3[2], palmLocal = new Vector3[2], contactLocal = new Vector3[2], wristAxis = new Vector3[2];
    static Quaternion[] footRot = new Quaternion[2];
    static Vector3 playbackOffset; static float spineSign, ccRadius;
    static Transform[] upper = new Transform[2], fore = new Transform[2], hand = new Transform[2], thigh = new Transform[2], shin = new Transform[2], foot = new Transform[2];
    static float[] sole = new float[2];
    static SkinnedMeshRenderer[] bootMeshes;
    static readonly List<UnityEngine.Object> owned = new List<UnityEngine.Object>();
    static Camera cam; static PlayableGraph renderGraph;
    static Transform[] previewLeaves = new Transform[2];

    static string F3(float v) { return v.ToString("F3", Inv); }
    static string V3(Vector3 v) { return "(" + F3(v.x) + "," + F3(v.y) + "," + F3(v.z) + ")"; }
    static float Ev(Dictionary<string, AnimationCurve> d, string k, float t) { AnimationCurve c; return d.TryGetValue(k, out c) ? c.Evaluate(t) : 0f; }
    static float SStep(float x) { x = Mathf.Clamp01(x); return x * x * (3f - 2f * x); }
    static float Ramp(float a, float b, float t) { return SStep(Mathf.InverseLerp(a, b, t)); }
    static float Env(float t, float in0, float in1, float out0, float out1) { return Ramp(in0, in1, t) * (1f - Ramp(out0, out1, t)); }
    static Transform Bone(HumanBodyBones b) { return animator.GetBoneTransform(b); }
    static int MI(string name) { int i = Array.IndexOf(mn, name); if (i < 0) throw new Exception("musculo inexistente: " + name); return i; }
    static void Add(ref HumanPose p, string m, float value) { p.muscles[MI(m)] += value; }

    // Catmull-Rom nas chaves (tempos não uniformes), pontas presas
    static float Spl(float[] V, float t)
    {
        int n = KT.Length; if (t <= KT[0]) return V[0]; if (t >= KT[n - 1]) return V[n - 1];
        int i = 0; while (i < n - 2 && t > KT[i + 1]) i++;
        float dt = KT[i + 1] - KT[i], u = (t - KT[i]) / dt, u2 = u * u, u3 = u2 * u;
        float m0 = i == 0 ? 0f : (V[i + 1] - V[i - 1]) / (KT[i + 1] - KT[i - 1]);
        float m1 = i + 2 >= n ? 0f : (V[i + 2] - V[i]) / (KT[i + 2] - KT[i]);
        return (2 * u3 - 3 * u2 + 1) * V[i] + (u3 - 2 * u2 + u) * dt * m0 + (-2 * u3 + 3 * u2) * V[i + 1] + (u3 - u2) * dt * m1;
    }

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
    static void SolveLeg(Transform up, Transform low, Transform ft, Vector3 tp, Quaternion tq)
    {
        IK2(up, low, ft, tp, low.position + Vector3.forward * 0.30f);
        ft.rotation = tq;
    }
    // a torção em torno do antebraço vai para o antebraço (o punho humanoid só tem 2 graus de liberdade)
    static void SetHandRot(Transform fo, Transform h, Quaternion want)
    {
        Vector3 ax = (h.position - fo.position).normalized;
        Quaternion delta = want * Quaternion.Inverse(h.rotation);
        Vector3 pr = Vector3.Project(new Vector3(delta.x, delta.y, delta.z), ax);
        var twist = new Quaternion(pr.x, pr.y, pr.z, delta.w);
        float m = Mathf.Sqrt(twist.x * twist.x + twist.y * twist.y + twist.z * twist.z + twist.w * twist.w);
        if (m > 1e-5f) fo.rotation = new Quaternion(twist.x / m, twist.y / m, twist.z / m, twist.w / m) * fo.rotation;
        h.rotation = want;
    }

    // ---- portão (espaço de reprodução) ----
    static float Ang(float t) { return ArenaGateInteractable.AnguloDaAbertura(Mathf.Max(t, 0f)); }
    static Vector3 DoorPoint(int i, float t, float y)   // ponto da face da folha onde a mão i encosta
    {
        float s = i == 0 ? -1f : 1f, th = Ang(t) * Mathf.Deg2Rad, c = Mathf.Cos(th), sn = Mathf.Sin(th), d = HINGE - HAND_X;
        return new Vector3(s * (HINGE - d * c - LEAF_T * sn), y, D0 + LEAF_T + d * sn - LEAF_T * c);
    }
    static Vector3 DoorNormal(int i, float t)            // aponta para o jogador
    {
        float s = i == 0 ? -1f : 1f, th = Ang(t) * Mathf.Deg2Rad;
        return new Vector3(-s * Mathf.Sin(th), 0f, -Mathf.Cos(th));
    }
    static float SeamZ(float t) { float th = Ang(t) * Mathf.Deg2Rad; return D0 + LEAF_T + HINGE * Mathf.Sin(th) - LEAF_T * Mathf.Cos(th); }

    // ---- pés ----
    static float StepW(int k, float t) { return Ramp(STEPS[k, 1], STEPS[k, 2], t); }
    static float HeelRaise(float t) { return 22f * Env(t, 2.76f, 2.94f, 3.02f, 3.20f); }
    static Vector3 FootTarget(int i, float t)
    {
        Vector3 p = feet[i];
        for (int k = 0; k < STEPS.GetLength(0); k++)
        {
            if ((int)STEPS[k, 0] != i) continue;
            float u = Mathf.InverseLerp(STEPS[k, 1], STEPS[k, 2], t);
            p.z += STEPS[k, 3] * StepW(k, t);
            if (u > 0f && u < 1f) p.y += Mathf.Sin(u * Mathf.PI) * STEPS[k, 4];
        }
        float a = HeelRaise(t);
        if (i == 1 && a > 0f) { Vector3 piv = p + toeOffset; p = piv + Quaternion.AngleAxis(a, Vector3.right) * (p - piv); }   // sobe na ponta da bota
        return p;
    }
    static Quaternion FootRot(int i, float t) { return i == 1 ? Quaternion.AngleAxis(HeelRaise(t), Vector3.right) * footRot[i] : footRot[i]; }
    static float Planted(int i, float t)   // 1 = pé parado no chão
    {
        if (i == 1 && HeelRaise(t) > .01f) return 0f;
        for (int k = 0; k < STEPS.GetLength(0); k++) if ((int)STEPS[k, 0] == i && t > STEPS[k, 1] - .02f && t < STEPS[k, 2] + .02f) return 0f;
        return 1f;
    }

    public static string Run(string mode, string outDir)
    {
        if (EditorApplication.isPlaying) throw new InvalidOperationException("Rode fora do Play Mode.");
        sb = new StringBuilder(); owned.Clear();
        var scene = EditorSceneManager.NewPreviewScene();
        try
        {
            Setup(scene);
            if (mode == "diag") { Diag(); return sb.ToString(); }
            if (mode == "verify") Verify(AssetDatabase.LoadAssetAtPath<AnimationClip>(OutClipPath));
            else
            {
                var poses = new List<HumanPose>();
                int nf = Mathf.RoundToInt(Duration * FPS);
                for (int f = 0; f <= nf; f++) poses.Add(PoseAt(f / FPS));
                var clip = MakeClip(poses); owned.Add(clip);
                if (mode == "save") { if (!Verify(clip)) throw new Exception("Validacao falhou; nada foi salvo."); Save(clip); Verify(AssetDatabase.LoadAssetAtPath<AnimationClip>(OutClipPath)); }
                else if (mode == "render") { Verify(clip); Render(scene, clip, outDir); }
                else throw new ArgumentException("Use render, save ou verify.");
            }
        }
        catch (Exception e) { sb.AppendLine("EXCEPTION: " + e); }
        finally
        {
            if (renderGraph.IsValid()) renderGraph.Destroy();
            if (handler != null) { handler.Dispose(); handler = null; }
            EditorSceneManager.ClosePreviewScene(scene);
            foreach (var o in owned) if (o != null) UnityEngine.Object.DestroyImmediate(o);
        }
        return sb.ToString();
    }

    static GameObject Spawn(string path, Scene scene)
    {
        var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path), scene);
        go.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
        foreach (var b in go.GetComponentsInChildren<MonoBehaviour>(true)) if (b != null) UnityEngine.Object.DestroyImmediate(b);
        foreach (var r in go.GetComponentsInChildren<Rigidbody>(true)) r.isKinematic = true;
        foreach (var s in go.GetComponentsInChildren<SkinnedMeshRenderer>(true)) { s.updateWhenOffscreen = true; typeof(SkinnedMeshRenderer).GetProperty("forceMatrixRecalculationPerRender", System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).SetValue(s, true, null); }
        return go;
    }

    static void Setup(Scene scene)
    {
        player = Spawn(PlayerPrefabPath, scene); animator = player.GetComponent<Animator>();
        animator.runtimeAnimatorController = null; animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
        animator.applyRootMotion = true; HS = animator.humanScale;
        ccRadius = player.GetComponent<CharacterController>().radius;
        player.GetComponent<CharacterController>().enabled = false;
        if (animator.avatar != AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath).GetComponent<Animator>().avatar) throw new Exception("Avatar do jogador difere do Synty.");
        handler = new HumanPoseHandler(animator.avatar, player.transform);
        mn = HumanTrait.MuscleName; NM = mn.Length; cn = (string[])mn.Clone();
        string[] sides = { "Left", "Right" }, fingers = { "Thumb", "Index", "Middle", "Ring", "Little" };
        for (int i = 0; i < NM; i++) foreach (var s in sides) foreach (var f in fingers) { string pre = s + " " + f + " "; if (mn[i].StartsWith(pre)) cn[i] = s + "Hand." + f + "." + mn[i].Substring(pre.Length); }
        idle = Sample(Load(IdlePath, out idleClip), 0);
        idleLimited = Clone(idle);
        // o idle original dobra o punho esquerdo 23,7°; isto o traz abaixo de 22° sem passar de 0,02 de músculo
        idleLimited.muscles[MI("Left Hand Down-Up")] -= .0199f;
        idleLimited.muscles[MI("Left Hand In-Out")] -= .0199f;
        for (int i = 0; i < 2; i++)
        {
            bool l = i == 0;
            upper[i] = Bone(l ? HumanBodyBones.LeftUpperArm : HumanBodyBones.RightUpperArm);
            fore[i] = Bone(l ? HumanBodyBones.LeftLowerArm : HumanBodyBones.RightLowerArm);
            hand[i] = Bone(l ? HumanBodyBones.LeftHand : HumanBodyBones.RightHand);
            thigh[i] = Bone(l ? HumanBodyBones.LeftUpperLeg : HumanBodyBones.RightUpperLeg);
            shin[i] = Bone(l ? HumanBodyBones.LeftLowerLeg : HumanBodyBones.RightLowerLeg);
            foot[i] = Bone(l ? HumanBodyBones.LeftFoot : HumanBodyBones.RightFoot);
        }
        var zero = Clone(idle); zero.muscles = new float[NM]; handler.SetHumanPose(ref zero);
        Quaternion chest0 = Bone(HumanBodyBones.Chest).rotation;
        var leanTest = Clone(zero); leanTest.muscles[MI("Spine Front-Back")] = .5f; handler.SetHumanPose(ref leanTest);
        float angleTest; Vector3 axisTest; Quaternion leanDelta = Bone(HumanBodyBones.Chest).rotation * Quaternion.Inverse(chest0); leanDelta.ToAngleAxis(out angleTest, out axisTest);
        if (angleTest > 180) angleTest -= 360; spineSign = Mathf.Sign(angleTest * axisTest.x);
        for (int i = 0; i < 2; i++)
        {
            handler.SetHumanPose(ref zero);
            var mid = Bone(i == 0 ? HumanBodyBones.LeftMiddleProximal : HumanBodyBones.RightMiddleProximal);
            var idx = Bone(i == 0 ? HumanBodyBones.LeftIndexProximal : HumanBodyBones.RightIndexProximal);
            var outer = Bone(i == 0 ? HumanBodyBones.LeftLittleProximal : HumanBodyBones.RightLittleProximal); if (outer == null) outer = mid;
            wristAxis[i] = hand[i].InverseTransformDirection((hand[i].position - fore[i].position).normalized);
            fingerLocal[i] = hand[i].InverseTransformDirection((mid.position - hand[i].position).normalized);
            var across = hand[i].InverseTransformDirection((idx.position - outer.position).normalized);
            palmLocal[i] = Vector3.Cross(fingerLocal[i], across).normalized * (i == 0 ? 1 : -1);
            var tip = Bone(i == 0 ? HumanBodyBones.LeftMiddleDistal : HumanBodyBones.RightMiddleDistal);
            Vector3 tipBefore = hand[i].InverseTransformPoint(tip.position);
            var curled = Clone(zero); curled.muscles[MI((i == 0 ? "Left" : "Right") + " Middle 1 Stretched")] = -.5f; handler.SetHumanPose(ref curled);
            if (Vector3.Dot(palmLocal[i], hand[i].InverseTransformPoint(tip.position) - tipBefore) < 0) palmLocal[i] = -palmLocal[i];
            // centro da palma (5 cm para os dedos, 2 cm para o lado da palma), na escala 0,01 do osso do Synty
            contactLocal[i] = hand[i].InverseTransformVector(hand[i].TransformDirection(fingerLocal[i]) * .05f + hand[i].TransformDirection(palmLocal[i]) * .02f);
        }
        handler.SetHumanPose(ref idle);
        playbackOffset = new Vector3(idle.bodyPosition.x * HS, 0, idle.bodyPosition.z * HS);
        for (int i = 0; i < 2; i++) { feet[i] = foot[i].position; footRot[i] = foot[i].rotation; sole[i] = foot[i].position.y; }
        var boots = new List<SkinnedMeshRenderer>(); foreach (var r in player.GetComponentsInChildren<SkinnedMeshRenderer>()) if (r.name.StartsWith("Chr_Leg")) boots.Add(r); bootMeshes = boots.ToArray();
        float idleMeshMin = 999; foreach (var r in bootMeshes) idleMeshMin = Mathf.Min(idleMeshMin, SkinBounds(r).min.y);
        float groundLift = Mathf.Max(0, .0015f - idleMeshMin); idleLimited.bodyPosition.y += groundLift / HS;
        for (int i = 0; i < 2; i++) { feet[i].y += groundLift; sole[i] += groundLift; }
        float bestZ = -9f; Vector3 toeTip = feet[1] + new Vector3(0, 0, .15f);
        foreach (var r in bootMeshes) foreach (var v in SkinPoints(r)) if (v.x > .05f && v.y < .04f && v.z > bestZ) { bestZ = v.z; toeTip = v; }
        toeOffset = new Vector3(0f, .0015f - feet[1].y, toeTip.z - feet[1].z);
        sb.AppendLine("SETUP spineSign=" + spineSign + " ccRadius=" + F3(ccRadius) + " groundLift=" + groundLift.ToString("F5", Inv) + " feet=" + V3(feet[0]) + "/" + V3(feet[1]) + " playbackOffset=" + V3(playbackOffset));
    }

    // mede para onde a cabeça vai com cada ajuste (sinais da coluna e do giro do quadril)
    static void Diag()
    {
        Transform head = Bone(HumanBodyBones.Head), hips = Bone(HumanBodyBones.Hips);
        System.Action<string, HumanPose> rep = (name, q) => { handler.SetHumanPose(ref q); sb.AppendLine(name + " cabeca-quadril z=" + F3(head.position.z - hips.position.z) + " y=" + F3(head.position.y - hips.position.y)); };
        rep("idle", Clone(idleLimited));
        foreach (float v in new float[] { -.4f, .4f })
        {
            var q = Clone(idleLimited); q.muscles[MI("Spine Front-Back")] += v; q.muscles[MI("Chest Front-Back")] += v; q.muscles[MI("UpperChest Front-Back")] += v; rep("coluna " + v, q);
        }
        foreach (float a in new float[] { -15f, 15f })
        {
            var q = Clone(idleLimited); q.bodyRotation = Quaternion.AngleAxis(a, Vector3.right) * q.bodyRotation; rep("quadril pitch " + a, q);
        }
    }

    static HumanPose PoseAt(float t)
    {
        if (t < 1e-5f) return Clone(idleLimited);
        if (t >= Duration - 1e-5f) { var e = Clone(idleLimited); e.bodyPosition += new Vector3(0, 0, ADV) / HS; return e; }
        var p = Clone(idleLimited);
        float z = Spl(KZ, t), y = Spl(KY, t), lean = Spl(KL, t), nod = Spl(KN, t), trem = Mathf.Max(0f, Spl(KTR, t));
        float sh1 = trem * Mathf.Sin(2f * Mathf.PI * 5.5f * t), sh2 = trem * Mathf.Sin(2f * Mathf.PI * 4.3f * t + 1.3f);
        p.bodyPosition += new Vector3(.004f * sh2, y + .006f * sh1, z) / HS;
        // os músculos de flexão da coluna deste avatar quase não movem o tronco: a inclinação vem do quadril
        p.bodyRotation = Quaternion.AngleAxis(lean * .85f, Vector3.right) * p.bodyRotation;
        float round = lean / 36f;   // costas arredondadas no esforço
        Add(ref p, "Spine Front-Back", spineSign * (.25f * round + .012f * sh1));
        Add(ref p, "Chest Front-Back", spineSign * .25f * round);
        Add(ref p, "UpperChest Front-Back", spineSign * .20f * round);
        Add(ref p, "Spine Twist Left-Right", .03f * sh2);
        float headUp = lean * .75f - nod;   // compensa a inclinação para olhar o portão; abaixa no esforço
        Add(ref p, "Neck Nod Down-Up", headUp * .45f / 40f);
        Add(ref p, "Head Nod Down-Up", headUp * .55f / 40f);
        float tense = Env(t, .5f, .9f, 2.75f, 3.1f);
        Add(ref p, "Left Shoulder Down-Up", .22f * tense); Add(ref p, "Right Shoulder Down-Up", .22f * tense);
        float open = Env(t, .20f, .50f, 3.40f, 3.95f);
        for (int m = 0; m < NM; m++)
        {
            bool left = mn[m].StartsWith("Left "), right = mn[m].StartsWith("Right ");
            if (!cn[m].Contains("Hand.") || (right && !maoDireitaAberta) || (!left && !right)) continue;
            string f = mn[m];
            float target = f.EndsWith("Spread") ? (f.Contains("Thumb") ? .55f : f.Contains("Index") ? .45f : f.Contains("Middle") ? .10f : .40f)
                                               : (f.Contains("Thumb") ? .30f : f.Contains(" 1 ") ? .42f : .52f);
            p.muscles[m] = Mathf.Lerp(p.muscles[m], target, open);
        }
        handler.SetHumanPose(ref p);
        float[] freeMuscles = (float[])p.muscles.Clone();

        // a soltura é feita em espaço de músculo (no fim): por IK, o alvo cruzava o peito e o cotovelo dobrava/torcia ao contrário
        float reach = Ramp(.12f, .55f, t), release = Ramp(3.35f, 3.95f, t), w = reach, toExt = Ramp(2.90f, 3.10f, t);
        var free = new Vector3[2]; var freeRot = new Quaternion[2]; var targets = new Vector3[2];
        for (int i = 0; i < 2; i++) { free[i] = hand[i].position; freeRot[i] = hand[i].localRotation; }
        for (int pass = 0; pass < 5; pass++)
        {
            for (int i = 0; i < 2; i++)
            {
                SolveLeg(thigh[i], shin[i], foot[i], FootTarget(i, t), FootRot(i, t));
                if (w <= 0f) continue;
                float s = i == 0 ? -1f : 1f;
                Vector3 n = DoorNormal(i, t);
                Vector3 contact = DoorPoint(i, t, HAND_Y) + playbackOffset;
                float armLen = Vector3.Distance(upper[i].position, fore[i].position) + Vector3.Distance(fore[i].position, hand[i].position);
                Vector3 ext = upper[i].position + new Vector3(s * .10f, .06f, 1f).normalized * armLen * .93f;
                Vector3 hint = upper[i].position + Vector3.Lerp(new Vector3(s * .38f, -.42f, -.02f), new Vector3(s * .32f, -.20f, .30f), toExt);
                // mão: dedos para cima (no limite do punho), palma contra a folha; no tranco, palma para a frente
                Vector3 pushDir = Vector3.Slerp(-n, Vector3.forward, toExt).normalized;
                for (int k = 0; k < 2; k++)
                {
                    Vector3 onDoor = contact - hand[i].TransformVector(contactLocal[i]) + n * .004f;
                    Vector3 tgt = Vector3.Lerp(onDoor, ext, toExt);
                    if (reach < 1f) tgt = Vector3.Lerp(free[i], tgt, reach) + Vector3.up * .10f * Mathf.Sin(Mathf.PI * reach);
                    targets[i] = tgt;
                    IK2(upper[i], fore[i], hand[i], targets[i], hint);
                    Vector3 forearm = (hand[i].position - fore[i].position).normalized;
                    Vector3 fingersDir = Vector3.RotateTowards(forearm, new Vector3(s * .12f, 1f, 0f).normalized, 21f * Mathf.Deg2Rad, 0f);
                    Vector3 palm = Vector3.ProjectOnPlane(pushDir, fingersDir).normalized;
                    if (palm.sqrMagnitude < .01f) palm = Vector3.forward;
                    Quaternion want = Quaternion.LookRotation(fingersDir, palm) * Quaternion.Inverse(Quaternion.LookRotation(fingerLocal[i], palmLocal[i]));
                    SetHandRot(fore[i], hand[i], Quaternion.Slerp(hand[i].parent.rotation * freeRot[i], want, w));
                    Vector3 handDir = hand[i].TransformDirection(wristAxis[i]);
                    Vector3 limited = Vector3.RotateTowards(forearm, handDir, 21.5f * Mathf.Deg2Rad, 0f);
                    hand[i].rotation = Quaternion.FromToRotation(handDir, limited) * hand[i].rotation;
                }
            }
            handler.GetHumanPose(ref p);
            for (int i = 0; i < 2; i++)
            {
                int a = MI((i == 0 ? "Left" : "Right") + " Hand Down-Up"), b = MI((i == 0 ? "Left" : "Right") + " Hand In-Out");
                float angle = new Vector2(p.muscles[a] * 80, p.muscles[b] * 40).magnitude;
                if (angle > 21.8f) { p.muscles[a] *= 21.8f / angle; p.muscles[b] *= 21.8f / angle; }
            }
            handler.SetHumanPose(ref p);
        }
        if (release > 0f)
        {
            Transform hips = Bone(HumanBodyBones.Hips); Vector3 hips0 = hips.position;
            for (int m = 0; m < NM; m++)
                foreach (var pre in new[] { "Left Arm ", "Right Arm ", "Left Forearm ", "Right Forearm ", "Left Hand ", "Right Hand " })
                    if (mn[m].StartsWith(pre)) p.muscles[m] = Mathf.Lerp(p.muscles[m], freeMuscles[m], release);
            // bodyPosition é o centro de massa: com os braços em outra pose o quadril (e os pés) andaria; devolve o quadril ao lugar
            for (int k = 0; k < 2; k++) { handler.SetHumanPose(ref p); p.bodyPosition += (hips0 - hips.position) / HS; }
            handler.SetHumanPose(ref p);
        }
        return p;
    }

    static AnimationClip MakeClip(List<HumanPose> poses)
    {
        var clip = new AnimationClip { name = ClipName, frameRate = FPS };
        string[] names = new string[7 + NM]; string[] root = { "RootT.x", "RootT.y", "RootT.z", "RootQ.x", "RootQ.y", "RootQ.z", "RootQ.w" };
        Array.Copy(root, names, 7); Array.Copy(cn, 0, names, 7, NM);
        var keys = new Keyframe[names.Length][]; for (int c = 0; c < names.Length; c++) keys[c] = new Keyframe[poses.Count];
        Quaternion prev = poses[0].bodyRotation;
        for (int f = 0; f < poses.Count; f++)
        {
            var p = poses[f]; var q = p.bodyRotation; if (Quaternion.Dot(prev, q) < 0) q = new Quaternion(-q.x, -q.y, -q.z, -q.w); prev = q;
            float[] v = { p.bodyPosition.x, p.bodyPosition.y, p.bodyPosition.z, q.x, q.y, q.z, q.w };
            for (int c = 0; c < names.Length; c++) keys[c][f] = new Keyframe(f / FPS, c < 7 ? v[c] : p.muscles[c - 7]);
        }
        for (int c = 0; c < names.Length; c++)
        {
            var curve = new AnimationCurve(keys[c]); for (int k = 0; k < curve.length; k++) curve.SmoothTangents(k, 0);
            if (names[c].Contains("Hand Down-Up") || names[c].Contains("Hand In-Out"))
                for (int k = 0; k < curve.length; k++) { AnimationUtility.SetKeyLeftTangentMode(curve, k, AnimationUtility.TangentMode.ClampedAuto); AnimationUtility.SetKeyRightTangentMode(curve, k, AnimationUtility.TangentMode.ClampedAuto); }
            AnimationUtility.SetEditorCurve(clip, EditorCurveBinding.FloatCurve("", typeof(Animator), names[c]), curve);
        }
        var st = AnimationUtility.GetAnimationClipSettings(idleClip); st.loopTime = false; st.loopBlend = false; st.startTime = 0; st.stopTime = Duration;
        AnimationUtility.SetAnimationClipSettings(clip, st); return clip;
    }

    static AnimatorState Find(AnimatorStateMachine sm, string name, out AnimatorStateMachine owner)
    {
        foreach (var s in sm.states) if (s.state.name == name) { owner = sm; return s.state; }
        foreach (var s in sm.stateMachines) { var found = Find(s.stateMachine, name, out owner); if (found != null) return found; }
        owner = null; return null;
    }
    static string Transitions(AnimatorState state)
    {
        var b = new StringBuilder(); foreach (var t in state.transitions) b.AppendFormat(Inv, " -> {0}, exit={1:F3}, duration={2:F3}, fixed={3}, conditions={4}", t.destinationState == null ? "Exit" : t.destinationState.name, t.exitTime, t.duration, t.hasFixedDuration, t.conditions.Length);
        return b.ToString();
    }
    static void Save(AnimationClip clip)
    {
        var existing = AssetDatabase.LoadAssetAtPath<AnimationClip>(OutClipPath);
        var st = AnimationUtility.GetAnimationClipSettings(clip);
        if (existing == null) { existing = UnityEngine.Object.Instantiate(clip); existing.name = ClipName; AssetDatabase.CreateAsset(existing, OutClipPath); }
        else EditorUtility.CopySerialized(clip, existing);
        AnimationUtility.SetAnimationClipSettings(existing, st); EditorUtility.SetDirty(existing); AssetDatabase.SaveAssetIfDirty(existing);
        var controller = AssetDatabase.LoadAssetAtPath<AnimatorController>(ControllerPath);
        AnimatorState source = null; AnimatorStateMachine owner = null;
        foreach (var layer in controller.layers) { source = Find(layer.stateMachine, "Pass_Through_Fog_01", out owner); if (source != null) break; }
        if (source == null) throw new Exception("Estado de referencia ausente.");
        AnimatorStateMachine unused; var target = Find(owner, ClipName, out unused);
        if (target == null)
        {
            target = owner.AddState(ClipName, new Vector3(700, -500, 0));
            EditorUtility.CopySerialized(source, target); target.name = ClipName; target.transitions = new AnimatorStateTransition[0];
            var behaviours = new List<StateMachineBehaviour>();
            foreach (var b in source.behaviours) { var clone = target.AddStateMachineBehaviour(b.GetType()); EditorUtility.CopySerialized(b, clone); behaviours.Add(clone); }
            target.behaviours = behaviours.ToArray();
            foreach (var tr in source.transitions)
            {
                AnimatorStateTransition nt = tr.isExit ? target.AddExitTransition() : tr.destinationState != null ? target.AddTransition(tr.destinationState) : target.AddTransition(tr.destinationStateMachine);
                EditorUtility.CopySerialized(tr, nt);
            }
        }
        target.motion = existing; EditorUtility.SetDirty(target); EditorUtility.SetDirty(owner); EditorUtility.SetDirty(controller); AssetDatabase.SaveAssetIfDirty(controller);
        sb.AppendLine("STATE | Pass_Through_Fog_01" + Transitions(source));
        sb.AppendLine("STATE | " + ClipName + Transitions(target));
        sb.AppendLine("SAVED " + OutClipPath);
    }

    static PlayableGraph Play(AnimationClip clip, out AnimationClipPlayable cp)
    {
        player.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
        var graph = PlayableGraph.Create("GatePushPreview"); graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
        cp = AnimationClipPlayable.Create(graph, clip); cp.SetApplyFootIK(false);
        var output = AnimationPlayableOutput.Create(graph, "out", animator); output.SetSourcePlayable(cp); graph.Play(); graph.Evaluate(0);
        return graph;
    }

    static bool Verify(AnimationClip clip)
    {
        if (clip == null) throw new Exception("Salve o clipe antes do verify.");
        var curveData = new Dictionary<string, AnimationCurve>(); foreach (var b in AnimationUtility.GetCurveBindings(clip)) curveData[b.propertyName] = AnimationUtility.GetEditorCurve(clip, b);
        float first = 0, last = 0; var p0 = Sample(curveData, 0); var p1 = Sample(curveData, Duration);
        for (int i = 0; i < NM; i++) { first = Mathf.Max(first, Mathf.Abs(p0.muscles[i] - idle.muscles[i])); last = Mathf.Max(last, Mathf.Abs(p1.muscles[i] - idle.muscles[i])); }
        float meshAt = 0, maxContact = 0, contactAt = 0, maxSlide = 0, slideAt = 0, maxWrist = 0, wristAt = 0, minMeshY = 999, minClear = 999, clearAt = 0, maxReach = 0, reachAt = 0, minSeam = 999, seamAt = 0;
        bool passed = false; AnimationClipPlayable cp; var graph = Play(clip, out cp);
        try
        {
            var plantPos = new Vector3[2]; var wasPlanted = new bool[2];
            int steps = Mathf.RoundToInt(Duration * 60f);
            for (int f = 0; f <= steps; f++)
            {
                float t = f / 60f; if (f > 0) graph.Evaluate(1f / 60f);
                foreach (var r in bootMeshes) { float my = SkinBounds(r).min.y; if (my < minMeshY) { minMeshY = my; meshAt = t; } }
                for (int i = 0; i < 2; i++)
                {
                    bool planted = Planted(i, t) > .5f;
                    if (planted && !wasPlanted[i]) plantPos[i] = foot[i].position;   // mede o deslize desde que o pé pousou
                    if (planted) { float d = new Vector2(foot[i].position.x - plantPos[i].x, foot[i].position.z - plantPos[i].z).magnitude; if (d > maxSlide) { maxSlide = d; slideAt = t; } }
                    wasPlanted[i] = planted;
                    float bend = Vector3.Angle(hand[i].position - fore[i].position, hand[i].TransformDirection(wristAxis[i])); if (bend > maxWrist) { maxWrist = bend; wristAt = t; }
                    float len = Vector3.Distance(upper[i].position, fore[i].position) + Vector3.Distance(fore[i].position, hand[i].position);
                    float ratio = Vector3.Distance(upper[i].position, hand[i].position) / len; if (ratio > maxReach) { maxReach = ratio; reachAt = t; }
                    if (t >= .62f && t <= 2.88f)
                    {
                        float c = Vector3.Distance(hand[i].TransformPoint(contactLocal[i]), DoorPoint(i, t, HAND_Y)); if (c > maxContact) { maxContact = c; contactAt = t; }
                        Vector3 n = DoorNormal(i, t), dp = DoorPoint(i, t, HAND_Y);
                        float clear = Mathf.Min(Vector3.Dot(fore[i].position - dp, n) - .045f, Vector3.Dot(hand[i].position - dp, n) - .015f); if (clear < minClear) { minClear = clear; clearAt = t; }
                    }
                }
                float seam = SeamZ(t) - (player.transform.position.z + ccRadius); if (seam < minSeam) { minSeam = seam; seamAt = t; }
                if (f % 15 == 0) sb.AppendLine("t=" + F3(t) + " raiz=" + V3(player.transform.position) + " ang=" + F3(Ang(t)) + " maoE=" + V3(hand[0].position) + " maoD=" + V3(hand[1].position) + " pes=" + V3(foot[0].position) + "/" + V3(foot[1].position));
            }
            sb.AppendLine("VERIFY len=" + F3(clip.length) + " humano=" + clip.isHumanMotion + " loop=" + clip.isLooping + " raizFinal=" + V3(player.transform.position));
            sb.AppendLine("VERIFY contatoMax=" + F3(maxContact) + "@" + F3(contactAt) + " folgaAntebracoMin=" + F3(minClear) + "@" + F3(clearAt) + " deslizePeMax=" + F3(maxSlide) + "@" + F3(slideAt) + " punhoMax=" + F3(maxWrist) + "@" + F3(wristAt) + " bracoEsticado=" + F3(maxReach) + "@" + F3(reachAt));
            sb.AppendLine("VERIFY botaMinY=" + minMeshY.ToString("F4", Inv) + "@" + F3(meshAt) + " folgaCapsulaPortao=" + F3(minSeam) + "@" + F3(seamAt) + " idleInicio=" + F3(first) + " idleFim=" + F3(last));
            passed = maxContact <= .035f && minClear >= 0f && maxSlide <= .015f && maxWrist <= 22.1f && maxReach <= .985f && minMeshY >= -.003f && minSeam >= .02f && first <= .02f && last <= .02f
                     && clip.isHumanMotion && !clip.isLooping && Mathf.Abs(player.transform.position.z - ADV) < .05f;
            sb.AppendLine("VERIFY " + (passed ? "PASS" : "FAIL"));
        }
        finally { graph.Destroy(); player.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity); }
        return passed;
    }

    // ---- prévia ----
    static void DoorsAt(float t)
    {
        float a = Ang(t);
        if (previewLeaves[0] != null) previewLeaves[0].localRotation = Quaternion.Euler(0, -a, 0);
        if (previewLeaves[1] != null) previewLeaves[1].localRotation = Quaternion.Euler(0, a, 0);
    }
    static void Render(Scene scene, AnimationClip clip, string dir)
    {
        System.IO.Directory.CreateDirectory(dir);
        var sh = Shader.Find("Universal Render Pipeline/Lit"); if (sh == null) sh = Shader.Find("Standard");
        var mat = new Material(sh); mat.color = new Color(.19f, .21f, .23f); owned.Add(mat);
        var mDoor = new Material(sh); mDoor.color = new Color(.42f, .30f, .16f); owned.Add(mDoor);
        var mMark = new Material(sh); mMark.color = new Color(.3f, .65f, 1f); owned.Add(mMark);
        var ground = GameObject.CreatePrimitive(PrimitiveType.Cube); SceneManager.MoveGameObjectToScene(ground, scene); ground.transform.position = new Vector3(0, -.05f, 1); ground.transform.localScale = new Vector3(12, .1f, 12); ground.GetComponent<Renderer>().sharedMaterial = mat;
        for (int i = 0; i < 2; i++)
        {
            float s = i == 0 ? -1f : 1f;
            var pivot = new GameObject("Folha"); SceneManager.MoveGameObjectToScene(pivot.gameObject, scene); pivot.transform.position = new Vector3(s * HINGE, 0, D0 + LEAF_T);
            var leaf = GameObject.CreatePrimitive(PrimitiveType.Cube); SceneManager.MoveGameObjectToScene(leaf, scene); leaf.transform.SetParent(pivot.transform, false);
            leaf.transform.localPosition = new Vector3(-s * (HINGE - .01f) / 2f, 2.5f, -LEAF_T / 2f); leaf.transform.localScale = new Vector3(HINGE - .01f, 5f, LEAF_T); leaf.GetComponent<Renderer>().sharedMaterial = mDoor;
            var mark = GameObject.CreatePrimitive(PrimitiveType.Cube); SceneManager.MoveGameObjectToScene(mark, scene); mark.transform.SetParent(pivot.transform, false);   // onde a mão deve encostar
            mark.transform.localPosition = new Vector3(-s * (HINGE - HAND_X), HAND_Y, -LEAF_T - .005f); mark.transform.localScale = new Vector3(.12f, .12f, .01f); mark.GetComponent<Renderer>().sharedMaterial = mMark;
            previewLeaves[i] = pivot.transform;
        }
        for (int i = 0; i < 2; i++) { var go = new GameObject("Luz"); SceneManager.MoveGameObjectToScene(go, scene); var l = go.AddComponent<Light>(); l.type = LightType.Directional; l.intensity = i == 0 ? 1.4f : .8f; go.transform.rotation = Quaternion.Euler(35, i == 0 ? 140 : -40, 0); }
        var cg = new GameObject("Camera"); SceneManager.MoveGameObjectToScene(cg, scene); cam = cg.AddComponent<Camera>(); cam.scene = scene; cam.cameraType = CameraType.Preview; cam.enabled = false; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.27f, .30f, .34f); cam.nearClipPlane = .03f; cam.farClipPlane = 40; cam.fieldOfView = 40;
        float[] times = tempos ?? new float[] { 0f, .30f, .55f, .90f, 1.10f, 1.40f, 2.00f, 2.45f, 2.75f, 2.90f, 3.05f, 3.25f, 3.50f, 3.90f, 4.50f };
        string[] views = vistas ?? new string[] { "lado", "costas", "frente", "maos" };
        const int w = 360, h = 440;
        for (int v = 0; v < views.Length; v++)
        {
            var sheet = new Texture2D(w * 5, h * 3, TextureFormat.RGB24, false); owned.Add(sheet);
            for (int i = 0; i < times.Length; i++)
            {
                SamplePlayback(clip, times[i]); DoorsAt(times[i]);
                Vector3 target = new Vector3(0, 1.0f, player.transform.position.z + .3f);
                string vn = views[v];
                if (v == 0 && tempos != null)
                {
                    var hp = new HumanPose(); handler.GetHumanPose(ref hp); var line = new StringBuilder("t=" + times[i].ToString("F2", Inv));
                    foreach (var m in new[] { "Right Arm Down-Up", "Right Arm Front-Back", "Right Arm Twist In-Out", "Right Forearm Stretch", "Right Forearm Twist In-Out", "Right Hand Down-Up", "Right Hand In-Out" }) line.Append(" | " + m.Substring(6) + "=" + hp.muscles[MI(m)].ToString("F2", Inv));
                    sb.AppendLine(line.ToString());
                }
                cam.transform.position = target + (vn == "lado" ? new Vector3(-3.6f, .4f, .2f) : vn == "costas" ? new Vector3(1.2f, 1.0f, -3.6f) : new Vector3(-2.2f, .6f, 2.6f));
                if (vn == "maos") { target = (hand[0].position + hand[1].position) / 2f; cam.transform.position = target + new Vector3(-.35f, .15f, 1.25f); }   // close das palmas, do lado da folha
                if (vn.StartsWith("braco")) { target = fore[1].position; cam.transform.position = target + (vn == "braco_frente" ? new Vector3(.9f, .25f, 1.1f) : new Vector3(1.1f, .35f, -.9f)); }   // close do braço direito
                if (vn != "lado" && vn != "costas") { foreach (var l in previewLeaves) l.gameObject.SetActive(false); }
                if (vn == "lado") previewLeaves[0].gameObject.SetActive(false);   // a folha esquerda tapa a câmera lateral
                cam.transform.LookAt(target);
                var tex = Shot(w, h); Stamp(tex, times[i].ToString("F2", Inv) + " s"); sheet.SetPixels((i % 5) * w, (2 - i / 5) * h, w, h, tex.GetPixels()); UnityEngine.Object.DestroyImmediate(tex);
                foreach (var l in previewLeaves) l.gameObject.SetActive(true);
            }
            sheet.Apply(); System.IO.File.WriteAllBytes(System.IO.Path.Combine(dir, "push_" + views[v] + ".png"), sheet.EncodeToPNG());
        }
        sb.AppendLine("RENDER " + dir + " push_" + string.Join(" / push_", views) + ".png");
    }
    static Bounds SkinBounds(SkinnedMeshRenderer r) { var vs = SkinPoints(r); var b = new Bounds(vs[0], Vector3.zero); foreach (var v in vs) b.Encapsulate(v); return b; }
    static Vector3[] SkinPoints(SkinnedMeshRenderer r)
    {
        var mesh = r.sharedMesh; var vertices = mesh.vertices; var weights = mesh.boneWeights; var binds = mesh.bindposes; var bones = r.bones;
        for (int k = 0; k < vertices.Length; k++)
        {
            var bw = weights[k]; Vector3 v = (bones[bw.boneIndex0].localToWorldMatrix * binds[bw.boneIndex0]).MultiplyPoint3x4(vertices[k]) * bw.weight0;
            if (bw.weight1 > 0) v += (bones[bw.boneIndex1].localToWorldMatrix * binds[bw.boneIndex1]).MultiplyPoint3x4(vertices[k]) * bw.weight1;
            if (bw.weight2 > 0) v += (bones[bw.boneIndex2].localToWorldMatrix * binds[bw.boneIndex2]).MultiplyPoint3x4(vertices[k]) * bw.weight2;
            if (bw.weight3 > 0) v += (bones[bw.boneIndex3].localToWorldMatrix * binds[bw.boneIndex3]).MultiplyPoint3x4(vertices[k]) * bw.weight3;
            vertices[k] = v;
        }
        return vertices;
    }
    static void SamplePlayback(AnimationClip clip, float time)
    {
        if (renderGraph.IsValid()) renderGraph.Destroy();
        AnimationClipPlayable cp; renderGraph = Play(clip, out cp); int n = Mathf.FloorToInt(time * 120); for (int i = 0; i < n; i++) renderGraph.Evaluate(1f / 120f); float rest = time - n / 120f; if (rest > .00001f) renderGraph.Evaluate(rest);
    }
    static Texture2D Shot(int w, int h)
    {
        var rt = new RenderTexture(w, h, 24); var old = RenderTexture.active;
        try { cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt; var tex = new Texture2D(w, h, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply(); return tex; }
        finally { RenderTexture.active = old; cam.targetTexture = null; rt.Release(); UnityEngine.Object.DestroyImmediate(rt); }
    }
    static void Stamp(Texture2D tex, string label)
    {
        string chars = "0123456789.s "; string[] glyphs = { "111101101101111", "010110010010111", "111001111100111", "111001111001111", "101101111001001", "111100111001111", "111100111101111", "111001001001001", "111101111101111", "111101111001111", "000000000000010", "000011100001110", "000000000000000" };
        int scale = 4; for (int y = tex.height - 36; y < tex.height; y++) for (int x = 0; x < tex.width; x++) tex.SetPixel(x, y, new Color(.035f, .045f, .06f));
        for (int k = 0; k < label.Length; k++) { int g = chars.IndexOf(label[k]); if (g < 0) continue; for (int y = 0; y < 5; y++) for (int x = 0; x < 3; x++) if (glyphs[g][y * 3 + x] == '1') for (int a = 0; a < scale; a++) for (int b = 0; b < scale; b++) tex.SetPixel(12 + k * 4 * scale + x * scale + a, tex.height - 9 - y * scale - b, Color.white); }
        tex.Apply();
    }
}
