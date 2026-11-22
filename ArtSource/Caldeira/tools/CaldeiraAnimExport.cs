// Outside Assets: compile in memory through execute_code, like CaldeiraActivateBuilder.
// CaldeiraAnimExport.Run("bake" | "import" | "validate"). No Play Mode or scene saves.
using System;
using System.Linq;
using System.IO;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;
using UnityEngine.Animations;
using UnityEngine.Playables;

public static class CaldeiraAnimExport
{
    const string Name="Activate_Caldeira_Da_Ordem_01";
    const string Folder="Assets/Art/Animations/Humanoid/_Core/Interaction/";
    const string Model="Assets/Synty/PolygonFantasyHeroCharacters/Models/ModularCharacters.fbx";
    const string Player="Assets/Prefabs/Characters/Player.prefab";
    const string Boiler="Assets/Prefabs/Interactable Objects/Caldeira da Ordem.prefab";
    const string Json="ArtSource/Caldeira/anim/caldeira_activate_bake.json";
    [Serializable] public class Node { public string name,parent; public float[] matrix; }
    [Serializable] public class MeshInfo { public string name,mesh; public bool active; public string[] textures; public float[] matrix; }
    [Serializable] public class Frame { public int frame; public float[] root; public Node[] bones; public float[] muscles; public float[] bodyPosition,bodyRotation; }
    [Serializable] public class Bake { public int fps=30; public string source=Folder+Name+".anim"; public Node[] rest; public MeshInfo[] meshes; public Frame[] frames; public Node[] boiler; public float[] valveAxis; public float valveSign; public string valveName; public string[] muscleNames; }
    static float[] M(Matrix4x4 m) { var r=new float[16]; for(int i=0;i<16;i++)r[i]=m[i/4,i%4]; return r; }
    static float[] V(Vector3 p) {return new[]{p.x,p.y,p.z};}
    static Node N(Transform t) {return new Node{name=t.name,parent=t.parent==null?"":t.parent.name,matrix=M(t.localToWorldMatrix)};}
    static GameObject Spawn(string path,Scene scene) {
        var go=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path),scene);
        go.transform.SetPositionAndRotation(Vector3.zero,Quaternion.identity);
        foreach(var b in go.GetComponentsInChildren<MonoBehaviour>(true))if(b!=null)b.enabled=false;
        foreach(var b in go.GetComponentsInChildren<MonoBehaviour>(true))if(b!=null)UnityEngine.Object.DestroyImmediate(b);
        foreach(var c in go.GetComponentsInChildren<Collider>(true))c.enabled=false;
        foreach(var r in go.GetComponentsInChildren<Rigidbody>(true))r.isKinematic=true;
        return go;
    }
    static Frame[] Sample(GameObject go,AnimationClip clip) {
        var a=go.GetComponent<Animator>(); a.runtimeAnimatorController=null;a.applyRootMotion=true;a.cullingMode=AnimatorCullingMode.AlwaysAnimate;
        go.transform.SetPositionAndRotation(Vector3.zero,Quaternion.identity);a.Rebind();
        var root=go.GetComponentsInChildren<Transform>(true).First(t=>t.name=="Root");
        var bones=root.GetComponentsInChildren<Transform>(true);
        var graph=PlayableGraph.Create("CaldeiraExportPreview"); graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
        var cp=AnimationClipPlayable.Create(graph,clip);cp.SetApplyFootIK(false);cp.SetApplyPlayableIK(false);
        var output=AnimationPlayableOutput.Create(graph,"out",a);output.SetSourcePlayable(cp);
        var handler=new HumanPoseHandler(a.avatar,go.transform);
        try {
            graph.Play();graph.Evaluate(0);var frames=new Frame[100];
            for(int f=0;f<100;f++) {
                if(f>0)graph.Evaluate(1f/30f);
                var pose=new HumanPose();handler.GetHumanPose(ref pose);
                frames[f]=new Frame{frame=f,root=M(go.transform.localToWorldMatrix),bones=bones.Select(N).ToArray(),muscles=(float[])pose.muscles.Clone(),bodyPosition=V(pose.bodyPosition),bodyRotation=new[]{pose.bodyRotation.x,pose.bodyRotation.y,pose.bodyRotation.z,pose.bodyRotation.w}};
            }
            return frames;
        }finally{graph.Destroy();handler.Dispose();}
    }
    static AnimationClip Clip(string path) {return AssetDatabase.LoadAllAssetsAtPath(path).OfType<AnimationClip>().First(c=>!c.name.StartsWith("__preview"));}
    public static string Run(string mode) {
        if(EditorApplication.isPlaying||EditorApplication.isCompiling)throw new Exception("Editor must be idle, outside Play Mode.");
        if(mode=="import")return Import();
        var scene=EditorSceneManager.NewPreviewScene();
        try {
            var go=Spawn(Player,scene);
            if(mode=="bake") {
                var model=Spawn(Model,scene);
                var root=model.GetComponentsInChildren<Transform>(true).First(t=>t.name=="Root");
                var data=new Bake();data.rest=root.GetComponentsInChildren<Transform>(true).Select(N).ToArray();
                data.meshes=go.GetComponentsInChildren<SkinnedMeshRenderer>(true).Select(s=>new MeshInfo{name=s.name,mesh=s.sharedMesh.name,active=s.enabled&&s.gameObject.activeInHierarchy,matrix=M(s.transform.localToWorldMatrix),textures=s.sharedMaterials.Select(m=>m==null?"":AssetDatabase.GetAssetPath(m.mainTexture)).ToArray()}).ToArray();
                UnityEngine.Object.DestroyImmediate(model);
                data.frames=Sample(go,Clip(Folder+Name+".anim"));data.muscleNames=HumanTrait.MuscleName;
                var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(Boiler);
                foreach(var c in prefab.GetComponentsInChildren<Component>(true))if(c!=null&&c.GetType().Name=="CaldeiraVisual") {
                    var so=new SerializedObject(c);data.valveName=so.FindProperty("valvula").objectReferenceValue.name;
                    data.valveAxis=V(so.FindProperty("eixoValvula").vector3Value.normalized);data.valveSign=so.FindProperty("sinalValvula").floatValue;
                }
                var boiler=Spawn(Boiler,scene);var inv=Quaternion.Inverse(Quaternion.Euler(0,181,0));
                boiler.transform.SetPositionAndRotation(inv*(-new Vector3(.213056f,0,1.009177f)),inv);
                data.boiler=boiler.GetComponentsInChildren<Transform>(true).Select(N).ToArray();
                var jsonType=AppDomain.CurrentDomain.GetAssemblies().First(a=>a.GetName().Name=="Newtonsoft.Json").GetType("Newtonsoft.Json.JsonConvert");
                string json=(string)jsonType.GetMethod("SerializeObject",new[]{typeof(object)}).Invoke(null,new object[]{data});
                Directory.CreateDirectory(Path.GetDirectoryName(Json));File.WriteAllText(Json,json);
                return "BAKE OK frames=100 bones="+data.rest.Length+" active meshes="+data.meshes.Count(m=>m.active)+" valve="+data.valveName+" sign="+data.valveSign;
            }
            if(mode=="validate") {
                var original=Sample(go,Clip(Folder+Name+".anim"));UnityEngine.Object.DestroyImmediate(go);go=Spawn(Player,scene);
                var imported=Sample(go,Clip(Folder+Name+".fbx"));float max=0;int frame=0,muscle=0;
                for(int f=0;f<100;f++)for(int m=0;m<HumanTrait.MuscleCount;m++){float e=Mathf.Abs(original[f].muscles[m]-imported[f].muscles[m]);if(e>max){max=e;frame=f;muscle=m;}}
                var d=Vector3.zero;for(int k=0;k<3;k++)d[k]=(original[99].root[k*4+3]-original[0].root[k*4+3])-(imported[99].root[k*4+3]-imported[0].root[k*4+3]);
                string report="UNITY VALIDATION muscleMax="+max.ToString("R")+" frame="+frame+" muscle="+HumanTrait.MuscleName[muscle]+" rootEndErrorMeters="+d.magnitude.ToString("R")+" originalEnd="+original[99].root[11]+" importedEnd="+imported[99].root[11];
                if(max>.01f||d.magnitude>.01f)throw new Exception(report+" FAILED");return report+" PASS";
            }
            throw new Exception("Unknown mode: "+mode);
        }finally{EditorSceneManager.ClosePreviewScene(scene);}
    }
    static string Import() {
        string path=Folder+Name+".fbx";AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
        var mi=(ModelImporter)AssetImporter.GetAtPath(path);mi.animationType=ModelImporterAnimationType.Human;
        mi.avatarSetup=ModelImporterAvatarSetup.CopyFromOther;mi.sourceAvatar=AssetDatabase.LoadAssetAtPath<GameObject>(Model).GetComponent<Animator>().avatar;
        mi.importAnimation=true;mi.animationCompression=ModelImporterAnimationCompression.Off;mi.resampleCurves=true;
        mi.importCameras=false;mi.importLights=false;mi.materialImportMode=ModelImporterMaterialImportMode.None;
        mi.globalScale=1;mi.useFileScale=true;
        var c=mi.defaultClipAnimations.FirstOrDefault()??mi.clipAnimations.FirstOrDefault()??new ModelImporterClipAnimation();c.name=Name;c.firstFrame=0;c.lastFrame=99;c.loopTime=false;c.loopPose=false;
        c.lockRootRotation=false;c.lockRootHeightY=false;c.lockRootPositionXZ=false;c.keepOriginalOrientation=true;c.keepOriginalPositionY=true;c.keepOriginalPositionXZ=true;c.heightFromFeet=false;
        mi.clipAnimations=new[]{c};mi.SaveAndReimport();
        return "IMPORT OK "+Clip(path).name+" length="+Clip(path).length+" avatar="+AssetDatabase.GetAssetPath(mi.sourceAvatar);
    }
}
