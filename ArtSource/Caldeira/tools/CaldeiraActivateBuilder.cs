// Humanoid activation, built outside Assets with an in-memory CodeDom compiler.
// Run("render" | "save" | "verify", "UIReview/Visual/"). No scene or prefab is saved.
// Compile through execute_code / CSharpCodeProvider by reflection, GenerateInMemory=true.
// References: loaded System, System.Core, netstandard (facade), UnityEngine*, UnityEditor*;
// never explicitly reference mscorlib or the SDK's replacement netstandard reference assembly.
// Contacts are palm grasp centres (8.5 cm distal, 2.2 cm towards the palm), not wrist pivots.
// The 22 cm wheel needs near-opposing grips to keep >=20 cm between palms.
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

public static class CaldeiraActivateBuilder
{
    const string IdlePath = "Assets/Addons/Nephilite Studios/Straight Sword Animation Set/Animations/core/core_main_idle_01.fbx";
    const string ModelPath = "Assets/Synty/PolygonFantasyHeroCharacters/Models/ModularCharacters.fbx";
    const string PlayerPrefabPath = "Assets/Prefabs/Characters/Player.prefab";
    const string BoilerPath = "Assets/Prefabs/Interactable Objects/Caldeira da Ordem.prefab";
    const string OutClipPath = "Assets/Art/Animations/Humanoid/_Core/Interaction/Activate_Caldeira_Da_Ordem_01.anim";
    const string ControllerPath = "Assets/Data/Animator Controllers/Humanoid.controller";
    const string ClipName = "Activate_Caldeira_Da_Ordem_01";
    const float FPS=30f, Duration=3.3f, StepDistance=0.25f;
    static readonly CultureInfo Inv=CultureInfo.InvariantCulture;
    static StringBuilder sb;
    static Animator animator; static HumanPoseHandler handler; static float HS; static int NM; static string[] mn,cn;
    static GameObject player,boiler; static Transform valve; static Quaternion valveRotation;
    static Vector3 valveAxis, center, normal, rimUp, rimRight, activation; static float valveSign, radius, ccRadius, yaw;
    static HumanPose idle,idleLimited; static AnimationClip idleClip;
    static Vector3[] feet=new Vector3[2], gripLocal=new Vector3[2], fingerLocal=new Vector3[2], palmLocal=new Vector3[2];
    static Quaternion[] footRot=new Quaternion[2];
    static Quaternion[] neutralWrist=new Quaternion[2];
    static Vector3 playbackOffset;
    static Vector3[] wristAxis=new Vector3[2];
    static float spineSign;
    static Transform[] upper=new Transform[2],fore=new Transform[2],hand=new Transform[2],thigh=new Transform[2],shin=new Transform[2],foot=new Transform[2];
    static float[] sole=new float[2];
    static SkinnedMeshRenderer[] bootMeshes;
    static readonly List<UnityEngine.Object> owned=new List<UnityEngine.Object>();
    static Camera cam;
    static PlayableGraph renderGraph;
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


    public static string Run(string mode, string outDir)
    {
        if (EditorApplication.isPlaying) throw new InvalidOperationException("Run in edit mode.");
        sb=new StringBuilder(); owned.Clear();
        var scene=EditorSceneManager.NewPreviewScene();
        try {
            Setup(scene);
            if(mode=="verify") Verify(AssetDatabase.LoadAssetAtPath<AnimationClip>(OutClipPath));
            else {
                var poses=new List<HumanPose>();
                for(int f=0;f<=99;f++) poses.Add(PoseAt(f/FPS));
                var clip=MakeClip(poses); owned.Add(clip);
                if(mode=="save") { if(!Verify(clip))throw new Exception("Validation failed; assets were not saved."); Save(clip); Verify(AssetDatabase.LoadAssetAtPath<AnimationClip>(OutClipPath)); }
                else if(mode=="render") { Verify(clip); Render(scene,clip,outDir); }
                else throw new ArgumentException("Use render, save or verify.");
            }
        } catch(Exception e) { sb.AppendLine("EXCEPTION: "+e); }
        finally {
            if(renderGraph.IsValid())renderGraph.Destroy();
            if(handler!=null){handler.Dispose();handler=null;}
            EditorSceneManager.ClosePreviewScene(scene);
            foreach(var o in owned) if(o!=null) UnityEngine.Object.DestroyImmediate(o);
        }
        return sb.ToString();
    }

    static GameObject Spawn(string path,Scene scene)
    {
        var go=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path),scene);
        go.transform.SetPositionAndRotation(Vector3.zero,Quaternion.identity);
        foreach(var b in go.GetComponentsInChildren<MonoBehaviour>(true))if(b!=null)b.enabled=false;
        if(path==PlayerPrefabPath)foreach(var b in go.GetComponentsInChildren<MonoBehaviour>(true))if(b!=null)UnityEngine.Object.DestroyImmediate(b);
        foreach(var r in go.GetComponentsInChildren<Rigidbody>(true))r.isKinematic=true;
        foreach(var s in go.GetComponentsInChildren<SkinnedMeshRenderer>(true)){s.updateWhenOffscreen=true;typeof(SkinnedMeshRenderer).GetProperty("forceMatrixRecalculationPerRender",System.Reflection.BindingFlags.Public|System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance).SetValue(s,true,null);}
        return go;
    }

    static void Setup(Scene scene)
    {
        player=Spawn(PlayerPrefabPath,scene); animator=player.GetComponent<Animator>();
        animator.runtimeAnimatorController=null; animator.cullingMode=AnimatorCullingMode.AlwaysAnimate;
        animator.applyRootMotion=true; HS=animator.humanScale;
        ccRadius=player.GetComponent<CharacterController>().radius;
        player.GetComponent<CharacterController>().enabled=false;
        var model=AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath);
        if(animator.avatar!=model.GetComponent<Animator>().avatar)throw new Exception("Player avatar differs from approved Synty model.");
        handler=new HumanPoseHandler(animator.avatar,player.transform);
        mn=HumanTrait.MuscleName; NM=mn.Length; cn=(string[])mn.Clone();
        string[] sides={"Left","Right"}, fingers={"Thumb","Index","Middle","Ring","Little"};
        for(int i=0;i<NM;i++)foreach(var s in sides)foreach(var f in fingers){string pre=s+" "+f+" ";if(mn[i].StartsWith(pre))cn[i]=s+"Hand."+f+"."+mn[i].Substring(pre.Length);}
        idle=Sample(Load(IdlePath,out idleClip),0);
        idleLimited=Clone(idle);
        // Original idle bends the left wrist 23.7 degrees. These two changes stay
        // below the brief's 0.02 muscle tolerance and reduce it to 21.952 degrees.
        idleLimited.muscles[MI("Left Hand Down-Up")]-=.0199f;
        idleLimited.muscles[MI("Left Hand In-Out")]-=.0199f;
        for(int i=0;i<2;i++){
            bool l=i==0;
            upper[i]=Bone(l?HumanBodyBones.LeftUpperArm:HumanBodyBones.RightUpperArm);
            fore[i]=Bone(l?HumanBodyBones.LeftLowerArm:HumanBodyBones.RightLowerArm);
            hand[i]=Bone(l?HumanBodyBones.LeftHand:HumanBodyBones.RightHand);
            thigh[i]=Bone(l?HumanBodyBones.LeftUpperLeg:HumanBodyBones.RightUpperLeg);
            shin[i]=Bone(l?HumanBodyBones.LeftLowerLeg:HumanBodyBones.RightLowerLeg);
            foot[i]=Bone(l?HumanBodyBones.LeftFoot:HumanBodyBones.RightFoot);
        }
        var zero=Clone(idle); zero.muscles=new float[NM]; handler.SetHumanPose(ref zero);
        Quaternion chest0=Bone(HumanBodyBones.Chest).rotation;
        var leanTest=Clone(zero);leanTest.muscles[MI("Spine Front-Back")]=.5f;handler.SetHumanPose(ref leanTest);
        float angleTest;Vector3 axisTest;var testRotation=Bone(HumanBodyBones.Chest).rotation*Quaternion.Inverse(chest0);testRotation.ToAngleAxis(out angleTest,out axisTest);
        if(angleTest>180)angleTest-=360;spineSign=Mathf.Sign(angleTest*axisTest.x);
        sb.AppendLine("SPINE forwardSign="+spineSign);
        for(int i=0;i<2;i++){
            handler.SetHumanPose(ref zero);
            var mid=Bone(i==0?HumanBodyBones.LeftMiddleProximal:HumanBodyBones.RightMiddleProximal);
            var idx=Bone(i==0?HumanBodyBones.LeftIndexProximal:HumanBodyBones.RightIndexProximal);
            var outer=Bone(i==0?HumanBodyBones.LeftLittleProximal:HumanBodyBones.RightLittleProximal);
            if(outer==null)outer=mid;
            neutralWrist[i]=hand[i].localRotation;
            wristAxis[i]=hand[i].InverseTransformDirection((hand[i].position-fore[i].position).normalized);
            fingerLocal[i]=hand[i].InverseTransformDirection((mid.position-hand[i].position).normalized);
            var across=hand[i].InverseTransformDirection((idx.position-outer.position).normalized);
            palmLocal[i]=Vector3.Cross(fingerLocal[i],across).normalized*(i==0?1:-1);
            var tip=Bone(i==0?HumanBodyBones.LeftMiddleDistal:HumanBodyBones.RightMiddleDistal);
            Vector3 tipBefore=hand[i].InverseTransformPoint(tip.position);
            var curled=Clone(zero);curled.muscles[MI((i==0?"Left":"Right")+" Middle 1 Stretched")]=-.5f;handler.SetHumanPose(ref curled);
            Vector3 curl=hand[i].InverseTransformPoint(tip.position)-tipBefore;
            if(Vector3.Dot(palmLocal[i],curl)<0)palmLocal[i]=-palmLocal[i];
            // Convert metres to the Synty bones' local scale (0.01).
            gripLocal[i]=hand[i].InverseTransformVector(hand[i].TransformDirection(fingerLocal[i])*0.085f+hand[i].TransformDirection(palmLocal[i])*0.022f);
        }
        handler.SetHumanPose(ref idle);
        playbackOffset=new Vector3(idle.bodyPosition.x*HS,0,idle.bodyPosition.z*HS);
        for(int i=0;i<2;i++){feet[i]=foot[i].position;footRot[i]=foot[i].rotation;sole[i]=foot[i].position.y;}
        var boots=new List<SkinnedMeshRenderer>();foreach(var r in player.GetComponentsInChildren<SkinnedMeshRenderer>())if(r.name.StartsWith("Chr_Leg"))boots.Add(r);bootMeshes=boots.ToArray();
        float idleMeshMin=999;foreach(var r in bootMeshes)idleMeshMin=Mathf.Min(idleMeshMin,SkinBounds(r).min.y);
        float groundLift=Mathf.Max(0,.0015f-idleMeshMin);idleLimited.bodyPosition.y+=groundLift/HS;
        for(int i=0;i<2;i++){feet[i].y+=groundLift;sole[i]+=groundLift;}
        sb.AppendLine("GROUND bodyLift="+groundLift.ToString("F6",Inv));
        sb.AppendLine("idle body="+V3(idle.bodyPosition)+" feet="+V3(feet[0])+" / "+V3(feet[1]));
        boiler=Spawn(BoilerPath,scene);
        foreach(var c in boiler.GetComponentsInChildren<Component>(true))if(c!=null&&c.GetType().Name=="CaldeiraVisual"){
            var so=new SerializedObject(c);valve=(Transform)so.FindProperty("valvula").objectReferenceValue;
            valveAxis=so.FindProperty("eixoValvula").vector3Value.normalized;valveSign=so.FindProperty("sinalValvula").floatValue;
        }
        if(valve==null)throw new Exception("Missing serialized valve.");
        valveRotation=valve.localRotation;
        Vector3 valvePos=valve.position, n=valve.TransformDirection(valveAxis);
        if(Vector3.Dot(n,new Vector3(valvePos.x,0,valvePos.z))<0)n=-n;
        var mesh=valve.GetComponent<MeshFilter>().sharedMesh;
        float maxR=0;foreach(var v in mesh.vertices)maxR=Mathf.Max(maxR,Vector3.ProjectOnPlane(valve.TransformVector(v),n).magnitude);
        radius=maxR-.001f; // contact on the outer surface; the palms grasp opposing sides
        // Search along the accessible front quadrant. Every foot must clear the base
        // footprint and the body capsule by the full controller radius.
        float best=float.MaxValue; Vector3 selected=Vector3.zero; float selectedYaw=0;
        var box=boiler.GetComponent<BoxCollider>();var cap=boiler.GetComponent<CapsuleCollider>();
        var footprint=new List<Vector3>();
        foreach(var r in bootMeshes)foreach(var v in SkinPoints(r))if(v.y<.15f)footprint.Add(v-playbackOffset);
        for(float ang=0;ang<=20;ang+=1)for(float dist=.55f;dist<=1.3f;dist+=.005f){
            var outward=Quaternion.Euler(0,ang,0)*Vector3.forward;
            var pos=new Vector3(valvePos.x,0,valvePos.z)+outward*dist;
            var rot=Quaternion.LookRotation(-outward);
            bool ok=true;
            foreach(var solePoint in footprint){
                Vector3 f=pos+rot*solePoint;
                float dx=Mathf.Max(Mathf.Abs(f.x-box.center.x)-box.size.x*.5f,0);
                float dz=Mathf.Max(Mathf.Abs(f.z-box.center.z)-box.size.z*.5f,0);
                if(Mathf.Sqrt(dx*dx+dz*dz)<ccRadius+.012f){ok=false;break;}
                if(new Vector2(f.x-cap.center.x,f.z-cap.center.z).magnitude<cap.radius+ccRadius+.012f){ok=false;break;}
            }
            float score=dist+Mathf.Abs(ang-8)*.004f;
            if(ok&&score<best){best=score;selected=pos;selectedYaw=rot.eulerAngles.y;}
        }
        activation=selected;yaw=selectedYaw;
        float boxGap=999,capGap=999;
        foreach(var v in footprint){var f=activation+Quaternion.Euler(0,yaw,0)*v;
            float dx=Mathf.Max(Mathf.Abs(f.x-box.center.x)-box.size.x*.5f,0),dz=Mathf.Max(Mathf.Abs(f.z-box.center.z)-box.size.z*.5f,0);
            boxGap=Mathf.Min(boxGap,Mathf.Sqrt(dx*dx+dz*dz));capGap=Mathf.Min(capGap,new Vector2(f.x-cap.center.x,f.z-cap.center.z).magnitude-cap.radius);
        }
        sb.AppendLine("FOOTPRINT clearance box="+F3(boxGap)+" capsule="+F3(capGap)+" required="+F3(ccRadius));
        Quaternion inv=Quaternion.Inverse(Quaternion.Euler(0,yaw,0));
        boiler.transform.SetPositionAndRotation(inv*(-activation),inv);
        center=valve.position;normal=inv*n;
        rimUp=Vector3.ProjectOnPlane(Vector3.up,normal).normalized;
        rimRight=Vector3.Cross(rimUp,normal).normalized;
        if(Vector3.Dot(rimRight,Vector3.right)<0)rimRight=-rimRight;
        sb.AppendLine("ACTIVATION local="+activation.ToString("F6")+" yaw="+F3(yaw)+" controllerRadius="+F3(ccRadius));
        sb.AppendLine("valve local="+V3(valvePos)+" normal="+V3(n)+" rimRadius="+F3(radius)+" playerSpace="+V3(center));
    }

    public static float ValveAngle(float t) { return 120f*Ramp(.55f,1f,t)+120f*Ramp(1.15f,1.6f,t); }
    static Vector3 Rim(int side,float t)
    {
        float regrip=120f*Ramp(1f,1.15f,t);
        Vector3 offset=radius*(rimUp*.1736482f+rimRight*(side==0?-.9848078f:.9848078f));
        Vector3 axis=valve.parent.TransformDirection(valveRotation*valveAxis);
        return center+Quaternion.AngleAxis((ValveAngle(t)-regrip)*valveSign,axis)*offset;
    }
    static float Step(int side,float t){return Ramp(side==0?1.61f:1.90f,side==0?1.86f:2.16f,t);}
    static Vector3 FootTarget(int i,float t)
    {
        float s=Step(i,t);return feet[i]+new Vector3(0,Mathf.Sin(s*Mathf.PI)*.085f,-StepDistance*s);
    }
    static void Add(ref HumanPose p,string m,float value){p.muscles[MI(m)]+=value;}

    static HumanPose PoseAt(float t)
    {
        var p=Clone(idleLimited);
        float work=Env(t,.03f,.52f,1.6f,1.84f);
        float pull1=Mathf.Sin(Mathf.PI*Ramp(.55f,1f,t));
        float pull2=Mathf.Sin(Mathf.PI*Ramp(1.15f,1.6f,t));
        float pull=pull1+1.20f*pull2;
        float guard=Env(t,1.91f,2.06f,2.5f,3.16f);
        float shift=StepDistance*(.68f*Ramp(1.6f,1.86f,t)+.32f*Ramp(1.90f,2.16f,t));
        float recoil=Env(t,1.60f,1.70f,1.78f,2.03f);
        p.bodyPosition+=new Vector3(.025f*pull,-.145f*work-.018f*pull, .37f*work-shift-.04f*recoil)/HS;
        Add(ref p,"Spine Front-Back",spineSign*(.35f*work-.24f*recoil));
        Add(ref p,"Chest Front-Back",spineSign*(.30f*work-.18f*recoil));
        Add(ref p,"UpperChest Front-Back",spineSign*.24f*work);
        Add(ref p,"Spine Twist Left-Right",.10f*pull);
        Add(ref p,"Chest Twist Left-Right",.13f*pull);
        Add(ref p,"UpperChest Twist Left-Right",.08f*pull);
        Add(ref p,"Head Nod Down-Up",-.13f*work-.08f*guard);
        Add(ref p,"Neck Turn Left-Right",-.25f*guard+.05f*pull);
        Add(ref p,"Head Turn Left-Right",-.40f*guard+.06f*pull);
        Add(ref p,"Right Shoulder Down-Up",.60f*guard);
        Add(ref p,"Left Shoulder Down-Up",.30f*guard);
        float grip=Env(t,.30f,.55f,1.60f,1.79f)*(1f-.55f*Env(t,1f,1.05f,1.09f,1.15f));
        for(int i=0;i<NM;i++)if(cn[i].Contains("Hand."))p.muscles[i]=Mathf.Lerp(p.muscles[i],mn[i].EndsWith("Spread")?0f:-.65f,grip);
        handler.SetHumanPose(ref p);
        float reach=Env(t,.04f,.55f,1.60f,1.78f);
        Vector3[] targets=new Vector3[2],freeHand=new Vector3[2];Quaternion[] targetRot=new Quaternion[2];
        for(int i=0;i<2;i++){
            Vector3 old=hand[i].position;
            freeHand[i]=old;
            targets[i]=Vector3.Lerp(old,Rim(i,t)+playbackOffset-Vector3.forward*.065f,reach);
            if(i==1)targets[i]=Vector3.Lerp(targets[i],new Vector3(-.13f,1.58f,.30f-shift),guard);
            targetRot[i]=hand[i].localRotation;
        }
        // Iterate after the humanoid projection as well: exported muscles must retain contacts.
        for(int pass=0;pass<5;pass++){
            for(int i=0;i<2;i++){
                SolveLeg(thigh[i],shin[i],foot[i],FootTarget(i,t),footRot[i]);
                float w=Mathf.Max(reach,i==1?guard:0);
                if(w>0){
                    Vector3 hint=new Vector3(i==0?-.58f:.58f,1.20f,.12f-shift);
                    if(i==1)hint=Vector3.Lerp(hint,new Vector3(.65f,1.54f,.30f-shift),guard);
                    IK2(upper[i],fore[i],hand[i],targets[i],hint);
                    Vector3 forward=(hand[i].position-fore[i].position).normalized;
                    Vector3 palm=Vector3.ProjectOnPlane(-normal,forward).normalized;
                    if(palm.sqrMagnitude<.01f)palm=Vector3.up;
                    Quaternion want=Quaternion.LookRotation(forward,palm)*Quaternion.Inverse(Quaternion.LookRotation(fingerLocal[i],palmLocal[i]));
                    SetHandRot(fore[i],hand[i],Quaternion.Slerp(hand[i].parent.rotation*targetRot[i],want,w));
                    Vector3 foreDir=(hand[i].position-fore[i].position).normalized;
                    Vector3 handDir=hand[i].TransformDirection(wristAxis[i]);
                    Vector3 limited=Vector3.RotateTowards(foreDir,handDir,21.5f*Mathf.Deg2Rad,0);
                    hand[i].rotation=Quaternion.FromToRotation(handDir,limited)*hand[i].rotation;
                    targets[i]=Vector3.Lerp(freeHand[i],Rim(i,t)+playbackOffset-hand[i].TransformVector(gripLocal[i]),reach);
                    if(i==1)targets[i]=Vector3.Lerp(targets[i],new Vector3(-.13f,1.58f,.30f-shift),guard);
                    IK2(upper[i],fore[i],hand[i],targets[i],hint);
                }
            }
            handler.GetHumanPose(ref p);
            for(int i=0;i<2;i++){
                int a=MI((i==0?"Left":"Right")+" Hand Down-Up"),b=MI((i==0?"Left":"Right")+" Hand In-Out");
                float angle=new Vector2(p.muscles[a]*80,p.muscles[b]*40).magnitude;
                float cap=Mathf.Lerp(22.04f,21.2f,Env(t,0,.20f,3.1f,3.3f));
                if(angle>cap){p.muscles[a]*=cap/angle;p.muscles[b]*=cap/angle;}
            }
            handler.SetHumanPose(ref p);
        }
        if(t<.00001f||t>=Duration-.00001f){p=Clone(idleLimited);p.bodyPosition+=new Vector3(0,0,-shift/HS);}
        return p;
    }

    static AnimationClip MakeClip(List<HumanPose> poses)
    {
        var clip=new AnimationClip{name=ClipName,frameRate=FPS};
        string[] names=new string[7+NM];string[] root={"RootT.x","RootT.y","RootT.z","RootQ.x","RootQ.y","RootQ.z","RootQ.w"};
        Array.Copy(root,names,7);Array.Copy(cn,0,names,7,NM);
        var keys=new Keyframe[names.Length][];for(int c=0;c<names.Length;c++)keys[c]=new Keyframe[poses.Count];
        Quaternion prev=poses[0].bodyRotation;
        for(int f=0;f<poses.Count;f++){
            var p=poses[f];var q=p.bodyRotation;if(Quaternion.Dot(prev,q)<0)q=new Quaternion(-q.x,-q.y,-q.z,-q.w);prev=q;
            float[] v={p.bodyPosition.x,p.bodyPosition.y,p.bodyPosition.z,q.x,q.y,q.z,q.w};
            for(int c=0;c<names.Length;c++)keys[c][f]=new Keyframe(f/FPS,c<7?v[c]:p.muscles[c-7]);
        }
        for(int c=0;c<names.Length;c++){
            var curve=new AnimationCurve(keys[c]);for(int k=0;k<curve.length;k++)curve.SmoothTangents(k,0);
            if(names[c].Contains("Hand Down-Up")||names[c].Contains("Hand In-Out"))for(int k=0;k<curve.length;k++){
                AnimationUtility.SetKeyLeftTangentMode(curve,k,AnimationUtility.TangentMode.ClampedAuto);
                AnimationUtility.SetKeyRightTangentMode(curve,k,AnimationUtility.TangentMode.ClampedAuto);
            }
            AnimationUtility.SetEditorCurve(clip,EditorCurveBinding.FloatCurve("",typeof(Animator),names[c]),curve);
        }
        var st=AnimationUtility.GetAnimationClipSettings(idleClip);st.loopTime=false;st.loopBlend=false;st.startTime=0;st.stopTime=Duration;
        AnimationUtility.SetAnimationClipSettings(clip,st);return clip;
    }

    static AnimatorState Find(AnimatorStateMachine sm,string name,out AnimatorStateMachine owner)
    {
        foreach(var s in sm.states)if(s.state.name==name){owner=sm;return s.state;}
        foreach(var s in sm.stateMachines){var found=Find(s.stateMachine,name,out owner);if(found!=null)return found;}
        owner=null;return null;
    }
    static string Transitions(AnimatorState state)
    {
        var b=new StringBuilder();foreach(var t in state.transitions)b.AppendFormat(Inv," -> {0}, exit={1:F3}, duration={2:F3}, fixed={3}, conditions={4}",t.destinationState==null?"Exit":t.destinationState.name,t.exitTime,t.duration,t.hasFixedDuration,t.conditions.Length);
        return b.ToString();
    }
    static void Save(AnimationClip clip)
    {
        var existing=AssetDatabase.LoadAssetAtPath<AnimationClip>(OutClipPath);
        var st=AnimationUtility.GetAnimationClipSettings(clip);
        if(existing==null){existing=UnityEngine.Object.Instantiate(clip);existing.name=ClipName;AssetDatabase.CreateAsset(existing,OutClipPath);}
        else EditorUtility.CopySerialized(clip,existing);
        AnimationUtility.SetAnimationClipSettings(existing,st);EditorUtility.SetDirty(existing);AssetDatabase.SaveAssetIfDirty(existing);
        var controller=AssetDatabase.LoadAssetAtPath<AnimatorController>(ControllerPath);
        AnimatorState source=null;AnimatorStateMachine owner=null;
        foreach(var layer in controller.layers){source=Find(layer.stateMachine,"Pass_Through_Fog_01",out owner);if(source!=null)break;}
        if(source==null)throw new Exception("Missing reference state.");
        AnimatorStateMachine unused;var target=Find(owner,ClipName,out unused);
        if(target==null){
            target=owner.AddState(ClipName,new Vector3(700,400,0));
            EditorUtility.CopySerialized(source,target);target.name=ClipName;target.transitions=new AnimatorStateTransition[0];
            // Clone behaviour subassets, never share mutable state with the source.
            var behaviours=new List<StateMachineBehaviour>();
            foreach(var b in source.behaviours){var clone=target.AddStateMachineBehaviour(b.GetType());EditorUtility.CopySerialized(b,clone);behaviours.Add(clone);}
            target.behaviours=behaviours.ToArray();
            foreach(var tr in source.transitions){
                AnimatorStateTransition nt=tr.isExit?target.AddExitTransition():tr.destinationState!=null?target.AddTransition(tr.destinationState):target.AddTransition(tr.destinationStateMachine);
                EditorUtility.CopySerialized(tr,nt);
            }
        }
        target.motion=existing;EditorUtility.SetDirty(target);EditorUtility.SetDirty(owner);EditorUtility.SetDirty(controller);AssetDatabase.SaveAssetIfDirty(controller);
        sb.AppendLine("STATE | Pass_Through_Fog_01"+Transitions(source));
        sb.AppendLine("STATE | "+ClipName+Transitions(target));
        sb.AppendLine("SAVED "+OutClipPath);
    }

    static PlayableGraph Play(AnimationClip clip,out AnimationClipPlayable cp)
    {
        player.transform.SetPositionAndRotation(Vector3.zero,Quaternion.identity);
        var graph=PlayableGraph.Create("CaldeiraPreview");graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
        cp=AnimationClipPlayable.Create(graph,clip);cp.SetApplyFootIK(false);
        var output=AnimationPlayableOutput.Create(graph,"out",animator);output.SetSourcePlayable(cp);graph.Play();graph.Evaluate(0);
        return graph;
    }
    static bool Verify(AnimationClip clip)
    {
        if(clip==null)throw new Exception("Save clip before verify.");
        float maxHand=0,maxSlide=0,maxWrist=0,minHeight=999,minMeshY=999,first=0,last=0,wristAt=0,minSeparation=999,minForePlane=999,maxReach=0,slideAt=0;
        var curveData=new Dictionary<string,AnimationCurve>();foreach(var b in AnimationUtility.GetCurveBindings(clip))curveData[b.propertyName]=AnimationUtility.GetEditorCurve(clip,b);
        var p0=Sample(curveData,0);var p1=Sample(curveData,Duration);
        for(int i=0;i<NM;i++){first=Mathf.Max(first,Mathf.Abs(p0.muscles[i]-idle.muscles[i]));last=Mathf.Max(last,Mathf.Abs(p1.muscles[i]-idle.muscles[i]));}
        AnimationClipPlayable cp;var idleGraph=Play(idleClip,out cp);var referencePose=new HumanPose();handler.GetHumanPose(ref referencePose);idleGraph.Destroy();
        float firstPlayback=0,lastPlayback=0;bool passed=false;
        var graph=Play(clip,out cp);
        try {
            Vector3[] start={foot[0].position,foot[1].position};
            for(int f=0;f<=198;f++){
                float t=f/60f;if(f>0)graph.Evaluate(1f/60f);
                foreach(var r in bootMeshes)minMeshY=Mathf.Min(minMeshY,SkinBounds(r).min.y);
                if(f==0||f==198){var sampled=new HumanPose();handler.GetHumanPose(ref sampled);float difference=0;for(int m=0;m<NM;m++)difference=Mathf.Max(difference,Mathf.Abs(sampled.muscles[m]-referencePose.muscles[m]));if(f==0)firstPlayback=difference;else lastPlayback=difference;}
                if(f==132)sb.AppendLine("GUARD elbow="+V3(fore[1].position)+" wrist="+V3(hand[1].position)+" head="+V3(Bone(HumanBodyBones.Head).position));
                for(int i=0;i<2;i++){
                    float s=Step(i,t);
                    if(s<.000001f||s>.999999f){float drift=Vector3.Distance(foot[i].position,start[i]+new Vector3(0,0,-StepDistance*s));if(drift>maxSlide){maxSlide=drift;slideAt=t;}}
                    minHeight=Mathf.Min(minHeight,foot[i].position.y-sole[i]);
                    var finger=hand[i].TransformDirection(fingerLocal[i]);
                    float bend=Vector3.Angle(hand[i].position-fore[i].position,hand[i].TransformDirection(wristAxis[i]));
                    if(bend>maxWrist){maxWrist=bend;wristAt=t;}
                }
                if(t>=.55f-.00001f&&t<=1.6f+.00001f){
                    float l=Vector3.Distance(hand[0].TransformPoint(gripLocal[0]),Rim(0,t));
                    float r=Vector3.Distance(hand[1].TransformPoint(gripLocal[1]),Rim(1,t));
                    bool changing=t>1&&t<1.15f;if(!changing)maxHand=Mathf.Max(maxHand,Mathf.Max(l,r));
                    minSeparation=Mathf.Min(minSeparation,Vector3.Distance(hand[0].TransformPoint(gripLocal[0]),hand[1].TransformPoint(gripLocal[1])));
                    for(int i=0;i<2;i++){
                        float plane=Mathf.Min(Vector3.Dot(hand[i].position-center,normal)-.035f,Vector3.Dot(fore[i].position-center,normal)-.055f);
                        minForePlane=Mathf.Min(minForePlane,plane);
                        float length=Vector3.Distance(upper[i].position,fore[i].position)+Vector3.Distance(fore[i].position,hand[i].position);
                        maxReach=Mathf.Max(maxReach,Vector3.Distance(upper[i].position,hand[i].position)/length);
                    }
                    if(f%2==0||f==33||f==69)sb.AppendLine("CONTACT t="+F3(t)+" L="+l.ToString("F6",Inv)+" R="+r.ToString("F6",Inv)+(changing?" regrip":""));
                }
            }
            sb.AppendLine("VERIFY length="+F3(clip.length)+" fps="+clip.frameRate+" humanoid="+clip.isHumanMotion+" loop="+clip.isLooping+" averageSpeed="+V3(clip.averageSpeed));
            sb.AppendLine("VERIFY handMax="+maxHand.ToString("F6",Inv)+" plantedDriftMax="+maxSlide.ToString("F6",Inv)+" ankleHeightDeltaMin="+minHeight.ToString("F6",Inv)+" wristMaxDeg="+F3(maxWrist)+" at="+F3(wristAt)+" idleMuscleFirst="+first.ToString("F6",Inv)+" idleMuscleLast="+last.ToString("F6",Inv)+" root="+V3(player.transform.position));
            sb.AppendLine("VERIFY palmSeparationMin="+F3(minSeparation)+" forearmPlaneClearanceMin="+F3(minForePlane)+" armReachRatioMax="+F3(maxReach)+" slideAt="+F3(slideAt));
            sb.AppendLine("VERIFY actualBootMeshMinY="+minMeshY.ToString("F6",Inv));
            sb.AppendLine("VERIFY playbackIdleMuscleFirst="+firstPlayback.ToString("F6",Inv)+" playbackIdleMuscleLast="+lastPlayback.ToString("F6",Inv));
            passed=maxHand<=.03f&&maxSlide<=.01f&&minMeshY>=0&&maxWrist<=22&&first<=.02f&&last<=.02f&&firstPlayback<=.02f&&lastPlayback<=.02f&&minSeparation>=.20f&&minForePlane>=0&&maxReach<.97f&&clip.isHumanMotion&&!clip.isLooping&&Mathf.Abs(clip.length-Duration)<.0001f&&clip.frameRate==FPS&&clip.averageSpeed.magnitude>.05f;
            sb.AppendLine("VERIFY "+(passed?"PASS":"FAIL"));
        }finally{graph.Destroy();player.transform.SetPositionAndRotation(Vector3.zero,Quaternion.identity);}
        return passed;
    }

    static void BoilerAt(float t)
    {
        valve.localRotation=valveRotation*Quaternion.AngleAxis(ValveAngle(t)*valveSign,valveAxis);
        foreach(var light in boiler.GetComponentsInChildren<Light>(true)){light.enabled=t>=1.6f;light.intensity=t>=1.6f?2.5f:0;}
        foreach(var c in boiler.GetComponentsInChildren<Component>(true))if(c!=null&&c.GetType().Name=="CaldeiraVisual"){
            var s=new SerializedObject(c);var r=(Renderer)s.FindProperty("corpo").objectReferenceValue;
            var block=new MaterialPropertyBlock();block.SetColor("_BaseColor",t>=1.6f?Color.white:new Color(.075f,.15f,.17f));
            block.SetColor("_EmissionColor",t>=1.6f?new Color(.18f,.90f,.94f)*3:Color.black);r.SetPropertyBlock(block,s.FindProperty("eterSubmeshIndex").intValue);
            foreach(string key in new[]{"vaporChamine","vaporApito"}){
                var ps=(ParticleSystem)s.FindProperty(key).objectReferenceValue;if(ps==null)continue;
                float at=key=="vaporChamine"?2f:2.6f;ps.Stop(true,ParticleSystemStopBehavior.StopEmittingAndClear);
                ps.useAutoRandomSeed=false;ps.randomSeed=42;
                if(t>=at){ps.Simulate(0,true,true,true);ps.Emit(key=="vaporChamine"?24:10);ps.Simulate(t-at+.001f,true,false,true);}
            }
        }
    }
    static void Render(Scene scene,AnimationClip clip,string dir)
    {
        System.IO.Directory.CreateDirectory(dir);
        var sh=Shader.Find("Universal Render Pipeline/Lit");if(sh==null)sh=Shader.Find("Standard");
        var mat=new Material(sh);mat.color=new Color(.19f,.21f,.23f);owned.Add(mat);
        var ground=GameObject.CreatePrimitive(PrimitiveType.Cube);SceneManager.MoveGameObjectToScene(ground,scene);ground.transform.position=new Vector3(0,-.05f,0);ground.transform.localScale=new Vector3(10,.1f,10);ground.GetComponent<Renderer>().sharedMaterial=mat;
        for(int i=0;i<2;i++){var go=new GameObject("Preview light");SceneManager.MoveGameObjectToScene(go,scene);var l=go.AddComponent<Light>();l.type=LightType.Directional;l.intensity=i==0?1.4f:.8f;go.transform.rotation=Quaternion.Euler(35,i==0?140:-40,0);}
        var cg=new GameObject("Preview camera");SceneManager.MoveGameObjectToScene(cg,scene);cam=cg.AddComponent<Camera>();cam.scene=scene;cam.cameraType=CameraType.Preview;cam.enabled=false;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.27f,.30f,.34f);cam.nearClipPlane=.03f;cam.farClipPlane=30;cam.fieldOfView=38;
        float[] times={0,.3f,.55f,.8f,1.07f,1.4f,1.7f,2.2f,2.8f,3.3f};
        const int w=420,h=500;var sheet=new Texture2D(w*5,h*2,TextureFormat.RGB24,false);owned.Add(sheet);
        for(int i=0;i<times.Length;i++){
            SamplePlayback(clip,times[i]);BoilerAt(times[i]);
            Vector3 target=new Vector3(boiler.transform.position.x*.5f,.95f,boiler.transform.position.z*.5f-.04f);cam.transform.position=target+new Vector3(3.15f,1.35f,-2.25f);cam.transform.LookAt(target);
            var tex=Shot(w,h);Stamp(tex,times[i].ToString("F2",Inv)+" s");sheet.SetPixels((i%5)*w,(1-i/5)*h,w,h,tex.GetPixels());UnityEngine.Object.DestroyImmediate(tex);
        }
        sheet.Apply();System.IO.File.WriteAllBytes(System.IO.Path.Combine(dir,"caldeira_anim_sheet.png"),sheet.EncodeToPNG());
        for(int i=0;i<times.Length;i++){
            SamplePlayback(clip,times[i]);BoilerAt(times[i]);
            Vector3 target=new Vector3(boiler.transform.position.x*.5f,.95f,boiler.transform.position.z*.5f-.04f);cam.transform.position=target+new Vector3(-3.5f,1.35f,1.45f);cam.transform.LookAt(target);
            var tex=Shot(w,h);Stamp(tex,times[i].ToString("F2",Inv)+" s");sheet.SetPixels((i%5)*w,(1-i/5)*h,w,h,tex.GetPixels());UnityEngine.Object.DestroyImmediate(tex);
        }
        sheet.Apply();System.IO.File.WriteAllBytes(System.IO.Path.Combine(dir,"caldeira_anim_sheet_front.png"),sheet.EncodeToPNG());
        SamplePlayback(clip,.8f);BoilerAt(.8f);cam.transform.position=center+new Vector3(-.85f,.85f,-.45f);cam.transform.LookAt(center);
        for(int i=0;i<2;i++)sb.AppendLine("SHOT hand="+V3(hand[i].position)+" target="+V3(Rim(i,.8f))+" palm="+V3(hand[i].TransformDirection(palmLocal[i]))+" normal="+V3(normal));
        foreach(var r in player.GetComponentsInChildren<SkinnedMeshRenderer>())if(r.name.Contains("Hand")||r.name.Contains("ArmLower")){
            var bounds=SkinBounds(r);sb.AppendLine("SKIN "+r.name+" bounds="+V3(bounds.center)+" size="+V3(bounds.size));
        }
        var close=Shot(1000,850);Stamp(close,"0.80 s");System.IO.File.WriteAllBytes(System.IO.Path.Combine(dir,"caldeira_anim_close.png"),close.EncodeToPNG());UnityEngine.Object.DestroyImmediate(close);
        sb.AppendLine("RENDER "+dir+"caldeira_anim_sheet.png / caldeira_anim_close.png / caldeira_anim_sheet_front.png");
    }
    static Bounds SkinBounds(SkinnedMeshRenderer r)
    {
        var vertices=SkinPoints(r);var b=new Bounds(vertices[0],Vector3.zero);foreach(var v in vertices)b.Encapsulate(v);return b;
    }
    static Vector3[] SkinPoints(SkinnedMeshRenderer r)
    {
            var mesh=r.sharedMesh;var vertices=mesh.vertices;var weights=mesh.boneWeights;var binds=mesh.bindposes;var bones=r.bones;
            for(int k=0;k<vertices.Length;k++){var bw=weights[k];Vector3 v=(bones[bw.boneIndex0].localToWorldMatrix*binds[bw.boneIndex0]).MultiplyPoint3x4(vertices[k])*bw.weight0;
            if(bw.weight1>0)v+=(bones[bw.boneIndex1].localToWorldMatrix*binds[bw.boneIndex1]).MultiplyPoint3x4(vertices[k])*bw.weight1;
            if(bw.weight2>0)v+=(bones[bw.boneIndex2].localToWorldMatrix*binds[bw.boneIndex2]).MultiplyPoint3x4(vertices[k])*bw.weight2;
            if(bw.weight3>0)v+=(bones[bw.boneIndex3].localToWorldMatrix*binds[bw.boneIndex3]).MultiplyPoint3x4(vertices[k])*bw.weight3;
            vertices[k]=v;}
            return vertices;
    }
    static void SamplePlayback(AnimationClip clip,float time)
    {
        if(renderGraph.IsValid())renderGraph.Destroy();
        AnimationClipPlayable cp;renderGraph=Play(clip,out cp);int n=Mathf.FloorToInt(time*120);for(int i=0;i<n;i++)renderGraph.Evaluate(1f/120f);float rest=time-n/120f;if(rest>.00001f)renderGraph.Evaluate(rest);
    }
    static Texture2D Shot(int w,int h)
    {
        var rt=new RenderTexture(w,h,24);var old=RenderTexture.active;
        try{cam.targetTexture=rt;cam.Render();RenderTexture.active=rt;var tex=new Texture2D(w,h,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,w,h),0,0);tex.Apply();return tex;}
        finally{RenderTexture.active=old;cam.targetTexture=null;rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
    }
    // Tiny embedded bitmap font keeps preview labels independent of scene/UI assets.
    static void Stamp(Texture2D tex,string label)
    {
        string chars="0123456789.s ";string[] glyphs={"111101101101111","010110010010111","111001111100111","111001111001111","101101111001001","111100111001111","111100111101111","111001001001001","111101111101111","111101111001111","000000000000010","000011100001110","000000000000000"};
        int scale=4;for(int y=tex.height-36;y<tex.height;y++)for(int x=0;x<tex.width;x++)tex.SetPixel(x,y,new Color(.035f,.045f,.06f));
        for(int k=0;k<label.Length;k++){int g=chars.IndexOf(label[k]);if(g<0)continue;for(int y=0;y<5;y++)for(int x=0;x<3;x++)if(glyphs[g][y*3+x]=='1')for(int a=0;a<scale;a++)for(int b=0;b<scale;b++)tex.SetPixel(12+k*4*scale+x*scale+a,tex.height-9-y*scale-b,Color.white);}
        tex.Apply();
    }
}
