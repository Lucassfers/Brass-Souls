using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

/// <summary>Capturas reais em Edit Mode. Nunca salva cenas, prefabs ou materiais.</summary>
public static class CapturasComoJogar
{
    // AJUSTES POR CARD: posições mundiais, rotação Y, estado/clip, tempo em segundos,
    // câmera relativa ao jogador e alvo relativo ao jogador. Y é assentado por raycast.
    public sealed class Tomada
    {
        public string id, clip, inimigo, clipInimigo;
        public Vector3 posicao, camera, alvo;
        public float rotacao, tempo, distanciaInimigo = 1.8f, tempoInimigo = .4f, fov = 44;
        public bool guarda;
        public Tomada(string id, Vector3 p, float r, string clip, float t, Vector3 camera, Vector3 alvo,
            string inimigo = null, string clipInimigo = "Attack_01")
        { this.id=id; posicao=p; rotacao=r; this.clip=clip; tempo=t; this.camera=camera; this.alvo=alvo;
          this.inimigo=inimigo; this.clipInimigo=clipInimigo; }
    }
    public static readonly Tomada[] Cenas =
    {
        new Tomada("mov_andar", new Vector3(0,0,29), 0, "core_oh_walk_F_01", .22f, new Vector3(-1.7f,2.1f,-4), new Vector3(0,1,0)),
        new Tomada("mov_camera", new Vector3(0,0,18), 0, "core_main_idle_01", .4f, new Vector3(-2.5f,2.6f,-6), new Vector3(1,2,7)) { fov=49 },
        new Tomada("mov_correr", new Vector3(0,0,39), 0, "core_oh_sprint_F_01", .17f, new Vector3(4.6f,1.25f,-1.1f), new Vector3(0,1,0)),
        new Tomada("com_leve", new Vector3(0,0,87), 0, "Main_Light_Attack_01", .57f, new Vector3(3.5f,1.9f,-1.6f), new Vector3(0,1,.8f), "Enemy", "Hit_Backward_Medium_01") { distanciaInimigo=1.45f, tempoInimigo=.16f },
        // O pesado 01 deste controller é uma estocada: captura a liberação do mesmo ataque.
        new Tomada("com_pesado", new Vector3(0,0,87), 0, "Main_Heavy_Attack_01_Hold_Release", .25f, new Vector3(3.8f,1.8f,-1.8f), new Vector3(0,1.1f,.8f), "Enemy", "Hit_Backward_Medium_01") { distanciaInimigo=1.5f, tempoInimigo=.12f },
        new Tomada("com_travar", new Vector3(-26.5f,0,163), 0, "core_main_idle_01", .3f, new Vector3(.8f,2.8f,-5), new Vector3(0,1.7f,4), "Orc_Warrior_Boss", "Idle_Battle1") { distanciaInimigo=7, fov=49 },
        new Tomada("def_guarda", new Vector3(0,0,87), 0, "straight_sword_off_guard_idle_01", .2f, new Vector3(-3.5f,1.9f,2.6f), new Vector3(0,1, .8f), "Enemy") { guarda=true, tempoInimigo=.565f, distanciaInimigo=1.45f },
        // O Parry atual abre a janela sem tocar um clip próprio. Usa a guarda real e reação de impacto.
        new Tomada("def_aparar", new Vector3(0,0,87), 0, "straight_sword_off_guard_idle_01", .3f, new Vector3(-3.5f,1.9f,-1.4f), new Vector3(0,1,.8f), "Enemy", "Stance_Break_01") { guarda=true, tempoInimigo=.4f, distanciaInimigo=1.55f },
        // Riposted_01 contém uma tomada longa de mocap; a queda começa em ~22 s.
        new Tomada("def_critico", new Vector3(0,0,87), 0, "Riposte_01", .25f, new Vector3(3.5f,1.8f,-1.6f), new Vector3(0,.9f,.8f), "Enemy", "Riposted_01") { distanciaInimigo=1.25f, tempoInimigo=22.4f },
        new Tomada("esq_rolar", new Vector3(0,0,87), 0, "Roll_Forward_01", .38f, new Vector3(3.8f,1.7f,-1.5f), new Vector3(0,.8f,1), "Enemy") { distanciaInimigo=1.6f, tempoInimigo=.565f },
        new Tomada("esq_backstep", new Vector3(0,0,87), 0, "Back_Step_01", .37f, new Vector3(4,1.7f,-1.5f), new Vector3(0,1,1.1f), "Enemy") { distanciaInimigo=2.1f, tempoInimigo=.565f },
        new Tomada("esq_contra", new Vector3(0,0,87), 0, "Main_Roll_Attack_01", .70f, new Vector3(3.4f,1.4f,-.6f), new Vector3(0,.9f,.8f), "Enemy", "Hit_Backward_Medium_01") { distanciaInimigo=1.3f, tempoInimigo=.16f },
        new Tomada("mun_interagir", new Vector3(-26.5f,0,143), 0, "core_main_idle_01", .3f, new Vector3(-2.4f,2.3f,-6.8f), new Vector3(0,2.6f,3)) { fov=52 },
        new Tomada("mun_caldeira", new Vector3(0,0,50.5f), 0, "Activate_Caldeira_Da_Ordem_01", 1.8f, new Vector3(3.5f,2.4f,-2.8f), new Vector3(0,1,1)),
        new Tomada("mun_nevoa", new Vector3(-26.5f,0,145.6f), 0, "Pass_Through_Fog_01", 1.1f, new Vector3(-2.2f,2.4f,-7.2f), new Vector3(0,2.2f,2)) { fov=50 },
    };

    const string World = "Assets/Scenes/Scene_World_02.unity";
    const string Output = "Assets/Resources/UI/ComoJogar";
    const string Review = "UIReview/ComoJogar";
    static GameObject root;
    static Camera camera;
    static readonly BindingFlags PrivateInstance = BindingFlags.Instance | BindingFlags.NonPublic;

    [MenuItem("Tools/Brass Souls/Capturar Como Jogar")]
    public static void Capturar() { Gerar(-1); }

    /// <summary>Índice -1 gera tudo; índice específico permite refazer um card via MCP.</summary>
    public static void Gerar(int indice, bool provas = false, bool provarInimigo = false, float inicio = .1f, float passo = .15f)
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Use apenas Edit Mode.");
        for (int i=0;i<SceneManager.sceneCount;i++)
            if (SceneManager.GetSceneAt(i).isDirty) throw new InvalidOperationException("Cena com alterações não salvas: " + SceneManager.GetSceneAt(i).path);
        if (indice < -1 || indice >= Cenas.Length) throw new ArgumentOutOfRangeException(nameof(indice));
        var setup = EditorSceneManager.GetSceneManagerSetup();
        if (setup.Any(s => string.IsNullOrEmpty(s.path))) throw new InvalidOperationException("Abra uma cena salva antes de capturar.");
        string before = Hash(World);
        Directory.CreateDirectory(Output); Directory.CreateDirectory(Review);
        try
        {
            EditorSceneManager.OpenScene(World, OpenSceneMode.Single);
            root = new GameObject("__CapturasComoJogar") { hideFlags=HideFlags.DontSave };
            PrepararDia();
            camera = new GameObject("Camera das capturas").AddComponent<Camera>();
            camera.transform.SetParent(root.transform);
            camera.enabled=false; camera.nearClipPlane=.06f; camera.farClipPlane=220;
            camera.allowHDR=true; camera.allowMSAA=true;
            camera.gameObject.AddComponent<UniversalAdditionalCameraData>().renderPostProcessing=true;
            foreach (var t in indice<0 ? Cenas : new[]{Cenas[indice]})
            {
                if(!provas) CapturarTomada(t);
                else
                {
                    float original=t.tempo, originalInimigo=t.tempoInimigo;
                    try { for(int frame=0;frame<6;frame++) {
                        if(provarInimigo) t.tempoInimigo=inicio+frame*passo; else t.tempo=inicio+frame*passo;
                        CapturarTomada(t,Review+"/"+t.id+"_"+frame+".png"); } }
                    finally { t.tempo=original; t.tempoInimigo=originalInimigo; }
                }
            }
            Contato();
        }
        finally
        {
            if(root) Object.DestroyImmediate(root);
            camera=null;
            // Reabrir descarta somente a encenação criada após a verificação de cenas limpas.
            EditorSceneManager.OpenScene(World, OpenSceneMode.Single);
            EditorSceneManager.RestoreSceneManagerSetup(setup);
            if(Hash(World)!=before) throw new IOException("O arquivo da cena mudou durante a captura.");
        }
        Debug.Log("Como Jogar: capturas concluídas. Contato: " + Review + "/contato.png");
    }

    static string Hash(string path)
    {
        using(var sha=System.Security.Cryptography.SHA256.Create())
            return Convert.ToBase64String(sha.ComputeHash(File.ReadAllBytes(path)));
    }

    static void PrepararDia()
    {
        // Encenação diurna com a luz já existente. Só instâncias em memória; nenhum asset é editado.
        var night=GameObject.Find("Atmosphere - Noite"); if(night) night.SetActive(false);
        var sun=Object.FindObjectsByType<Light>(FindObjectsInactive.Include,FindObjectsSortMode.None)
            .FirstOrDefault(l=>l.name=="Directional Light");
        if(sun) { sun.gameObject.SetActive(true); sun.color=new Color(1,.97f,.92f); sun.intensity=1.15f; RenderSettings.sun=sun; }
        RenderSettings.ambientMode=AmbientMode.Trilight;
        RenderSettings.ambientSkyColor=new Color(.52f,.60f,.69f);
        RenderSettings.ambientEquatorColor=new Color(.40f,.44f,.47f);
        RenderSettings.ambientGroundColor=new Color(.24f,.25f,.26f);
        RenderSettings.fog=false;
        RenderSettings.skybox=AssetDatabase.LoadAssetAtPath<Material>("Assets/Art/Environment/Atmosphere/Clear Day Minions Sky.mat");
        // Os spawners se desativam no Start (o cubo de protótipo some no jogo); o vestígio da nota cairia sob o jogador.
        foreach(var s in Object.FindObjectsByType<NetworkObjectSpawner>(FindObjectsSortMode.None)) s.gameObject.SetActive(false);
        foreach(var n in Object.FindObjectsByType<StoryNote>(FindObjectsSortMode.None))
            foreach(var p in n.GetComponentsInChildren<ParticleSystemRenderer>()) p.enabled=false;
    }

    // Copia somente transforms, malhas e Animator. Não instancia NetworkObject nem MonoBehaviours.
    static GameObject Visual(GameObject prefab, Transform parent)
    {
        var map=new Dictionary<Transform,Transform>();
        Transform Copy(Transform src, Transform dst)
        {
            var go=new GameObject(src.name); go.transform.SetParent(dst,false);
            go.transform.localPosition=src.localPosition; go.transform.localRotation=src.localRotation;
            go.transform.localScale=src.localScale; go.SetActive(src.gameObject.activeSelf);
            map[src]=go.transform;
            foreach(Transform child in src) Copy(child,go.transform);
            return go.transform;
        }
        var top=Copy(prefab.transform,parent); top.localPosition=Vector3.zero; top.localRotation=Quaternion.identity;
        foreach(var pair in map)
        {
            var source=pair.Key; var target=pair.Value.gameObject;
            var skin=source.GetComponent<SkinnedMeshRenderer>();
            if(skin)
            {
                var r=target.AddComponent<SkinnedMeshRenderer>();
                r.sharedMesh=skin.sharedMesh; r.sharedMaterials=skin.sharedMaterials;
                r.bones=skin.bones.Select(b=>b&&map.ContainsKey(b)?map[b]:null).ToArray();
                r.rootBone=skin.rootBone&&map.ContainsKey(skin.rootBone)?map[skin.rootBone]:top;
                r.localBounds=skin.localBounds; r.enabled=skin.enabled; r.updateWhenOffscreen=true;
                for(int i=0;i<skin.sharedMesh.blendShapeCount;i++) r.SetBlendShapeWeight(i,skin.GetBlendShapeWeight(i));
            }
            var mesh=source.GetComponent<MeshFilter>(); var renderer=source.GetComponent<MeshRenderer>();
            if(mesh&&renderer) { target.AddComponent<MeshFilter>().sharedMesh=mesh.sharedMesh;
                var r=target.AddComponent<MeshRenderer>(); r.sharedMaterials=renderer.sharedMaterials; r.enabled=renderer.enabled; }
            var animator=source.GetComponent<Animator>();
            if(animator) { var a=target.AddComponent<Animator>(); a.avatar=animator.avatar;
                a.runtimeAnimatorController=animator.runtimeAnimatorController; a.applyRootMotion=false;
                a.cullingMode=AnimatorCullingMode.AlwaysAnimate; }
        }
        return top.gameObject;
    }

    static GameObject Ator(string name, string clip, float time, Vector3 pos, float yaw, bool guard=false)
    {
        var actor=Visual(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Characters/"+name+".prefab"),root.transform);
        var animator=actor.GetComponentInChildren<Animator>();
        var c=Clip(animator.runtimeAnimatorController,clip);
        animator.Rebind(); c.SampleAnimation(animator.gameObject,Mathf.Clamp(time,0,c.length));
        if(name=="Player")
        {
            if(guard || clip.StartsWith("core_")) OverlayArm(animator,guard);
            Equip(actor,"Straight Sword","RightHandWeaponSlot"); Equip(actor,"Medium Shield","LeftHandWeaponSlot");
        }
        else if(name=="Enemy") Equip(actor,"Straight Sword","RightHandWeaponSlot");
        animator.enabled=false;
        actor.transform.position=pos; actor.transform.rotation=Quaternion.Euler(0,yaw,0);
        // Clips com translação nos quadris precisam ser posicionados pelo corpo amostrado,
        // não pela origem pré-animação (especialmente rolamento, crítico e reações).
        var hips=animator.GetBoneTransform(HumanBodyBones.Hips);
        if(hips) actor.transform.position+=new Vector3(pos.x-hips.position.x,0,pos.z-hips.position.z);
        Assentar(actor);
        return actor;
    }

    static AnimationClip Clip(RuntimeAnimatorController controller,string name)
    {
        AnimationClip Find(AnimatorStateMachine sm)
        {
            foreach(var state in sm.states) if(state.state.name==name&&state.state.motion is AnimationClip a) return a;
            foreach(var sub in sm.stateMachines) { var a=Find(sub.stateMachine); if(a) return a; }
            return null;
        }
        var ctrl=controller as AnimatorController;
        if(ctrl) foreach(var layer in ctrl.layers) { var clip=Find(layer.stateMachine); if(clip) return clip; }
        var found=controller.animationClips.FirstOrDefault(c=>c.name==name);
        if(!found) throw new InvalidOperationException("Clip/estado não encontrado: "+name);
        return found;
    }

    static void OverlayArm(Animator a,bool guard)
    {
        using(var handler=new HumanPoseHandler(a.avatar,a.transform))
        {
            var pose=new HumanPose(); handler.GetHumanPose(ref pose);
            var clip=AssetDatabase.LoadAssetAtPath<AnimationClip>("Assets/Art/Animations/Player/Shield/Shield_"+(guard?"Guard":"Carry")+"_L.anim");
            clip.SampleAnimation(a.gameObject,0);
            var arm=new HumanPose(); handler.GetHumanPose(ref arm);
            for(int i=0;i<HumanTrait.MuscleCount;i++)
            {
                string n=HumanTrait.MuscleName[i];
                if(n.StartsWith("Left ")&&!n.Contains("Leg")&&!n.Contains("Foot")&&!n.Contains("Toes")) pose.muscles[i]=arm.muscles[i];
            }
            handler.SetHumanPose(ref pose);
        }
    }

    static void Equip(GameObject actor,string item,string slot)
    {
        var mount=actor.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name==slot);
        if(!mount) throw new InvalidOperationException("Slot ausente: "+slot);
        var weapon=AssetDatabase.LoadAssetAtPath<WeaponItem>("Assets/Data/Items/Weapons/Melee Weapons/"+item+".asset");
        var model=Visual(weapon.weaponModel,mount); model.transform.localPosition=Vector3.zero;
        model.transform.localRotation=Quaternion.identity; model.transform.localScale=Vector3.one;
    }

    static void Assentar(GameObject actor)
    {
        Physics.SyncTransforms();
        var p=actor.transform.position;
        var hits=Physics.RaycastAll(p+Vector3.up*3,Vector3.down,8,~0,QueryTriggerInteraction.Ignore)
            .Where(h=>h.normal.y>.55f && h.point.y<p.y+1.2f).OrderBy(h=>h.distance).ToArray();
        if(hits.Length==0) throw new InvalidOperationException("Sem chão em "+p);
        float low=float.PositiveInfinity;
        foreach(var r in actor.GetComponentsInChildren<SkinnedMeshRenderer>().Where(r=>r.enabled))
        {
            var mesh=new Mesh(); r.BakeMesh(mesh);
            foreach(var v in mesh.vertices) low=Mathf.Min(low,r.transform.TransformPoint(v).y);
            Object.DestroyImmediate(mesh);
        }
        if(float.IsInfinity(low)) throw new InvalidOperationException("Personagem sem malhas visíveis.");
        actor.transform.position+=Vector3.up*(hits[0].point.y-low+.015f);
    }

    static void CapturarTomada(Tomada t, string prova = null)
    {
        var player=Ator("Player",t.clip,t.tempo,t.posicao,t.rotacao,t.guarda);
        GameObject enemy=null, fog=null;
        try
        {
            if(t.inimigo!=null) enemy=Ator(t.inimigo,t.clipInimigo,t.tempoInimigo,
                t.posicao+Quaternion.Euler(0,t.rotacao,0)*Vector3.forward*t.distanciaInimigo,t.rotacao+180);
            if(t.id=="mun_caldeira")
            {
                var c=Object.FindFirstObjectByType<CaldeiraVisual>(); if(c) c.SetLit(true,true);
            }
            if(t.id=="mun_nevoa")
            {
                var gate=Object.FindFirstObjectByType<ArenaGateInteractable>();
                if(gate)
                {
                    var so=new SerializedObject(gate);
                    var left=(Transform)so.FindProperty("folhaEsquerda").objectReferenceValue;
                    var right=(Transform)so.FindProperty("folhaDireita").objectReferenceValue;
                    var chains=(GameObject)so.FindProperty("correntes").objectReferenceValue;
                    if(left) left.localRotation=Quaternion.Euler(0,-80,0);
                    if(right) right.localRotation=Quaternion.Euler(0,80,0);
                    if(chains) chains.SetActive(false);
                }
                fog=Visual(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Interactable Objects/Fog Wall Interactable.prefab"),root.transform);
                fog.transform.position=new Vector3(-26.5f,1.6f,146.5f);
                fog.transform.localScale=new Vector3(1.4f,1.6f,1);
            }
            camera.transform.position=t.posicao+t.camera; camera.transform.LookAt(t.posicao+t.alvo);
            camera.fieldOfView=t.fov;
            var tex=Render();
            try { File.WriteAllBytes(prova??(Output+"/"+t.id+".png"),tex.EncodeToPNG()); }
            finally { Object.DestroyImmediate(tex); }
            if(prova==null) Importar(t.id);
        }
        finally { Object.DestroyImmediate(player); if(enemy) Object.DestroyImmediate(enemy); if(fog) Object.DestroyImmediate(fog); }
    }

    static Texture2D Render()
    {
        var old=RenderTexture.active;
        var rt=RenderTexture.GetTemporary(1000,624,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB,4);
        var grass=Object.FindObjectsByType<MonoBehaviour>(FindObjectsSortMode.None).Where(b=>b.GetType().Name=="GrassComputeScript").ToArray();
        var oldCameras=new List<object>();
        try
        {
            camera.targetTexture=rt;
            foreach(var g in grass)
            {
                var field=g.GetType().GetField("m_MainCamera",PrivateInstance);
                oldCameras.Add(field?.GetValue(g)); field?.SetValue(g,camera);
                var auto=g.GetType().GetField("autoUpdate");
                object wasAuto=auto?.GetValue(g);
                try { auto?.SetValue(g,false); g.GetType().GetMethod("Update",PrivateInstance)?.Invoke(g,null); }
                finally { if(auto!=null) auto.SetValue(g,wasAuto); }
            }
            camera.Render(); RenderTexture.active=rt;
            var tex=new Texture2D(1000,624,TextureFormat.RGB24,false);
            tex.ReadPixels(new Rect(0,0,1000,624),0,0); tex.Apply(); return tex;
        }
        finally
        {
            for(int i=0;i<oldCameras.Count;i++) grass[i].GetType().GetField("m_MainCamera",PrivateInstance)?.SetValue(grass[i],oldCameras[i]);
            camera.targetTexture=null; RenderTexture.active=old; RenderTexture.ReleaseTemporary(rt);
        }
    }

    static void Importar(string id)
    {
        string path=Output+"/"+id+".png";
        AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
        var importer=(TextureImporter)AssetImporter.GetAtPath(path);
        importer.textureType=TextureImporterType.Sprite; importer.spriteImportMode=SpriteImportMode.Single;
        importer.mipmapEnabled=false; importer.textureCompression=TextureImporterCompression.Uncompressed;
        importer.filterMode=FilterMode.Bilinear; importer.maxTextureSize=1024;
        importer.npotScale=TextureImporterNPOTScale.None; importer.alphaSource=TextureImporterAlphaSource.None;
        importer.SaveAndReimport();
    }

    public static void Contato()
    {
        if(Cenas.Any(t=>!File.Exists(Output+"/"+t.id+".png"))) return;
        var sheet=new Texture2D(1500,1560,TextureFormat.RGB24,false);
        try
        {
            for(int i=0;i<Cenas.Length;i++)
            {
                var src=new Texture2D(2,2); src.LoadImage(File.ReadAllBytes(Output+"/"+Cenas[i].id+".png"));
                for(int y=0;y<312;y++) for(int x=0;x<500;x++)
                    sheet.SetPixel((i%3)*500+x,(4-i/3)*312+y,src.GetPixelBilinear((x+.5f)/500,(y+.5f)/312));
                Object.DestroyImmediate(src);
            }
            sheet.Apply(); File.WriteAllBytes(Review+"/contato.png",sheet.EncodeToPNG());
        }
        finally { Object.DestroyImmediate(sheet); }
    }
}
