// Gera Pass_Through_Fog_01.anim (atravessar a fog wall, estilo Souls) em espaço de músculos humanoid.
// Pernas/quadril: mocap MOB1 (arrancada + caminhada) com pés travados por IK.
// Braço esquerdo, tronco, cabeça e a parada: procedurais, por cima do mocap.
// Fica fora de Assets de propósito: é compilado em memória e executado pelo Unity MCP (execute_code),
// então roda mesmo com o projeto sem compilar. Modos: "render" (só preview), "save" (grava o .anim), "verify".
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;
using UnityEngine.SceneManagement;

public static class FogPassBuilder
{
    const string Addons = "Assets/Addons/";
    const string IdlePath = Addons + "Nephilite Studios/Straight Sword Animation Set/Animations/core/core_main_idle_01.fbx";
    const string StartPath = Addons + "MCO_Demo_Pack/Animation/Mobility/Root_Motion/MOB1_Stand_Relaxed_to_Walk_F.fbx";
    const string WalkPath = Addons + "MCO_Demo_Pack/Animation/Mobility/Root_Motion/MOB1_Walk_F.fbx";
    const string ModelPath = "Assets/Synty/PolygonFantasyHeroCharacters/Models/ModularCharacters.fbx";
    const string PlayerPrefabPath = "Assets/Prefabs/Characters/Player.prefab";
    const string OutClipPath = "Assets/Art/Animations/Humanoid/_Core/Interaction/Pass_Through_Fog_01.anim";

    // ---------------- ajuste fino ----------------
    const float FPS = 30f;
    const float T_IN = 0.40f;        // idle -> mocap
    const float DSTOP = 0.65f;       // duração da freada
    const float KCLOSE = 1.25f;      // passo de fechamento do pé esquerdo mais rápido que o do mocap
    const float ROLL_LEAD = 0.07f, FLAT_LAG = 0.10f, MOVE_V = 0.30f;
    const float LEAN = 16f, TWIST = 16f, HIPDROP = 0.03f;   // graus / metros no auge do empurrão
    const float E_IN0 = 0.15f, E_IN1 = 0.70f, E_OUT0 = 1.50f, E_OUT1 = 2.20f;      // envelope do tronco
    const float PW_IN0 = 0.00f, PW_IN1 = 0.30f, PW_OUT0 = 2.05f, PW_OUT1 = 2.45f;  // peso de posição do IK da mão
    const float RW_IN0 = 0.15f, RW_IN1 = 0.62f, RW_OUT0 = 1.80f, RW_OUT1 = 2.25f;  // peso de rotação da mão / dedos
    const float RIGHT_IDLE_MIX = 0.70f;   // braço da espada: mistura do idle com o balanço do mocap
    const float SLOW = 0.18f, SLOW_IN0 = 0.50f, SLOW_IN1 = 0.80f, SLOW_OUT0 = 1.25f, SLOW_OUT1 = 1.60f;   // passo mais pesado dentro da névoa
    const float FOG_DIST = 0.45f;         // distância do jogador ao plano da névoa no início (só para o preview)

    // Chaves da mão esquerda (posição relativa ao "quadro estável": CoM suavizado, olhando +Z).
    // Pose do empurrão: cotovelo aberto para a esquerda, antebraço cruzado na frente do rosto, palma para a névoa.
    // O punho fica quase reto de propósito: a mão do modelo modular é uma peça solta e "descola" se dobrar muito.
    static float[] kT = { 0.00f, 0.20f, 0.42f, 0.56f, 0.72f, 1.05f, 1.42f, 1.72f, 2.02f, 2.42f };
    static Vector3[] kP = {
        Vector3.zero,                      // idle (preenchido)
        Vector3.zero,                      // antecipação (preenchido)
        new Vector3(-0.36f, 1.05f, 0.18f), // sobe por fora
        new Vector3(-0.24f, 1.32f, 0.34f),
        new Vector3(-0.07f, 1.50f, 0.42f), // antebraço na frente do rosto, encosta na névoa
        new Vector3(-0.09f, 1.48f, 0.52f), // empurra
        new Vector3(-0.12f, 1.46f, 0.53f),
        new Vector3(-0.44f, 1.36f, 0.40f), // abre a névoa para o lado
        new Vector3(-0.46f, 1.00f, 0.14f),
        Vector3.zero };                    // idle (preenchido)
    static Vector3[] kH = {                // dica do cotovelo
        new Vector3(-0.60f, 0.90f, -0.30f), new Vector3(-0.60f, 0.90f, -0.30f), new Vector3(-0.85f, 1.05f, -0.05f), new Vector3(-0.95f, 1.20f, 0.15f),
        new Vector3(-0.95f, 1.25f, 0.25f), new Vector3(-0.95f, 1.25f, 0.25f), new Vector3(-0.95f, 1.25f, 0.25f),
        new Vector3(-0.95f, 1.05f, 0.05f), new Vector3(-0.60f, 0.90f, -0.30f), new Vector3(-0.60f, 0.90f, -0.30f) };
    static Vector3[] kF = {                // direção dos dedos (limitada a MAX_WRIST graus do antebraço)
        new Vector3(0.45f, 0.30f, 0.84f), new Vector3(0.45f, 0.30f, 0.84f), new Vector3(0.45f, 0.30f, 0.84f), new Vector3(0.70f, 0.45f, 0.55f),
        new Vector3(0.80f, 0.55f, 0.25f), new Vector3(0.72f, 0.60f, 0.35f), new Vector3(0.72f, 0.60f, 0.35f),
        new Vector3(-0.30f, 0.50f, 0.81f), new Vector3(-0.30f, -0.30f, 0.90f), new Vector3(-0.30f, -0.30f, 0.90f) };
    static Vector3[] kN = {                // para onde a palma aponta
        new Vector3(0.10f, -0.90f, 0.42f), new Vector3(0.10f, -0.90f, 0.42f), new Vector3(0.10f, -0.90f, 0.42f), new Vector3(-0.10f, -0.55f, 0.83f),
        new Vector3(-0.20f, -0.15f, 0.97f), new Vector3(-0.25f, -0.20f, 0.95f), new Vector3(-0.25f, -0.20f, 0.95f),
        new Vector3(-0.80f, -0.35f, 0.49f), new Vector3(-0.30f, -0.90f, 0.30f), new Vector3(-0.30f, -0.90f, 0.30f) };
    const float MAX_WRIST = 22f;

    // ---------------- estado ----------------
    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    static StringBuilder sb;
    static Animator animator; static HumanPoseHandler handler; static float HS; static int NM; static string[] mn, cn;
    static Dictionary<string, AnimationCurve> dIdle, dStart, dWalk;
    static float tSeam, sMax; static Vector3 seamOff, alignOff; static HumanPose seamDelta; static Vector3 seamDv; const float SEAM_FADE = 0.30f;
    static Camera cam; static RenderTexture rt; static Transform camT;

    static string F3(float v) { return v.ToString("F3", Inv); }
    static string V3(Vector3 v) { return "(" + F3(v.x) + "," + F3(v.y) + "," + F3(v.z) + ")"; }
    static float Ev(Dictionary<string, AnimationCurve> d, string k, float t) { AnimationCurve c; return d.TryGetValue(k, out c) ? c.Evaluate(t) : 0f; }
    static float SStep(float x) { x = Mathf.Clamp01(x); return x * x * (3f - 2f * x); }
    static float Ramp(float a, float b, float t) { return SStep(Mathf.InverseLerp(a, b, t)); }
    static float Env(float t, float in0, float in1, float out0, float out1) { return Ramp(in0, in1, t) * (1f - Ramp(out0, out1, t)); }
    static Transform Bone(HumanBodyBones b) { return animator.GetBoneTransform(b); }
    static int MI(string name) { int i = Array.IndexOf(mn, name); if (i < 0) throw new Exception("musculo inexistente: " + name); return i; }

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
    static HumanPose Mix(HumanPose a, HumanPose b, float w)
    {
        var p = new HumanPose(); p.muscles = new float[NM];
        for (int i = 0; i < NM; i++) p.muscles[i] = Mathf.Lerp(a.muscles[i], b.muscles[i], w);
        p.bodyPosition = Vector3.Lerp(a.bodyPosition, b.bodyPosition, w); p.bodyRotation = Quaternion.Slerp(a.bodyRotation, b.bodyRotation, w);
        return p;
    }

    // mocap contínuo: arrancada seguida da caminhada, já alinhado ao idle e com os pés no chão
    static HumanPose BaseAt(float s)
    {
        s = Mathf.Clamp(s, 0f, sMax);
        HumanPose p;
        if (s <= tSeam) p = Sample(dStart, s);
        else
        {
            p = Sample(dWalk, s - tSeam); p.bodyPosition += seamOff;
            float w = 1f - SStep((s - tSeam) / SEAM_FADE);
            if (w > 0f && seamDelta.muscles != null)
            {
                for (int i = 0; i < NM; i++) p.muscles[i] += seamDelta.muscles[i] * w;
                float tau = s - tSeam, kv = 1f - tau / SEAM_FADE;
                p.bodyPosition += seamDelta.bodyPosition * w + seamDv * (tau * kv * kv);
                p.bodyRotation = Quaternion.Slerp(Quaternion.identity, seamDelta.bodyRotation, w) * p.bodyRotation;
            }
        }
        p.bodyPosition += alignOff;
        return p;
    }

    const float TR = 120f;
    class Track
    {
        public Vector3[] p; public Quaternion[] q;
        public Vector3 P(float s) { float x = Mathf.Clamp(s * TR, 0, p.Length - 1.001f); int i = (int)x; return Vector3.Lerp(p[i], p[i + 1], x - i); }
        public Quaternion Q(float s) { float x = Mathf.Clamp(s * TR, 0, p.Length - 1.001f); int i = (int)x; return Quaternion.Slerp(q[i], q[i + 1], x - i); }
        public List<float[]> Moving()
        {
            var res = new List<float[]>(); bool on = false; float a = 0;
            for (int i = 1; i < p.Length - 1; i++)
            {
                Vector3 dv = p[i + 1] - p[i - 1]; dv.y = 0; float v = dv.magnitude * TR * 0.5f;
                if (!on && v > MOVE_V) { on = true; a = i / TR; }
                else if (on && v < MOVE_V) { on = false; float b = i / TR; if (b - a > 0.12f) res.Add(new[] { a, b }); }
            }
            if (on) res.Add(new[] { a, (p.Length - 1) / TR });
            return res;
        }
    }

    // Alvo do pé: preso na pose do idle até sair do chão, segue o mocap no meio, e pousa preso na pose final.
    // Os offsets só mudam com o pé no ar, então não há deslize.
    class FootPlan
    {
        public Track tr; public Vector3 idleP, finalP; public Quaternion idleQ, finalQ;
        public float roll0, a1, b1, a2, b2, flat, k = 1f;
        Vector3 O0, O1, pin, D; Quaternion Q0, Q1; float pA, pB;
        public void Init()
        {
            pA = b1 + FLAT_LAG; pB = a2 - ROLL_LEAD; pin = tr.P(pA); D = pin - tr.P(pB); D.y = 0f;
            O0 = idleP - tr.P(roll0); Q0 = idleQ * Quaternion.Inverse(tr.Q(roll0));
            O1 = finalP - tr.P(flat); Q1 = finalQ * Quaternion.Inverse(tr.Q(flat));
        }
        public float Tau(float t) { return t <= a2 ? t : a2 + (t - a2) * k; }
        public float FlatTime() { return a2 + (flat - a2) / k; }
        public void Eval(float t, out Vector3 pos, out Quaternion rot)
        {
            if (t <= roll0) { pos = idleP; rot = idleQ; return; }
            float tau = Tau(t);
            if (tau >= flat) { pos = finalP; rot = finalQ; return; }
            float w1 = Ramp(a1, b1, tau), w2 = Ramp(a2, b2, tau);
            pos = tr.P(tau) + O0 * (1f - w1) + O1 * w2;
            if (tau >= pA && tau <= pB) { pos.x = pin.x; pos.z = pin.z; }
            else if (tau > pB) pos += D * (1f - w2);
            rot = Quaternion.Slerp(Quaternion.identity, Q1, w2) * Quaternion.Slerp(Q0, Quaternion.identity, w1) * tr.Q(tau);
        }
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

    static float SolveLeg(Transform up, Transform low, Transform foot, Vector3 tp, Quaternion tq)
    {
        float over = (tp - up.position).magnitude - ((low.position - up.position).magnitude + (foot.position - low.position).magnitude);
        IK2(up, low, foot, tp, low.position + Vector3.forward * 0.30f);
        foot.rotation = tq;
        return over;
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

    static Vector3 Spline(float[] T, Vector3[] P, float t)
    {
        int n = T.Length; if (t <= T[0]) return P[0]; if (t >= T[n - 1]) return P[n - 1];
        int i = 0; while (i < n - 2 && t > T[i + 1]) i++;
        float dt = T[i + 1] - T[i], u = (t - T[i]) / dt, u2 = u * u, u3 = u2 * u;
        Vector3 m0 = i == 0 ? Vector3.zero : (P[i + 1] - P[i - 1]) / (T[i + 1] - T[i - 1]);
        Vector3 m1 = i + 2 >= n ? Vector3.zero : (P[i + 2] - P[i]) / (T[i + 2] - T[i]);
        return (2 * u3 - 3 * u2 + 1) * P[i] + (u3 - 2 * u2 + u) * dt * m0 + (-2 * u3 + 3 * u2) * P[i + 1] + (u3 - u2) * dt * m1;
    }
    static Vector3[] Blur(Vector3[] a)   // binomial 1-4-6-4-1, pontas presas
    {
        var r = new Vector3[a.Length]; int n = a.Length - 1;
        for (int i = 0; i <= n; i++) r[i] = (a[Mathf.Max(i - 2, 0)] + 4f * a[Mathf.Max(i - 1, 0)] + 6f * a[i] + 4f * a[Mathf.Min(i + 1, n)] + a[Mathf.Min(i + 2, n)]) / 16f;
        return r;
    }
    static Quaternion SlerpKeys(float[] T, Quaternion[] Q, float t)
    {
        int n = T.Length; if (t <= T[0]) return Q[0]; if (t >= T[n - 1]) return Q[n - 1];
        int i = 0; while (i < n - 2 && t > T[i + 1]) i++;
        return Quaternion.Slerp(Q[i], Q[i + 1], SStep((t - T[i]) / (T[i + 1] - T[i])));
    }

    public static string Run(string mode, string outDir)
    {
        sb = new StringBuilder();
        var scene = EditorSceneManager.NewPreviewScene();
        try { Build(scene, mode, outDir); }
        catch (Exception e) { sb.AppendLine("EXC: " + e); }
        finally
        {
            if (cam != null) cam.targetTexture = null;
            if (rt != null) { rt.Release(); UnityEngine.Object.DestroyImmediate(rt); rt = null; }
            if (handler != null) { handler.Dispose(); handler = null; }
            EditorSceneManager.ClosePreviewScene(scene);
        }
        return sb.ToString();
    }

    static GameObject SpawnModel(Scene scene)
    {
        var go = (GameObject)UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath));
        SceneManager.MoveGameObjectToScene(go, scene);
        go.transform.position = Vector3.zero; go.transform.rotation = Quaternion.identity;
        var names = new HashSet<string>();   // mesmas peças que o Player.prefab deixa ligadas
        foreach (var s in AssetDatabase.LoadAssetAtPath<GameObject>(PlayerPrefabPath).GetComponentsInChildren<SkinnedMeshRenderer>(true)) if (s.gameObject.activeSelf) names.Add(s.name);
        foreach (var s in go.GetComponentsInChildren<SkinnedMeshRenderer>(true)) { s.gameObject.SetActive(names.Contains(s.name)); s.updateWhenOffscreen = true; }
        return go;
    }

    static void Build(Scene scene, string mode, string outDir)
    {
        var go = SpawnModel(scene);
        animator = go.GetComponent<Animator>(); HS = animator.humanScale;
        handler = new HumanPoseHandler(animator.avatar, go.transform);
        mn = HumanTrait.MuscleName; NM = mn.Length; cn = new string[NM];
        string[] sides = { "Left", "Right" }; string[] fingers = { "Thumb", "Index", "Middle", "Ring", "Little" };
        for (int i = 0; i < NM; i++) { cn[i] = mn[i]; foreach (var s in sides) foreach (var f in fingers) { var pre = s + " " + f + " "; if (mn[i].StartsWith(pre)) cn[i] = s + "Hand." + f + "." + mn[i].Substring(pre.Length); } }

        if (mode == "verify") { Verify(scene, go, outDir); return; }

        AnimationClip cIdle, cStart, cWalk;
        dIdle = Load(IdlePath, out cIdle); dStart = Load(StartPath, out cStart); dWalk = Load(WalkPath, out cWalk);
        tSeam = cStart.length; sMax = tSeam + cWalk.length - 0.002f;
        seamOff = Sample(dStart, tSeam).bodyPosition - Sample(dWalk, 0f).bodyPosition; seamOff.y = 0;
        {
            HumanPose a = Sample(dStart, tSeam), b = Sample(dWalk, 0f); b.bodyPosition += seamOff;
            seamDelta = new HumanPose(); seamDelta.muscles = new float[NM]; float md = 0;
            for (int i = 0; i < NM; i++) { seamDelta.muscles[i] = a.muscles[i] - b.muscles[i]; md = Mathf.Max(md, Mathf.Abs(seamDelta.muscles[i])); }
            seamDelta.bodyPosition = a.bodyPosition - b.bodyPosition; seamDelta.bodyRotation = a.bodyRotation * Quaternion.Inverse(b.bodyRotation);
            const float h = 1f / 30f;
            seamDv = (a.bodyPosition - Sample(dStart, tSeam - h).bodyPosition) / h - (Sample(dWalk, h).bodyPosition - Sample(dWalk, 0f).bodyPosition) / h;
            sb.AppendLine("emenda: difVel=" + V3(seamDv));
            sb.AppendLine("emenda: difMusculoMax=" + F3(md) + " difPos=" + V3(seamDelta.bodyPosition) + " difRot=" + F3(Quaternion.Angle(a.bodyRotation, b.bodyRotation)) + "graus");
        }

        Transform lFoot = Bone(HumanBodyBones.LeftFoot), rFoot = Bone(HumanBodyBones.RightFoot);
        Transform lUp = Bone(HumanBodyBones.LeftUpperLeg), lLow = Bone(HumanBodyBones.LeftLowerLeg), rUp = Bone(HumanBodyBones.RightUpperLeg), rLow = Bone(HumanBodyBones.RightLowerLeg);
        Transform lArm = Bone(HumanBodyBones.LeftUpperArm), lFore = Bone(HumanBodyBones.LeftLowerArm), lHand = Bone(HumanBodyBones.LeftHand);
        Transform chest = Bone(HumanBodyBones.UpperChest), hips = Bone(HumanBodyBones.Hips), head = Bone(HumanBodyBones.Head);

        // ---- calibração no "zero muscular": sinal do Front-Back da coluna e eixos locais da mão ----
        var zero = new HumanPose(); zero.muscles = new float[NM]; zero.bodyPosition = new Vector3(0, 1, 0); zero.bodyRotation = Quaternion.identity;
        handler.SetHumanPose(ref zero);
        Quaternion c0 = chest.rotation; Transform mid1 = Bone(HumanBodyBones.LeftMiddleProximal), mid3 = Bone(HumanBodyBones.LeftMiddleDistal), idx1 = Bone(HumanBodyBones.LeftIndexProximal);
        Vector3 fLocal = lHand.InverseTransformDirection((mid1.position - lHand.position).normalized);
        Transform outer = Bone(HumanBodyBones.LeftLittleProximal); if (outer == null) outer = Bone(HumanBodyBones.LeftRingProximal); if (outer == null) outer = mid1;
        Vector3 acrossLocal = lHand.InverseTransformDirection((idx1.position - outer.position).normalized);
        Vector3 tip0 = lHand.InverseTransformPoint(mid3.position);
        var zc = Clone(zero); zc.muscles[MI("Spine Front-Back")] = 0.5f; zc.muscles[MI("Left Middle 1 Stretched")] = -0.5f;
        handler.SetHumanPose(ref zc);
        float ang; Vector3 axs; Quaternion dChest = chest.rotation * Quaternion.Inverse(c0); dChest.ToAngleAxis(out ang, out axs); if (ang > 180f) { ang -= 360f; }
        float sFB = Mathf.Sign(ang * axs.x);   // +1: músculo positivo inclina para frente
        Vector3 curl = lHand.InverseTransformPoint(mid3.position) - tip0;
        Vector3 pLocal = Vector3.Cross(fLocal, acrossLocal).normalized; if (Vector3.Dot(pLocal, curl) < 0f) pLocal = -pLocal;
        Quaternion handLocalBasisInv = Quaternion.Inverse(Quaternion.LookRotation(fLocal, pLocal));
        sb.AppendLine("calib: sFB=" + sFB + " fLocal=" + V3(fLocal) + " pLocal=" + V3(pLocal));

        // ---- idle ----
        HumanPose idle0 = Sample(dIdle, 0f);
        handler.SetHumanPose(ref idle0);
        Vector3 idleLp = lFoot.position, idleRp = rFoot.position; Quaternion idleLq = lFoot.rotation, idleRq = rFoot.rotation;
        Vector3 idleCom = idle0.bodyPosition * HS; Vector3 idleFlat = new Vector3(idleCom.x, 0, idleCom.z);
        Vector3 idleHandRel = lHand.position - idleFlat;
        float floorY = Mathf.Min(idleLp.y, idleRp.y) - 0.004f;
        sb.AppendLine("idle: com=" + V3(idleCom) + " Lfoot=" + V3(idleLp) + " Rfoot=" + V3(idleRp) + " handRel=" + V3(idleHandRel) + " elbowRel=" + V3(lFore.position - idleFlat) + " shoulderRel=" + V3(lArm.position - idleFlat) + " headRel=" + V3(head.position - idleFlat));
        kP[0] = idleHandRel; kP[1] = idleHandRel + new Vector3(-0.03f, 0.02f, -0.05f); kP[kP.Length - 1] = idleHandRel;

        // ---- alinhamento do mocap com o idle (centro dos pés) e aterramento ----
        alignOff = Vector3.zero;
        var b0 = BaseAt(0f); handler.SetHumanPose(ref b0);
        Vector3 cBase = (lFoot.position + rFoot.position) * 0.5f, cIdleFeet = (idleLp + idleRp) * 0.5f;
        float ground = cBase.y - cIdleFeet.y;
        alignOff = new Vector3(cIdleFeet.x - cBase.x, -ground, cIdleFeet.z - cBase.z) / HS;
        sb.AppendLine("align: ground=" + F3(ground) + " off=" + V3(alignOff) + " seamOff=" + V3(seamOff));

        // ---- trilhas dos pés do mocap ----
        int nt = Mathf.FloorToInt(sMax * TR) + 1;
        var trL = new Track { p = new Vector3[nt], q = new Quaternion[nt] }; var trR = new Track { p = new Vector3[nt], q = new Quaternion[nt] };
        for (int i = 0; i < nt; i++) { var bp = BaseAt(i / TR); handler.SetHumanPose(ref bp); trL.p[i] = lFoot.position; trL.q[i] = lFoot.rotation; trR.p[i] = rFoot.position; trR.q[i] = rFoot.rotation; }
        var mvL = trL.Moving(); var mvR = trR.Moving();
        foreach (var iv in mvL) sb.AppendLine("L move " + F3(iv[0]) + " -> " + F3(iv[1]));
        foreach (var iv in mvR) sb.AppendLine("R move " + F3(iv[0]) + " -> " + F3(iv[1]));

        var planR = new FootPlan { tr = trR, idleP = idleRp, idleQ = idleRq, a1 = mvR[0][0], b1 = mvR[0][1], a2 = mvR[1][0], b2 = mvR[1][1] };
        planR.roll0 = planR.a1 - ROLL_LEAD; planR.flat = planR.b2 + FLAT_LAG;
        var planL = new FootPlan { tr = trL, idleP = idleLp, idleQ = idleLq, a1 = mvL[0][0], b1 = mvL[0][1], a2 = mvL[1][0], b2 = mvL[1][1], k = KCLOSE };
        planL.roll0 = planL.a1 - ROLL_LEAD; planL.flat = planL.b2 + FLAT_LAG;
        // pose final = idle transladado para onde o pé direito pousa
        Vector3 shift = new Vector3(0f, 0f, trR.P(planR.flat).z - idleRp.z);
        planR.finalP = idleRp + shift; planR.finalQ = idleRq; planL.finalP = idleLp + shift; planL.finalQ = idleLq;
        planR.Init(); planL.Init();
        HumanPose idleEnd = Clone(idle0); idleEnd.bodyPosition += shift / HS;

        float tDec = planR.b2, tEnd = tDec + DSTOP;
        float zDec = BaseAt(tDec).bodyPosition.z, vDec = (BaseAt(tDec + 0.02f).bodyPosition.z - BaseAt(tDec - 0.02f).bodyPosition.z) / 0.04f, zFin = idleEnd.bodyPosition.z;
        // tempo real de cada quadro (o miolo da travessia toca mais devagar)
        var tw = new float[400];
        for (int f = 1; f < tw.Length; f++) tw[f] = tw[f - 1] + (1f / FPS) / (1f - SLOW * Env((f - 0.5f) / FPS, SLOW_IN0, SLOW_IN1, SLOW_OUT0, SLOW_OUT1));
        int fEnd = Mathf.CeilToInt(tEnd * FPS);
        int N = Mathf.CeilToInt((Mathf.Max(tEnd, planL.FlatTime()) + 0.20f) * FPS);
        while (0.9f * tw[N] < tw[fEnd] - 0.08f) N++;   // a saída do estado começa em 90% do clipe: até lá o corpo já tem que estar no idle
        sb.AppendLine("sched: tDec=" + F3(tDec) + " tEnd=" + F3(tEnd) + " LflatT=" + F3(planL.FlatTime()) + " RflatT=" + F3(planR.FlatTime()) + " N=" + N + " duracaoReal=" + F3(tw[N]) + " idleEm=" + F3(tw[fEnd]) + " saidaEm=" + F3(0.9f * tw[N]) + " vDec=" + F3(vDec) + " avanco=" + F3(shift.z));

        // ---- corpo por quadro (antes dos aditivos) ----
        var body = new HumanPose[N + 1];
        for (int f = 0; f <= N; f++)
        {
            float t = f / FPS;
            HumanPose p = BaseAt(t);
            if (t > tDec)
            {
                float u = Mathf.Clamp01((t - tDec) / DSTOP), b = u * u * u * (u * (6f * u - 15f) + 10f);
                float u2 = u * u, u3 = u2 * u;
                float z = (2 * u3 - 3 * u2 + 1) * zDec + (u3 - 2 * u2 + u) * DSTOP * vDec + (-2 * u3 + 3 * u2) * zFin;
                var q = Mix(p, idleEnd, b); q.bodyPosition = new Vector3(q.bodyPosition.x, q.bodyPosition.y, z); p = q;
            }
            float a = SStep(t / T_IN);
            if (a < 1f) p = Mix(idle0, p, a);
            body[f] = p;
        }
        // quadro estável: CoM suavizado (sem o balanço dos passos), é nele que a mão "flutua"
        var steady = new Vector3[N + 1]; float sigma = 0.15f * FPS;
        for (int f = 0; f <= N; f++)
        {
            Vector3 acc = Vector3.zero; float wsum = 0;
            for (int g = -15; g <= 15; g++) { int k = Mathf.Clamp(f + g, 0, N); float w = Mathf.Exp(-0.5f * g * g / (sigma * sigma)); acc += body[k].bodyPosition * HS * w; wsum += w; }
            acc /= wsum; steady[f] = new Vector3(acc.x, 0, acc.z);
        }

        var kQ = new Quaternion[kT.Length];   // base "dedos/palma" em espaço de mundo (sem a base local da mão)
        for (int i = 0; i < kT.Length; i++) { Vector3 F = kF[i].normalized; Vector3 Nn = (kN[i] - F * Vector3.Dot(kN[i], F)).normalized; kQ[i] = Quaternion.LookRotation(F, Nn); }

        var rightArm = new List<int>(); var rightFingers = new List<int>(); var leftFingers = new List<int>(); var open = new float[NM];
        for (int i = 0; i < NM; i++)
        {
            string m = mn[i];
            if (m.StartsWith("Right Shoulder") || m.StartsWith("Right Arm") || m.StartsWith("Right Forearm") || m.StartsWith("Right Hand")) rightArm.Add(i);
            foreach (var fg in fingers)
            {
                if (m.StartsWith("Right " + fg + " ")) rightFingers.Add(i);
                if (m.StartsWith("Left " + fg + " "))
                {
                    leftFingers.Add(i);
                    if (m.EndsWith("Spread")) open[i] = fg == "Thumb" ? 0.55f : fg == "Index" ? 0.45f : fg == "Middle" ? 0.10f : 0.40f;
                    else open[i] = fg == "Thumb" ? 0.30f : m.Contains(" 1 ") ? 0.42f : 0.52f;
                }
            }
        }
        int mSpineFB = MI("Spine Front-Back"), mChestFB = MI("Chest Front-Back"), mUChestFB = MI("UpperChest Front-Back");
        int mSpineTw = MI("Spine Twist Left-Right"), mChestTw = MI("Chest Twist Left-Right"), mUChestTw = MI("UpperChest Twist Left-Right");
        int mNeckNod = MI("Neck Nod Down-Up"), mHeadNod = MI("Head Nod Down-Up"), mNeckTurn = MI("Neck Turn Left-Right"), mHeadTurn = MI("Head Turn Left-Right");
        int mShUp = MI("Left Shoulder Down-Up"), mShFB = MI("Left Shoulder Front-Back");

        var handRel = new Vector3[N + 1]; var hintRel = new Vector3[N + 1];
        for (int f = 0; f <= N; f++) { handRel[f] = Spline(kT, kP, f / FPS); hintRel[f] = Spline(kT, kH, f / FPS); }
        for (int pass = 0; pass < 2; pass++) { handRel = Blur(handRel); hintRel = Blur(hintRel); }

        // ---- laço principal ----
        var poses = new List<HumanPose>();
        var ankL = new Vector3[N + 1]; var ankR = new Vector3[N + 1]; var handP = new Vector3[N + 1]; var shoP = new Vector3[N + 1]; var elbP = new Vector3[N + 1]; var finD = new Vector3[N + 1]; var palD = new Vector3[N + 1]; var headP = new Vector3[N + 1]; var hipP = new Vector3[N + 1]; var handErr = new float[N + 1]; var overL = new float[N + 1]; var overR = new float[N + 1];
        for (int f = 0; f <= N; f++)
        {
            float t = f / FPS;
            HumanPose p = Clone(body[f]);
            float E = Env(t, E_IN0, E_IN1, E_OUT0, E_OUT1);
            p.muscles[mSpineFB] += sFB * LEAN * 0.35f / 40f * E; p.muscles[mChestFB] += sFB * LEAN * 0.40f / 40f * E; p.muscles[mUChestFB] += sFB * LEAN * 0.25f / 20f * E;
            p.muscles[mSpineTw] += TWIST * 0.30f / 40f * E; p.muscles[mChestTw] += TWIST * 0.40f / 40f * E; p.muscles[mUChestTw] += TWIST * 0.30f / 20f * E;
            p.muscles[mNeckNod] -= 5f / 40f * E; p.muscles[mHeadNod] -= 7f / 40f * E;
            p.muscles[mNeckTurn] -= TWIST * 0.30f / 40f * E; p.muscles[mHeadTurn] -= TWIST * 0.30f / 40f * E;
            p.muscles[mShUp] += 0.35f * E; p.muscles[mShFB] -= 0.40f * E;
            p.bodyPosition = p.bodyPosition - new Vector3(0, HIPDROP * E / HS, 0);
            foreach (int i in rightArm) p.muscles[i] = Mathf.Lerp(p.muscles[i], idle0.muscles[i], RIGHT_IDLE_MIX);
            foreach (int i in rightFingers) p.muscles[i] = idle0.muscles[i];
            float rw = Env(t, RW_IN0, RW_IN1, RW_OUT0, RW_OUT1);
            foreach (int i in leftFingers) p.muscles[i] = Mathf.Lerp(p.muscles[i], open[i], rw);
            handler.SetHumanPose(ref p);

            Vector3 fp; Quaternion fq;
            planL.Eval(t, out fp, out fq); fp.y = Mathf.Max(fp.y, floorY); overL[f] = SolveLeg(lUp, lLow, lFoot, fp, fq);
            planR.Eval(t, out fp, out fq); fp.y = Mathf.Max(fp.y, floorY); overR[f] = SolveLeg(rUp, rLow, rFoot, fp, fq);

            float pw = Env(t, PW_IN0, PW_IN1, PW_OUT0, PW_OUT1);
            Vector3 handTarget = lHand.position;
            if (pw > 0f)
            {
                Quaternion fkRot = lHand.rotation;
                handTarget = Vector3.Lerp(lHand.position, steady[f] + handRel[f], pw);
                Vector3 hint = Vector3.Lerp(lFore.position, steady[f] + hintRel[f], pw);
                IK2(lArm, lFore, lHand, handTarget, hint);
                Quaternion kq = SlerpKeys(kT, kQ, t);
                Vector3 fore = (lHand.position - lFore.position).normalized;
                Vector3 F = Vector3.RotateTowards(fore, kq * Vector3.forward, MAX_WRIST * Mathf.Deg2Rad, 0f).normalized;
                Vector3 Nn = kq * Vector3.up; Nn = (Nn - F * Vector3.Dot(Nn, F)).normalized;
                SetHandRot(lFore, lHand, Quaternion.Slerp(fkRot, Quaternion.LookRotation(F, Nn) * handLocalBasisInv, rw));
            }

            var outP = new HumanPose(); handler.GetHumanPose(ref outP);
            poses.Add(outP);
            handler.SetHumanPose(ref outP);   // ida e volta: é isto que o jogo vai tocar
            ankL[f] = lFoot.position; ankR[f] = rFoot.position; handP[f] = lHand.position; shoP[f] = lArm.position; elbP[f] = lFore.position; finD[f] = (mid1.position - lHand.position).normalized; palD[f] = lHand.rotation * pLocal; headP[f] = head.position; hipP[f] = hips.position; handErr[f] = (lHand.position - handTarget).magnitude;
        }

        // ---- diagnóstico ----
        float slideL0 = 0, slideR0 = 0, slideL1 = 0, slideR1 = 0, maxOver = 0, maxHandErr = 0;
        for (int f = 0; f <= N; f++)
        {
            float t = f / FPS;
            if (t <= planL.roll0) slideL0 = Mathf.Max(slideL0, (ankL[f] - planL.idleP).magnitude);
            if (t <= planR.roll0) slideR0 = Mathf.Max(slideR0, (ankR[f] - planR.idleP).magnitude);
            if (planL.Tau(t) >= planL.flat) slideL1 = Mathf.Max(slideL1, (ankL[f] - planL.finalP).magnitude);
            if (planR.Tau(t) >= planR.flat) slideR1 = Mathf.Max(slideR1, (ankR[f] - planR.finalP).magnitude);
            maxOver = Mathf.Max(maxOver, Mathf.Max(overL[f], overR[f])); maxHandErr = Mathf.Max(maxHandErr, handErr[f]);
        }
        sb.AppendLine("diag: erroPeInicio L=" + F3(slideL0) + " R=" + F3(slideR0) + " erroPeFim L=" + F3(slideL1) + " R=" + F3(slideR1) + " pernaEsticadaDemais(max)=" + F3(maxOver) + " erroMao(max)=" + F3(maxHandErr));
        sb.AppendLine("suavidade (aceleracao max m/s2 @t): mao " + Accel(handP) + " cabeca " + Accel(headP) + " quadril " + Accel(hipP) + " peL " + Accel(ankL) + " peR " + Accel(ankR));
        sb.AppendLine(" t   | comZ   vZ    comY  | Lz     Ly    | Rz     Ry    | maoRel | ombroRel | cotoveloRel | dedos | palma | angCotovelo");
        for (int f = 0; f <= N; f++)
        {
            Vector3 com = poses[f].bodyPosition * HS; float vz = f > 0 ? (com.z - poses[f - 1].bodyPosition.z * HS) * FPS : 0f;
            Vector3 fl = new Vector3(com.x, 0, com.z);
            sb.AppendLine(string.Format(Inv, "{0:F2} | {1:F3} {2:F2} {3:F3} | {4:F3} {5:F3} | {6:F3} {7:F3} | {8} | {9} | {10} | {11} | {12} | {13:F0}", f / FPS, com.z, vz, com.y, ankL[f].z, ankL[f].y, ankR[f].z, ankR[f].y, V3(handP[f] - fl), V3(shoP[f] - fl), V3(elbP[f] - fl), V3(finD[f]), V3(palD[f]), Vector3.Angle(shoP[f] - elbP[f], handP[f] - elbP[f])) + " acel mao/cab/quad=" + A1(handP, f) + "/" + A1(headP, f) + "/" + A1(hipP, f) + " punho=" + Vector3.Angle(handP[f] - elbP[f], finD[f]).ToString("F0", Inv));
        }

        if (outDir != null)
        {
            SetupRender(scene, idleCom.z + FOG_DIST);
            var frames = new int[12]; for (int i = 0; i < 12; i++) frames[i] = Mathf.RoundToInt(i * N / 11f);
            for (int view = 0; view < 3; view++) RenderSheet(poses, frames, view, outDir + "fog_view" + view + ".png");
            var close = new int[12]; for (int i = 0; i < 12; i++) close[i] = Mathf.RoundToInt(Mathf.Lerp(0.20f, 2.30f, i / 11f) * FPS);
            RenderSheet(poses, close, 3, outDir + "fog_close_front.png"); RenderSheet(poses, close, 4, outDir + "fog_close_side.png");
        }
        int shotAt = mode.IndexOf("shot=");
        if (shotAt >= 0 && outDir != null)
        {
            int sf = Mathf.Clamp(Mathf.RoundToInt(float.Parse(mode.Substring(shotAt + 5), Inv) * FPS), 0, N);
            var sp = poses[sf]; handler.SetHumanPose(ref sp);
            string chain = ""; for (Transform x = lHand; x != null && x != lArm.parent; x = x.parent) chain = x.name + "(" + F3(x.localPosition.magnitude * x.parent.lossyScale.x) + ") < " + chain;
            sb.AppendLine("shot f=" + sf + " cadeia: " + chain + " |ombro-cotovelo|=" + F3((lFore.position - lArm.position).magnitude) + " |cotovelo-mao|=" + F3((lHand.position - lFore.position).magnitude));
            foreach (var smr in animator.GetComponentsInChildren<SkinnedMeshRenderer>(false)) if (smr.name.Contains("Left") && (smr.name.Contains("Arm") || smr.name.Contains("Hand") || smr.name.Contains("Elbow")))
            {
                var cnt = new Dictionary<string, int>(); var bw = smr.sharedMesh.boneWeights; var bones = smr.bones;
                foreach (var w in bw) { string bn = bones[w.boneIndex0].name; int c; cnt.TryGetValue(bn, out c); cnt[bn] = c + 1; }
                string d = ""; foreach (var kv in cnt) d += kv.Key + ":" + kv.Value + " ";
                sb.AppendLine("  " + smr.name + " ossos-> " + d);
            }
            Vector3 com = sp.bodyPosition * HS;
            RenderShot(new Vector3(com.x - 0.15f, 1.30f, com.z + 0.25f), new Vector3(-1.5f, 0.1f, 0.15f), outDir + "shot_side.png");
            RenderShot(new Vector3(com.x - 0.15f, 1.30f, com.z + 0.25f), new Vector3(-0.9f, 0.25f, 1.4f), outDir + "shot_front.png");
            RenderShot(new Vector3(com.x, 1.0f, com.z), new Vector3(0.5f, 0.7f, -3.0f), outDir + "shot_back.png");
        }
        if (mode.StartsWith("save")) SaveClip(poses, cIdle, tw);
    }

    // ---------------- preview ----------------
    const int TW = 260, TH = 340;
    static void SetupRender(Scene scene, float fogZ)
    {
        var l1 = new GameObject("L1"); SceneManager.MoveGameObjectToScene(l1, scene); var li = l1.AddComponent<Light>(); li.type = LightType.Directional; li.intensity = 1.3f; l1.transform.rotation = Quaternion.Euler(40, 150, 0);
        var l2 = new GameObject("L2"); SceneManager.MoveGameObjectToScene(l2, scene); var lj = l2.AddComponent<Light>(); lj.type = LightType.Directional; lj.intensity = 0.7f; l2.transform.rotation = Quaternion.Euler(25, -40, 0);
        var sh = Shader.Find("Universal Render Pipeline/Lit"); if (sh == null) sh = Shader.Find("Standard");
        var mGround = new Material(sh); mGround.color = new Color(0.20f, 0.21f, 0.23f); var mFog = new Material(sh); mFog.color = new Color(0.85f, 0.75f, 0.35f);
        var ground = GameObject.CreatePrimitive(PrimitiveType.Cube); SceneManager.MoveGameObjectToScene(ground, scene); ground.transform.position = new Vector3(0, -0.05f, 1.5f); ground.transform.localScale = new Vector3(12, 0.1f, 14); ground.GetComponent<Renderer>().sharedMaterial = mGround;
        for (int i = -1; i <= 1; i += 2)
        {
            var post = GameObject.CreatePrimitive(PrimitiveType.Cube); SceneManager.MoveGameObjectToScene(post, scene);
            post.transform.position = new Vector3(i * 0.95f, 1.05f, fogZ); post.transform.localScale = new Vector3(0.04f, 2.1f, 0.04f); post.GetComponent<Renderer>().sharedMaterial = mFog;
        }
        var cg = new GameObject("cam"); SceneManager.MoveGameObjectToScene(cg, scene); camT = cg.transform;
        cam = cg.AddComponent<Camera>(); cam.scene = scene; cam.cameraType = CameraType.Preview; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(0.36f, 0.38f, 0.42f);
        cam.fieldOfView = 36; cam.nearClipPlane = 0.1f; cam.farClipPlane = 60; cam.enabled = false;
        rt = new RenderTexture(TW, TH, 24); cam.targetTexture = rt;
    }

    static void RenderSheet(List<HumanPose> poses, int[] frames, int view, string file)
    {
        int cols = 6, rows = (frames.Length + cols - 1) / cols;
        var sheet = new Texture2D(cols * TW, rows * TH, TextureFormat.RGB24, false);
        for (int i = 0; i < frames.Length; i++)
        {
            var p = poses[frames[i]]; handler.SetHumanPose(ref p);
            Vector3 com = p.bodyPosition * HS; var target = new Vector3(com.x, 0.95f, com.z);
            if (view == 0) camT.position = target + new Vector3(-3.4f, 0.15f, 0f);          // lado esquerdo
            else if (view == 1) camT.position = target + new Vector3(0.9f, 0.9f, -3.3f);   // por trás, como a câmera do jogo
            else if (view == 2) camT.position = target + new Vector3(-1.7f, 0.35f, 2.7f);  // frente-esquerda
            else { target = new Vector3(com.x - 0.10f, 1.28f, com.z + 0.25f); camT.position = target + (view == 3 ? new Vector3(-1.0f, 0.25f, 1.9f) : new Vector3(-2.1f, 0.1f, 0.1f)); }   // closes do braço
            camT.LookAt(target);
            cam.Render();
            RenderTexture.active = rt; sheet.ReadPixels(new Rect(0, 0, TW, TH), (i % cols) * TW, (rows - 1 - i / cols) * TH); RenderTexture.active = null;
        }
        sheet.Apply(); System.IO.File.WriteAllBytes(file, sheet.EncodeToPNG()); UnityEngine.Object.DestroyImmediate(sheet);
    }

    static void RenderShot(Vector3 target, Vector3 offset, string file)
    {
        var big = new RenderTexture(760, 760, 24); var old = cam.targetTexture; cam.targetTexture = big;
        camT.position = target + offset; camT.LookAt(target); cam.Render();
        var tex = new Texture2D(760, 760, TextureFormat.RGB24, false); RenderTexture.active = big; tex.ReadPixels(new Rect(0, 0, 760, 760), 0, 0); RenderTexture.active = null; tex.Apply();
        System.IO.File.WriteAllBytes(file, tex.EncodeToPNG()); UnityEngine.Object.DestroyImmediate(tex);
        cam.targetTexture = old; big.Release(); UnityEngine.Object.DestroyImmediate(big);
    }

    // ---------------- gravação ----------------
    static string A1(Vector3[] p, int f) { return f < 1 || f > p.Length - 2 ? "-" : ((p[f + 1] - 2f * p[f] + p[f - 1]).magnitude * FPS * FPS).ToString("F0", Inv); }
    static string Accel(Vector3[] p)
    {
        float mx = 0; int at = 0;
        for (int f = 1; f < p.Length - 1; f++) { float a = (p[f + 1] - 2f * p[f] + p[f - 1]).magnitude * FPS * FPS; if (a > mx) { mx = a; at = f; } }
        return mx.ToString("F0", Inv) + "@" + (at / FPS).ToString("F2", Inv);
    }

    static void SaveClip(List<HumanPose> poses, AnimationClip settingsFrom, float[] tw)
    {
        var clip = new AnimationClip { name = "Pass_Through_Fog_01", frameRate = FPS };
        string[] names = new string[7 + NM];
        names[0] = "RootT.x"; names[1] = "RootT.y"; names[2] = "RootT.z"; names[3] = "RootQ.x"; names[4] = "RootQ.y"; names[5] = "RootQ.z"; names[6] = "RootQ.w";
        for (int i = 0; i < NM; i++) names[7 + i] = cn[i];
        var keys = new Keyframe[names.Length][]; for (int c = 0; c < names.Length; c++) keys[c] = new Keyframe[poses.Count];
        Quaternion prev = poses[0].bodyRotation;
        for (int f = 0; f < poses.Count; f++)
        {
            float t = tw[f]; var p = poses[f]; Quaternion q = p.bodyRotation;
            if (Quaternion.Dot(prev, q) < 0f) q = new Quaternion(-q.x, -q.y, -q.z, -q.w);
            prev = q;
            keys[0][f] = new Keyframe(t, p.bodyPosition.x); keys[1][f] = new Keyframe(t, p.bodyPosition.y); keys[2][f] = new Keyframe(t, p.bodyPosition.z);
            keys[3][f] = new Keyframe(t, q.x); keys[4][f] = new Keyframe(t, q.y); keys[5][f] = new Keyframe(t, q.z); keys[6][f] = new Keyframe(t, q.w);
            for (int i = 0; i < NM; i++) keys[7 + i][f] = new Keyframe(t, p.muscles[i]);
        }
        for (int c = 0; c < names.Length; c++)
        {
            var curve = new AnimationCurve(keys[c]);
            for (int k = 0; k < curve.length; k++) curve.SmoothTangents(k, 0f);
            AnimationUtility.SetEditorCurve(clip, EditorCurveBinding.FloatCurve("", typeof(Animator), names[c]), curve);
        }
        var st = AnimationUtility.GetAnimationClipSettings(settingsFrom);   // mesmo tratamento de root do idle do jogador
        st.loopTime = false; st.loopBlend = false; st.startTime = 0f; st.stopTime = tw[poses.Count - 1];
        AnimationUtility.SetAnimationClipSettings(clip, st);
        var existing = AssetDatabase.LoadAssetAtPath<AnimationClip>(OutClipPath);
        if (existing != null) { EditorUtility.CopySerialized(clip, existing); AnimationUtility.SetAnimationClipSettings(existing, st); EditorUtility.SetDirty(existing); }
        else AssetDatabase.CreateAsset(clip, OutClipPath);
        AssetDatabase.SaveAssets();
        var saved = AssetDatabase.LoadAssetAtPath<AnimationClip>(OutClipPath);
        sb.AppendLine("SALVO: " + OutClipPath + " len=" + F3(saved.length) + " humano=" + saved.isHumanMotion + " avgSpeed=" + V3(saved.averageSpeed));
    }

    // toca o .anim salvo num Animator de verdade (root motion ligado) e mede o que o jogo vai ver
    static void Verify(Scene scene, GameObject go, string outDir)
    {
        var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(OutClipPath);
        if (clip == null) { sb.AppendLine("verify: clipe nao existe"); return; }
        sb.AppendLine("verify: len=" + F3(clip.length) + " humano=" + clip.isHumanMotion + " avgSpeed=" + V3(clip.averageSpeed) + " loop=" + clip.isLooping);
        Transform lFoot = Bone(HumanBodyBones.LeftFoot), rFoot = Bone(HumanBodyBones.RightFoot), hips = Bone(HumanBodyBones.Hips);
        SetupRender(scene, FOG_DIST);
        animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
        const float dt = 1f / 60f; int steps = Mathf.CeilToInt(clip.length / dt);
        {   // referência: como o idle do jogador fica posicionado em relação à raiz
            AnimationClip idle; Load(IdlePath, out idle);
            go.transform.position = Vector3.zero; go.transform.rotation = Quaternion.identity; animator.applyRootMotion = true;
            var g0 = PlayableGraph.Create("fogIdle"); g0.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            var c0 = AnimationClipPlayable.Create(g0, idle); c0.SetApplyFootIK(false);
            var o0 = AnimationPlayableOutput.Create(g0, "out", animator); o0.SetSourcePlayable(c0);
            g0.Play(); g0.Evaluate(0f);
            sb.AppendLine("verify: idle  t=0  raiz=" + V3(go.transform.position) + " L=" + V3(lFoot.position - go.transform.position) + " R=" + V3(rFoot.position - go.transform.position) + " quadril=" + V3(hips.position - go.transform.position));
            g0.Destroy();
        }
        for (int pass = 0; pass < 3; pass++)
        {
            go.transform.position = Vector3.zero; go.transform.rotation = Quaternion.identity;
            animator.applyRootMotion = true;
            var graph = PlayableGraph.Create("fogVerify"); graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            var cp = AnimationClipPlayable.Create(graph, clip); cp.SetApplyFootIK(false);
            var output = AnimationPlayableOutput.Create(graph, "out", animator); output.SetSourcePlayable(cp);
            graph.Play(); graph.Evaluate(0f);
            if (pass == 0) sb.AppendLine("verify: fog   t=0  raiz=" + V3(go.transform.position) + " L=" + V3(lFoot.position - go.transform.position) + " R=" + V3(rFoot.position - go.transform.position) + " quadril=" + V3(hips.position - go.transform.position));
            var sheet = new Texture2D(6 * TW, 2 * TH, TextureFormat.RGB24, false);
            Vector3 l0 = lFoot.position, r0 = rFoot.position; float slideL0 = 0, slideR0 = 0, maxYaw = 0, maxX = 0; Vector3 lPrev = l0, rPrev = r0; float minVL = 99, minVR = 99, slideSumL = 0, slideSumR = 0; int tile = 0;
            for (int i = 0; i <= steps; i++)
            {
                if (i > 0) graph.Evaluate(dt);
                float t = i * dt;
                if (i > 0 && lFoot.position.y < 0.062f && lPrev.y < 0.062f) { Vector3 d = lFoot.position - lPrev; d.y = 0; slideSumL += d.magnitude; }
                if (i > 0 && rFoot.position.y < 0.062f && rPrev.y < 0.062f) { Vector3 d = rFoot.position - rPrev; d.y = 0; slideSumR += d.magnitude; }
                if (pass == 0 && i % 6 == 0) sb.AppendLine(string.Format(Inv, "vt {0:F2} | raiz {1:F3} {2:F3} | L {3:F3} {4:F3} {5:F3} | R {6:F3} {7:F3} {8:F3}", t, go.transform.position.x, go.transform.position.z, lFoot.position.x, lFoot.position.y, lFoot.position.z, rFoot.position.x, rFoot.position.y, rFoot.position.z));
                if (t < 0.30f) { slideL0 = Mathf.Max(slideL0, (lFoot.position - l0).magnitude); slideR0 = Mathf.Max(slideR0, (rFoot.position - r0).magnitude); }
                maxYaw = Mathf.Max(maxYaw, Quaternion.Angle(go.transform.rotation, Quaternion.identity)); maxX = Mathf.Max(maxX, Mathf.Abs(go.transform.position.x));
                lPrev = lFoot.position; rPrev = rFoot.position;
                if (tile < 12 && i >= Mathf.RoundToInt(tile * steps / 11f))
                {
                    var target = new Vector3(hips.position.x, 0.95f, hips.position.z);
                    camT.position = target + (pass == 0 ? new Vector3(-3.4f, 0.15f, 0f) : pass == 1 ? new Vector3(0.9f, 0.9f, -3.3f) : new Vector3(-1.7f, 0.35f, 2.7f)); camT.LookAt(target); cam.Render();
                    RenderTexture.active = rt; sheet.ReadPixels(new Rect(0, 0, TW, TH), (tile % 6) * TW, (1 - tile / 6) * TH); RenderTexture.active = null; tile++;
                }
            }
            if (pass == 0)
            {
                Vector3 lEnd = lFoot.position, rEnd = rFoot.position, root = go.transform.position;
                sb.AppendLine("verify: raizFinal=" + V3(root) + " desvioLateralMax=" + F3(maxX) + " giroMaxRaiz=" + F3(maxYaw) + "graus deslizePeInicio L=" + F3(slideL0) + " R=" + F3(slideR0) + " deslizeTotalPeNoChao L=" + F3(slideSumL) + " R=" + F3(slideSumR) + " m");
                sb.AppendLine("verify: pesFinaisRelRaiz L=" + V3(lEnd - root) + " R=" + V3(rEnd - root) + " (idle: L=" + V3(l0) + " R=" + V3(r0) + ")");
            }
            sheet.Apply(); System.IO.File.WriteAllBytes(outDir + "verify_view" + pass + ".png", sheet.EncodeToPNG()); UnityEngine.Object.DestroyImmediate(sheet);
            graph.Destroy();
        }
    }
}
