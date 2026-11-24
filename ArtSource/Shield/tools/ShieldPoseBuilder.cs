// Escudo preso no braço esquerdo (estilo Elden Ring): malha com as alças ajustadas, encaixe na mão e duas poses de braço.
// - Malha: cópia do SM_Wep_Shield_02 com a alça de trás no meio do antebraço e funda o bastante para o braço passar.
// - Encaixe: punho fechado na alça da frente, antebraço ao longo do X do escudo, frente (+Z) para o dorso da mão.
// - Poses (só braço/dedos esquerdos, tocadas numa layer com máscara): Shield_Carry_L e Shield_Guard_L.
// Fica fora de Assets de propósito: é compilado em memória e executado pelo Unity MCP (execute_code),
// como o ArtSource/FogWall/tools/FogPassBuilder.cs. Modos: "measure", "render" (só preview), "save".
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class ShieldPoseBuilder
{
    const string Nephilite = "Assets/Addons/Nephilite Studios/Straight Sword Animation Set/Animations/";
    const string IdlePath = Nephilite + "core/core_main_idle_01.fbx";
    const string GuardIdlePath = Nephilite + "off/straight_sword_off_guard_idle_01.fbx";
    const string PlayerPrefabPath = "Assets/Prefabs/Characters/Player.prefab";
    const string ShieldSrcPrefab = "Assets/Synty/PolygonFantasyHeroCharacters/Prefabs/Weapons/SM_Wep_Shield_02.prefab";
    const string ShieldPrefabPath = "Assets/Prefabs/Items/Weapons/Weapon_Medium_Shield_01.prefab";
    const string MeshDir = "Assets/Art/Models/Weapons";
    const string MeshOut = MeshDir + "/SM_Wep_Shield_02_Enarmes.asset";
    const string ClipDir = "Assets/Art/Animations/Player/Shield";
    const string MaskOut = "Assets/Art/Animations/_Masks/Shield Arm Left.mask";

    // ---------------- geometria do escudo (medida na malha) ----------------
    const float BAR_X = 0.153f;          // |x| do centro das alças
    const float BAR_Y = 0.017f;          // centro das alças em y
    const float BAR_Z = -0.079f;         // centro da seção da alça em z
    const float BAR_INNER_Z = -0.058f;   // face interna da alça (lado da placa)
    const float STRAP_FROM_ELBOW = 0.12f;  // onde a alça de trás abraça o antebraço (m a partir do cotovelo)
    const float FOREARM_R = 0.056f;      // raio do antebraço com braçadeira, na altura da alça
    const float STRAP_CLEAR = 0.008f;

    // ---------------- dedos (punho fechado) ----------------
    static string[] FIST_NAMES = {
        "Left Index 1 Stretched", "Left Index 2 Stretched", "Left Index 3 Stretched",
        "Left Middle 1 Stretched", "Left Middle 2 Stretched", "Left Middle 3 Stretched",
        "Left Ring 1 Stretched", "Left Ring 2 Stretched", "Left Ring 3 Stretched",
        "Left Little 1 Stretched", "Left Little 2 Stretched", "Left Little 3 Stretched",
        "Left Thumb 1 Stretched", "Left Thumb 2 Stretched", "Left Thumb 3 Stretched",
        "Left Index Spread", "Left Middle Spread", "Left Ring Spread", "Left Little Spread" };
    static float[] FIST_VALUES = {
        -0.75f, -1f, -1f,
        -0.75f, -1f, -1f,
        -0.75f, -1f, -1f,
        -0.75f, -1f, -1f,
        -0.30f, -0.70f, -0.70f,
        0f, 0f, 0f, 0f };

    // ---------------- poses (espaço do personagem: pés na origem, olhando +Z, esquerda = -X) ----------------
    // fore = direção cotovelo->punho; face = para onde a frente do escudo aponta; elbow = onde o cotovelo deve ficar
    // (projetado na esfera do braço a partir do ombro).
    // carregado: cotovelo aberto ao lado do quadril, antebraço para frente; escudo em pé ao lado, virado para fora
    public static Vector3 C_FORE = new Vector3(0.36f, -0.08f, 0.93f);
    public static Vector3 C_FACE = new Vector3(-1.00f, 0.10f, 0.25f);
    public static Vector3 C_ELBOW = new Vector3(-0.34f, 1.06f, 0.00f);
    // guarda: antebraço deitado na frente do peito, escudo cobrindo do joelho aos olhos (pose de guarda agachada)
    public static Vector3 G_FORE = new Vector3(1.00f, 0.05f, -0.15f);
    public static Vector3 G_FACE = new Vector3(0.00f, 0.15f, 1.00f);
    public static Vector3 G_ELBOW = new Vector3(-0.26f, 0.98f, 0.40f);

    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    static StringBuilder sb;
    static Animator animator; static HumanPoseHandler handler; static int NM; static string[] mn, cn;
    static GameObject player; static Transform slot;
    static Transform lUp, lFore, lHand;
    static Camera cam; static RenderTexture rt;

    // quadro da mão (local da mão, punho reto, punho fechado)
    static Vector3 aH, zH, fistH, elbowH;
    static Quaternion rAtt; static Vector3 pAtt;   // escudo no espaço local da mão
    static float gripX, elbowBarX;                  // x das alças no escudo original
    static Mesh shieldMesh; static Material shieldMat;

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

    static void ApplyFist(HumanPose p) { for (int i = 0; i < FIST_NAMES.Length; i++) p.muscles[MI(FIST_NAMES[i])] = FIST_VALUES[i]; }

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

    static void Build(Scene scene, string mode, string outDir)
    {
        player = (GameObject)UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(PlayerPrefabPath));
        SceneManager.MoveGameObjectToScene(player, scene);
        player.transform.position = Vector3.zero; player.transform.rotation = Quaternion.identity;
        foreach (var s in player.GetComponentsInChildren<SkinnedMeshRenderer>(true)) s.updateWhenOffscreen = true;
        animator = player.GetComponent<Animator>();
        handler = new HumanPoseHandler(animator.avatar, player.transform);
        foreach (var s in player.GetComponentsInChildren<WeaponModelInstantiationSlot>(true)) if (s.weaponSlot == WeaponModelSlot.LeftHandWeaponSlot) slot = s.transform;
        mn = HumanTrait.MuscleName; NM = mn.Length; cn = new string[NM];
        string[] sides = { "Left", "Right" }; string[] fingers = { "Thumb", "Index", "Middle", "Ring", "Little" };
        for (int i = 0; i < NM; i++) { cn[i] = mn[i]; foreach (var s in sides) foreach (var f in fingers) { var pre = s + " " + f + " "; if (mn[i].StartsWith(pre)) cn[i] = s + "Hand." + f + "." + mn[i].Substring(pre.Length); } }
        lUp = Bone(HumanBodyBones.LeftUpperArm); lFore = Bone(HumanBodyBones.LeftLowerArm); lHand = Bone(HumanBodyBones.LeftHand);

        AnimationClip cIdle, cGuard;
        var dIdle = Load(IdlePath, out cIdle); var dGuard = Load(GuardIdlePath, out cGuard);
        HumanPose idle = Sample(dIdle, 0f), guardIdle = Sample(dGuard, 0f);

        MeasureHand(idle);
        BuildMesh();

        if (mode == "measure")
        {
            foreach (var kv in new[] { new KeyValuePair<string, HumanPose>("idle", idle), new KeyValuePair<string, HumanPose>("guarda", guardIdle) })
            {
                Apply(kv.Value);
                sb.AppendLine(kv.Key + ": ombroE=" + V3(lUp.position) + " cotoveloE=" + V3(lFore.position) + " maoE=" + V3(lHand.position)
                    + " quadril=" + V3(Bone(HumanBodyBones.Hips).position) + " peito=" + V3(Bone(HumanBodyBones.Chest).position)
                    + " pescoco=" + V3(Bone(HumanBodyBones.Neck).position) + " cabeca=" + V3(Bone(HumanBodyBones.Head).position)
                    + " joelhoE=" + V3(Bone(HumanBodyBones.LeftLowerLeg).position));
            }
            return;
        }

        HumanPose carry = SolvePose("carry", idle, C_FORE, C_FACE, C_ELBOW);
        HumanPose guard = SolvePose("guard", guardIdle, G_FORE, G_FACE, G_ELBOW);

        if (mode == "render")
        {
            SetupRender(scene);
            string[] baseNames = { "core/core_main_idle_01", "core/core_main_walk_F_01", "core/core_main_run_F_01", "core/core_main_sprint_F_01" };
            RenderSet(carry, baseNames, outDir + "carry.png", false);
            RenderSet(guard, new[] { "off/straight_sword_off_guard_idle_01", "off/straight_sword_off_walk_guard_F_01", "off/straight_sword_off_walk_guard_L_01", "off/straight_sword_off_walk_guard_B_01" }, outDir + "guard.png", true);
            Check(carry, baseNames, "carry");
            Check(guard, new[] { "off/straight_sword_off_guard_idle_01", "off/straight_sword_off_walk_guard_F_01", "off/straight_sword_off_walk_guard_R_01", "off/straight_sword_off_walk_guard_L_01", "off/straight_sword_off_walk_guard_B_01" }, "guard");
            return;
        }

        if (mode == "save") { Save(carry, guard); return; }
        throw new Exception("modo desconhecido: " + mode);
    }

    // ---------------- mão ----------------
    // o osso da mão tem escala 0.01 (o Root do Synty é 0.01): pontos ficam em metros usando só posição e rotação
    static Vector3 HandLocal(Vector3 world) { return Quaternion.Inverse(lHand.rotation) * (world - lHand.position); }
    static Vector3 HandWorld(Vector3 local) { return lHand.position + lHand.rotation * local; }

    static void MeasureHand(HumanPose idle)
    {
        var p = Clone(idle);
        p.muscles[MI("Left Hand Down-Up")] = 0f; p.muscles[MI("Left Hand In-Out")] = 0f;
        ApplyFist(p); Apply(p);
        Transform iP = Bone(HumanBodyBones.LeftIndexProximal), mP = Bone(HumanBodyBones.LeftMiddleProximal);
        Transform iI = Bone(HumanBodyBones.LeftIndexIntermediate), mI = Bone(HumanBodyBones.LeftMiddleIntermediate);
        Transform iD = Bone(HumanBodyBones.LeftIndexDistal), mD = Bone(HumanBodyBones.LeftMiddleDistal);
        Vector3 a = (lHand.position - lFore.position).normalized;
        Vector3 knuckles = (iP.position + mP.position) * 0.5f;
        Vector3 curl = ((iI.position + mI.position + (iD != null ? iD.position : iI.position) + (mD != null ? mD.position : mI.position)) * 0.25f);
        Vector3 fist = (knuckles + curl) * 0.5f;
        Vector3 g = Vector3.ProjectOnPlane(iP.position - mP.position, a).normalized;   // lado do polegar
        Vector3 palm = Vector3.ProjectOnPlane(Vector3.ProjectOnPlane(curl - knuckles, a), g).normalized;
        Vector3 z = Vector3.Cross(a, g).normalized; if (Vector3.Dot(z, palm) > 0f) z = -z;            // dorso da mão
        aH = lHand.InverseTransformDirection(a); zH = lHand.InverseTransformDirection(z);
        Vector3 gH = lHand.InverseTransformDirection(Vector3.Cross(z, a).normalized);                  // ortogonal, lado do polegar
        if (Vector3.Dot(gH, lHand.InverseTransformDirection(g)) < 0f) gH = -gH;
        fistH = HandLocal(fist); elbowH = HandLocal(lFore.position);

        rAtt = Quaternion.LookRotation(zH, gH);                       // escudo: +Z = dorso, +Y = polegar
        float sx = Vector3.Dot(rAtt * Vector3.right, aH);             // +X do escudo aponta para a ponta da mão?
        gripX = sx > 0f ? BAR_X : -BAR_X; elbowBarX = -gripX;         // refinado em BuildMesh com o centro real das alças
        sb.AppendLine("mao: antebraco(local)=" + V3(aH) + " dorso=" + V3(zH) + " polegar=" + V3(gH) + " punho(local)=" + V3(fistH)
            + " dedos-dorso=" + F3(Vector3.Dot(palm, z)) + " sx=" + F3(sx));
    }

    // ---------------- malha com a alça de trás no antebraço ----------------
    static void BuildMesh()
    {
        var src = AssetDatabase.LoadAssetAtPath<GameObject>(ShieldSrcPrefab).GetComponentInChildren<MeshFilter>().sharedMesh;
        shieldMat = AssetDatabase.LoadAssetAtPath<GameObject>(ShieldSrcPrefab).GetComponentInChildren<MeshRenderer>().sharedMaterial;
        shieldMesh = UnityEngine.Object.Instantiate(src); shieldMesh.name = "SM_Wep_Shield_02_Enarmes";
        var v = shieldMesh.vertices; var tri = shieldMesh.triangles;

        // ilhas: triângulos + vértices na mesma posição
        int n = v.Length; var par = new int[n]; for (int i = 0; i < n; i++) par[i] = i;
        Func<int, int> find = null; find = x => { while (par[x] != x) { par[x] = par[par[x]]; x = par[x]; } return x; };
        Action<int, int> uni = (x, y) => { x = find(x); y = find(y); if (x != y) par[x] = y; };
        for (int t = 0; t < tri.Length; t += 3) { uni(tri[t], tri[t + 1]); uni(tri[t], tri[t + 2]); }
        var byPos = new Dictionary<Vector3, int>();
        for (int i = 0; i < n; i++) { Vector3 k = new Vector3(Mathf.Round(v[i].x * 1e4f), Mathf.Round(v[i].y * 1e4f), Mathf.Round(v[i].z * 1e4f)); int j; if (byPos.TryGetValue(k, out j)) uni(i, j); else byPos[k] = i; }

        // ilha da alça de trás: inteira do lado do cotovelo, funda (z < -0.08) e sem tocar a placa longe dali
        var minZ = new Dictionary<int, float>(); var spanX = new Dictionary<int, Vector2>(); var count = new Dictionary<int, int>();
        for (int i = 0; i < n; i++)
        {
            int r = find(i);
            if (!minZ.ContainsKey(r)) { minZ[r] = 9f; spanX[r] = new Vector2(9f, -9f); count[r] = 0; }
            minZ[r] = Mathf.Min(minZ[r], v[i].z); var s = spanX[r]; s.x = Mathf.Min(s.x, v[i].x); s.y = Mathf.Max(s.y, v[i].x); spanX[r] = s; count[r]++;
        }
        float side = Mathf.Sign(elbowBarX); var bar = new Dictionary<int, bool>(); var gripBar = new Dictionary<int, bool>();
        foreach (var kv in minZ)
        {
            var s = spanX[kv.Key]; if (kv.Value >= -0.08f || s.y - s.x >= 0.08f) continue;
            if (s.x * side > 0.10f && s.y * side > 0.10f) bar[kv.Key] = true;
            else if (s.x * side < -0.10f && s.y * side < -0.10f) gripBar[kv.Key] = true;
        }
        if (bar.Count == 0 || gripBar.Count == 0) throw new Exception("ilhas das alcas nao encontradas");
        float oldX = BarCenterX(v, bar, find), gx = BarCenterX(v, gripBar, find);
        gripX = gx; elbowBarX = oldX;
        pAtt = fistH - rAtt * new Vector3(gripX, BAR_Y, BAR_Z);

        // onde o antebraço cruza o escudo, no espaço do escudo
        Vector3 eS = Quaternion.Inverse(rAtt) * (elbowH - pAtt), wS = Quaternion.Inverse(rAtt) * (Vector3.zero - pAtt);
        Vector3 at = Vector3.Lerp(eS, wS, STRAP_FROM_ELBOW / (wS - eS).magnitude);
        float dx = at.x - oldX;
        float plateOld = PlateBack(v, tri, bar, find, oldX), plateNew = PlateBack(v, tri, bar, find, at.x);
        float dzBase = plateNew - plateOld;
        float innerWant = at.z - FOREARM_R - STRAP_CLEAR;
        float dzDeep = Mathf.Min(0f, innerWant - (BAR_INNER_Z + dzBase));
        int moved = 0;
        for (int i = 0; i < n; i++)
        {
            if (!bar.ContainsKey(find(i))) continue;
            float z = v[i].z;
            v[i] = new Vector3(v[i].x + dx, v[i].y, z + dzBase + (z < -0.035f ? dzDeep : 0f));
            moved++;
        }
        shieldMesh.vertices = v; shieldMesh.RecalculateBounds();
        sb.AppendLine("malha: alcaPunhoX=" + F3(gripX) + " alcaTrasX=" + F3(oldX) + " ilhas da alca=" + bar.Count + " vertices movidos=" + moved + " antebraco na alca (escudo)=" + V3(at)
            + " dx=" + F3(dx) + " dzBase=" + F3(dzBase) + " dzFundo=" + F3(dzDeep) + " placa velha/nova=" + F3(plateOld) + "/" + F3(plateNew)
            + " cotovelo(escudo)=" + V3(eS) + " pulso(escudo)=" + V3(wS));
    }

    static float BarCenterX(Vector3[] v, Dictionary<int, bool> isl, Func<int, int> find)
    {
        float lo = 9f, hi = -9f;
        for (int i = 0; i < v.Length; i++) if (isl.ContainsKey(find(i)) && v[i].z < -0.05f) { lo = Mathf.Min(lo, v[i].x); hi = Mathf.Max(hi, v[i].x); }
        return (lo + hi) * 0.5f;
    }

    // z da face de trás da placa (fora das ilhas da alça) perto de x, nas alturas onde as pernas da alça encostam
    // raio em +Z por (x, y) contra os triângulos que não são da alça; a primeira batida vindo de trás é a face de trás
    static float PlateBack(Vector3[] v, int[] tri, Dictionary<int, bool> bar, Func<int, int> find, float x)
    {
        float sum = 0f; int hits = 0;
        foreach (float yy in new[] { BAR_Y + 0.10f, BAR_Y - 0.10f })
        {
            float best = 9f;
            for (int t = 0; t < tri.Length; t += 3)
            {
                if (bar.ContainsKey(find(tri[t]))) continue;
                Vector3 a = v[tri[t]], b = v[tri[t + 1]], c = v[tri[t + 2]];
                float d = (b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y);
                if (Mathf.Abs(d) < 1e-9f) continue;
                float u = ((x - a.x) * (c.y - a.y) - (c.x - a.x) * (yy - a.y)) / d;
                float w = ((b.x - a.x) * (yy - a.y) - (x - a.x) * (b.y - a.y)) / d;
                if (u < 0f || w < 0f || u + w > 1f) continue;
                float z = a.z + u * (b.z - a.z) + w * (c.z - a.z);
                if (z > -0.03f && z < best) best = z;
            }
            if (best < 9f) { sum += best; hits++; }
        }
        if (hits == 0) throw new Exception("placa nao encontrada em x=" + x);
        return sum / hits;
    }

    // ---------------- pose ----------------
    static HumanPose SolvePose(string name, HumanPose basePose, Vector3 fore, Vector3 face, Vector3 elbowWant)
    {
        var p0 = Clone(basePose); ApplyFist(p0); Apply(p0);
        Vector3 S = lUp.position;
        float Lu = (lFore.position - lUp.position).magnitude, Lf = (lHand.position - lFore.position).magnitude;
        Vector3 D = fore.normalized, F = Vector3.ProjectOnPlane(face, D).normalized;
        Vector3 E = S + (elbowWant - S).normalized * Lu, H = E + D * Lf;
        Quaternion want = Quaternion.LookRotation(F, D) * Quaternion.Inverse(Quaternion.LookRotation(zH, aH));
        for (int it = 0; it < 3; it++) { IK2(lUp, lFore, lHand, H, E); SetHandRot(lFore, lHand, want); }
        var p = new HumanPose(); handler.GetHumanPose(ref p);
        var outp = Clone(basePose);
        for (int i = 0; i < NM; i++) if (IsLeftArmMuscle(mn[i])) outp.muscles[i] = p.muscles[i];
        ApplyFist(outp);
        Apply(outp);   // ida e volta pelos músculos: é o que o jogo vê
        string arm = "";
        foreach (var m in new[] { "Left Shoulder Down-Up", "Left Shoulder Front-Back", "Left Arm Down-Up", "Left Arm Front-Back", "Left Arm Twist In-Out", "Left Forearm Stretch", "Left Forearm Twist In-Out", "Left Hand Down-Up", "Left Hand In-Out" })
            arm += m.Replace("Left ", "") + "=" + F3(outp.muscles[MI(m)]) + " ";
        sb.AppendLine(name + ": cotovelo alvo=" + V3(E) + " obtido=" + V3(lFore.position) + " | mao alvo=" + V3(H) + " obtida=" + V3(lHand.position)
            + " | erro rot mao=" + F3(Quaternion.Angle(want, lHand.rotation)) + "graus");
        sb.AppendLine("   musculos: " + arm);
        return outp;
    }

    // ---------------- verificação numérica ----------------
    static void Check(HumanPose armPose, string[] bases, string label)
    {
        var verts = shieldMesh.vertices;
        float worstGrip = 0, worstWrist = 0, worstStrap = 0, worstPlate = -1, worstBody = -1; string where = "";
        foreach (var bn in bases)
        {
            AnimationClip c; var d = Load(Nephilite + bn + ".fbx", out c);
            for (int k = 0; k < 8; k++)
            {
                float t = c.length * k / 8f;
                Apply(Overlay(Sample(d, t), armPose));
                Matrix4x4 sh = ShieldMatrix();
                Vector3 fist = HandWorld(fistH);
                Vector3 gripC = sh.MultiplyPoint3x4(new Vector3(gripX, BAR_Y, BAR_Z));
                worstGrip = Mathf.Max(worstGrip, (fist - gripC).magnitude);
                worstWrist = Mathf.Max(worstWrist, Vector3.Angle(lHand.TransformDirection(aH), lHand.position - lFore.position));
                // forearm segment vs strap / plate
                Vector3 e = lFore.position, w = lHand.position;
                float strapD = 9f, plateD = 9f;
                for (int i = 0; i < verts.Length; i += 1)
                {
                    Vector3 lv = verts[i]; Vector3 pw = sh.MultiplyPoint3x4(lv);
                    Vector3 q = ClosestOnSeg(e, w, pw); float dist = (pw - q).magnitude;
                    bool isStrap = lv.z < -0.035f && Mathf.Abs(lv.x - gripX) > 0.06f;
                    bool isGrip = Mathf.Abs(lv.x - gripX) <= 0.06f && lv.z < -0.035f;
                    if (isGrip) continue;
                    if (isStrap) strapD = Mathf.Min(strapD, dist); else plateD = Mathf.Min(plateD, dist);
                }
                worstStrap = Mathf.Max(worstStrap, FOREARM_R - strapD);
                worstPlate = Mathf.Max(worstPlate, FOREARM_R - plateD);
                // shield vs body capsules
                float pen = BodyPenetration(sh, verts);
                if (pen > worstBody) { worstBody = pen; where = bn + "@" + F3(t); }
            }
        }
        sb.AppendLine(label + " CHECK: erroPunho<=" + F3(worstGrip) + "m  dobraPulso<=" + F3(worstWrist) + "graus  bracoNaAlca(penetracao)=" + F3(worstStrap)
            + "m  bracoNaPlaca(penetracao)=" + F3(worstPlate) + "m  escudoNoCorpo(penetracao)=" + F3(worstBody) + "m em " + where);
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
        for (int i = 0; i < verts.Length; i += 2)
        {
            Vector3 pw = sh.MultiplyPoint3x4(verts[i]);
            foreach (var c in caps) { float pen = c.Value - (pw - ClosestOnSeg(c.Key[0], c.Key[1], pw)).magnitude; if (pen > worst) worst = pen; }
        }
        return worst;
    }

    static Matrix4x4 ShieldMatrix() { return Matrix4x4.TRS(HandWorld(pAtt), lHand.rotation * rAtt, Vector3.one); }

    // ---------------- render ----------------
    static void SetupRender(Scene scene)
    {
        var lg = new GameObject("L"); SceneManager.MoveGameObjectToScene(lg, scene); var l = lg.AddComponent<Light>(); l.type = LightType.Directional; l.intensity = 1.3f; lg.transform.rotation = Quaternion.Euler(35, 160, 0);
        var lg2 = new GameObject("L2"); SceneManager.MoveGameObjectToScene(lg2, scene); var l2 = lg2.AddComponent<Light>(); l2.type = LightType.Directional; l2.intensity = 0.6f; lg2.transform.rotation = Quaternion.Euler(20, -30, 0);
        var cg = new GameObject("C"); SceneManager.MoveGameObjectToScene(cg, scene); cam = cg.AddComponent<Camera>(); cam.scene = scene; cam.fieldOfView = 30; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(0.30f, 0.32f, 0.36f); cam.nearClipPlane = 0.02f;
        rt = new RenderTexture(420, 420, 24); cam.targetTexture = rt;
    }

    static void RenderSet(HumanPose armPose, string[] bases, string file, bool guard)
    {
        var shGo = new GameObject("shield"); SceneManager.MoveGameObjectToScene(shGo, player.scene);
        shGo.AddComponent<MeshFilter>().sharedMesh = shieldMesh; shGo.AddComponent<MeshRenderer>().sharedMaterial = shieldMat;
        Vector3[] views = { new Vector3(0f, 0.15f, 3.0f), new Vector3(-3.0f, 0.15f, 0.4f), new Vector3(-1.6f, 1.2f, -1.9f), new Vector3(1.2f, 0.5f, 2.4f) };
        int S = 420; var sheet = new Texture2D(S * views.Length, S * bases.Length, TextureFormat.RGB24, false);
        for (int r = 0; r < bases.Length; r++)
        {
            AnimationClip c; var d = Load(Nephilite + bases[r] + ".fbx", out c);
            Apply(Overlay(Sample(d, c.length * 0.3f), armPose));
            var m = ShieldMatrix(); shGo.transform.position = m.GetColumn(3); shGo.transform.rotation = m.rotation;
            Vector3 tgt = Bone(HumanBodyBones.Chest).position + Vector3.down * 0.15f;
            for (int i = 0; i < views.Length; i++)
            {
                cam.transform.position = tgt + views[i]; cam.transform.LookAt(tgt); cam.Render();
                RenderTexture.active = rt; var t = new Texture2D(S, S, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, S, S), 0, 0); t.Apply();
                sheet.SetPixels(i * S, (bases.Length - 1 - r) * S, S, S, t.GetPixels()); UnityEngine.Object.DestroyImmediate(t);
            }
        }
        RenderTexture.active = null; sheet.Apply(); System.IO.File.WriteAllBytes(file, sheet.EncodeToPNG()); UnityEngine.Object.DestroyImmediate(sheet);
        UnityEngine.Object.DestroyImmediate(shGo);
        sb.AppendLine("render: " + file);
    }

    // ---------------- gravar ----------------
    static void EnsureFolder(string path)
    {
        string[] parts = path.Split('/'); string cur = parts[0];
        for (int i = 1; i < parts.Length; i++) { string next = cur + "/" + parts[i]; if (!AssetDatabase.IsValidFolder(next)) AssetDatabase.CreateFolder(cur, parts[i]); cur = next; }
    }

    static void Save(HumanPose carry, HumanPose guard)
    {
        EnsureFolder(MeshDir); EnsureFolder(ClipDir);

        // malha
        var existing = AssetDatabase.LoadAssetAtPath<Mesh>(MeshOut);
        if (existing != null) { EditorUtility.CopySerialized(shieldMesh, existing); EditorUtility.SetDirty(existing); }
        else AssetDatabase.CreateAsset(shieldMesh, MeshOut);
        var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(MeshOut);

        // prefab: pivô no espaço do slot da mão esquerda (o prefab entra no slot com transform identidade)
        Apply(carry);
        Vector3 pw = HandWorld(pAtt); Quaternion qw = lHand.rotation * rAtt;
        Vector3 lp = slot.InverseTransformPoint(pw); Quaternion lq = Quaternion.Inverse(slot.rotation) * qw;
        var root = PrefabUtility.LoadPrefabContents(ShieldPrefabPath);
        try
        {
            var pivot = root.transform.Find("Weapon Pivot");
            sb.AppendLine("pivo antes: pos=" + V3(pivot.localPosition) + " rot=" + V3(pivot.localEulerAngles));
            pivot.localPosition = lp; pivot.localRotation = lq;
            var mf = root.GetComponentInChildren<MeshFilter>(true); mf.sharedMesh = mesh;
            var box = root.GetComponentInChildren<BoxCollider>(true); box.center = mesh.bounds.center; box.size = mesh.bounds.size;
            PrefabUtility.SaveAsPrefabAsset(root, ShieldPrefabPath);
            sb.AppendLine("pivo depois: pos=" + V3(lp) + " rot=" + V3(lq.eulerAngles));
        }
        finally { PrefabUtility.UnloadPrefabContents(root); }

        SaveClip(carry, ClipDir + "/Shield_Carry_L.anim");
        SaveClip(guard, ClipDir + "/Shield_Guard_L.anim");

        // máscara: braço e dedos esquerdos
        var mask = AssetDatabase.LoadAssetAtPath<AvatarMask>(MaskOut);
        bool isNew = mask == null; if (isNew) mask = new AvatarMask();
        for (int i = 0; i < (int)AvatarMaskBodyPart.LastBodyPart; i++) mask.SetHumanoidBodyPartActive((AvatarMaskBodyPart)i, false);
        mask.SetHumanoidBodyPartActive(AvatarMaskBodyPart.LeftArm, true); mask.SetHumanoidBodyPartActive(AvatarMaskBodyPart.LeftFingers, true);
        mask.transformCount = 0;
        if (isNew) AssetDatabase.CreateAsset(mask, MaskOut); else EditorUtility.SetDirty(mask);
        AssetDatabase.SaveAssets();
        sb.AppendLine("SALVO: " + MeshOut + ", " + ShieldPrefabPath + ", " + ClipDir + "/Shield_*_L.anim, " + MaskOut);
    }

    static void SaveClip(HumanPose p, string path)
    {
        var clip = new AnimationClip { name = System.IO.Path.GetFileNameWithoutExtension(path), frameRate = 30f };
        for (int i = 0; i < NM; i++)
        {
            var curve = new AnimationCurve(new Keyframe(0f, p.muscles[i]), new Keyframe(1f, p.muscles[i]));
            AnimationUtility.SetEditorCurve(clip, EditorCurveBinding.FloatCurve("", typeof(Animator), cn[i]), curve);
        }
        var st = AnimationUtility.GetAnimationClipSettings(clip); st.loopTime = true; st.stopTime = 1f;
        AnimationUtility.SetAnimationClipSettings(clip, st);
        var existing = AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
        if (existing != null) { EditorUtility.CopySerialized(clip, existing); AnimationUtility.SetAnimationClipSettings(existing, st); EditorUtility.SetDirty(existing); }
        else AssetDatabase.CreateAsset(clip, path);
        var saved = AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
        sb.AppendLine("clip " + path + " humano=" + saved.isHumanMotion + " loop=" + AnimationUtility.GetAnimationClipSettings(saved).loopTime);
    }
}
