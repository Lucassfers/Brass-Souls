using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace BrassSouls.EditorTools
{
    /// <summary>Deterministic, additive-only tree authoring. Never saves open scenes or unrelated assets.</summary>
    public static class AnimeTreeBuilder
    {
        public const string Root = "Assets/Art/Environment/Trees/";
        public static readonly string[] Names = { "Arvore Anime Redonda A", "Arvore Anime Redonda B", "Pinheiro Anime" };

        [MenuItem("Tools/Brass Souls/Árvores Anime/Gerar")]
        public static void Generate()
        {
            Shader shader = Shader.Find("BrassSouls/Environment/Anime Foliage");
            if (shader == null || ShaderUtil.ShaderHasError(shader))
                throw new InvalidOperationException("AnimeFoliage ausente ou com erro de compilacao.");
            Directory.CreateDirectory(Root);
            for (int kind = 0; kind < Names.Length; kind++)
            {
                string path = Root + Names[kind];
                // Repeated menu use is safe: never overwrite edited/generated assets.
                var existing = AssetDatabase.LoadAssetAtPath<GameObject>(path + ".prefab");
                if (existing != null)
                {
                    Validate(existing.GetComponent<MeshFilter>().sharedMesh, kind == 0 ? 7 : 10);
                    continue;
                }
                foreach (string suffix in new[] { ".asset", " Copa.mat", " Tronco.mat", ".prefab" })
                    if (File.Exists(path + suffix))
                        throw new IOException("Destino ja existe; preservado: " + path + suffix);

                float height = kind == 0 ? 7 : 10;
                Mesh mesh = BuildMesh(kind, height);
                Validate(mesh, height);
                var leaves = MakeMaterial(shader, Names[kind] + " Copa", kind, false, height);
                var bark = MakeMaterial(shader, Names[kind] + " Tronco", kind, true, height);
                AssetDatabase.CreateAsset(mesh, path + ".asset");
                AssetDatabase.CreateAsset(leaves, path + " Copa.mat");
                AssetDatabase.CreateAsset(bark, path + " Tronco.mat");

                // Isolated preview scene: generation does not dirty the user's open scene.
                var preview = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
                GameObject tree = null;
                try
                {
                    tree = new GameObject(Names[kind]);
                    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(tree, preview);
                    tree.AddComponent<MeshFilter>().sharedMesh = mesh;
                    var renderer = tree.AddComponent<MeshRenderer>();
                    renderer.sharedMaterials = new[] { leaves, bark };
                    renderer.shadowCastingMode = ShadowCastingMode.On;
                    renderer.receiveShadows = true;
                    PrefabUtility.SaveAsPrefabAsset(tree, path + ".prefab");
                }
                finally
                {
                    if (tree != null) Object.DestroyImmediate(tree);
                    UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(preview);
                }
                Debug.Log("Arvore anime validada: " + Names[kind] + " | " + mesh.vertexCount + " vertices | " + mesh.bounds.size.y + " m");
            }
        }

        static Material MakeMaterial(Shader shader, string name, int kind, bool bark, float height)
        {
            var m = new Material(shader) { name = name, enableInstancing = true };
            m.SetColor("_BaseColor", bark ? new Color(.32f,.17f,.09f) : kind == 2 ? new Color(.16f,.42f,.29f) : new Color(.23f,.49f,.21f));
            m.SetColor("_TopColor", bark ? new Color(.58f,.36f,.18f) : kind == 2 ? new Color(.48f,.72f,.34f) : new Color(.66f,.82f,.30f));
            m.SetColor("_ShadowColor", bark ? new Color(.48f,.52f,.49f) : new Color(.30f,.55f,.49f));
            m.SetColor("_RimColor", new Color(.78f,.92f,.50f));
            m.SetFloat("_CrownBase", bark ? 0 : height * .37f);
            m.SetFloat("_CrownHeight", bark ? height : height * .63f);
            m.SetFloat("_RimStrength", bark ? .025f : .11f);
            m.SetFloat("_WindStrength", .012f);
            return m;
        }

        sealed class Geometry
        {
            public readonly List<Vector3> vertices = new List<Vector3>();
            public readonly List<Vector3> normals = new List<Vector3>();
            public readonly List<Color> colors = new List<Color>();
            public readonly List<int> leaves = new List<int>();
            public readonly List<int> bark = new List<int>();
            public int Add(Vector3 p, Vector3 n, float ao)
            {
                vertices.Add(p); normals.Add(n.normalized); colors.Add(new Color(ao,ao,ao,1));
                return vertices.Count - 1;
            }
        }

        static Mesh BuildMesh(int kind, float height)
        {
            var g = new Geometry();
            float s = height / 7;
            Tube(g, new[] { Vector3.zero, new Vector3(.10f,1.5f,.04f)*s, new Vector3(-.12f,3.2f,.12f)*s, new Vector3(.25f,5.5f,.06f)*s }, .30f*s, .10f*s);
            if (kind < 2)
            {
                for (int b = 0; b < 3; b++)
                {
                    float a = b * Mathf.PI * 2 / 3 + kind * .7f;
                    var end = new Vector3(Mathf.Cos(a)*1.75f,4.9f+b*.23f,Mathf.Sin(a)*1.75f)*s;
                    Tube(g, new[] { new Vector3(0,2.9f+b*.30f,.08f)*s, Vector3.Lerp(new Vector3(0,3.3f,.08f)*s,end,.62f), end }, .15f*s,.055f*s);
                }
                Vector3 crown = new Vector3(.10f,5.05f,0)*s;
                // Six surrounding lobes plus two upper lobes: broad, asymmetric cloud silhouette.
                for (int b = 0; b < 6; b++)
                {
                    float a = b * Mathf.PI / 3 + kind*.38f;
                    Vector3 center = crown + new Vector3(Mathf.Cos(a)*1.35f,-.18f + .18f*Mathf.Sin(a*2),Mathf.Sin(a)*1.15f)*s;
                    Blob(g, center, new Vector3(1.7f,1.20f,1.55f)*s, crown, b+kind*13, false);
                }
                Blob(g,crown+new Vector3(-.55f,.65f,.12f)*s,new Vector3(1.85f,1.35f,1.65f)*s,crown,31+kind,false);
                Blob(g,crown+new Vector3(.85f,.40f,-.30f)*s,new Vector3(1.55f,1.25f,1.50f)*s,crown,37+kind,false);
            }
            else
            {
                for (int layer = 0; layer < 4; layer++)
                {
                    float radius = 2.65f - layer*.48f;
                    Vector3 center = new Vector3(.15f*Mathf.Sin(layer),3.5f+layer*1.6f,0);
                    Blob(g,center,new Vector3(radius,1.75f,radius*.92f),center,51+layer,true);
                }
            }
            float maxY = 0;
            foreach(var p in g.vertices) maxY = Mathf.Max(maxY,p.y);
            float yScale = height / maxY;
            for(int i=0;i<g.vertices.Count;i++)
            {
                var p=g.vertices[i]; p.y*=yScale; g.vertices[i]=p;
                var n=g.normals[i]; n.y/=yScale; g.normals[i]=n.normalized;
            }
            var mesh = new Mesh { name = Names[kind], subMeshCount = 2 };
            mesh.SetVertices(g.vertices); mesh.SetNormals(g.normals); mesh.SetColors(g.colors);
            mesh.SetTriangles(g.leaves,0); mesh.SetTriangles(g.bark,1); mesh.RecalculateBounds();
            return mesh;
        }

        static void Blob(Geometry g, Vector3 center, Vector3 scale, Vector3 crown, int seed, bool pine)
        {
            float t=(1+Mathf.Sqrt(5))*.5f;
            var v=new List<Vector3> {new Vector3(-1,t,0),new Vector3(1,t,0),new Vector3(-1,-t,0),new Vector3(1,-t,0),new Vector3(0,-1,t),new Vector3(0,1,t),new Vector3(0,-1,-t),new Vector3(0,1,-t),new Vector3(t,0,-1),new Vector3(t,0,1),new Vector3(-t,0,-1),new Vector3(-t,0,1)};
            for(int i=0;i<v.Count;i++) v[i]=v[i].normalized;
            var f=new List<int> {0,11,5,0,5,1,0,1,7,0,7,10,0,10,11,1,5,9,5,11,4,11,10,2,10,7,6,7,1,8,3,9,4,3,4,2,3,2,6,3,6,8,3,8,9,4,9,5,2,4,11,6,2,10,8,6,7,9,8,1};
            for(int sub=0;sub<2;sub++)
            {
                var cache=new Dictionary<long,int>(); var next=new List<int>();
                for(int i=0;i<f.Count;i+=3)
                {
                    int a=f[i],b=f[i+1],c=f[i+2];
                    int ab=Mid(v,cache,a,b),bc=Mid(v,cache,b,c),ca=Mid(v,cache,c,a);
                    next.AddRange(new[] {a,ab,ca,b,bc,ab,c,ca,bc,ab,bc,ca});
                }
                f=next;
            }
            int offset=g.vertices.Count;
            foreach(var unit in v)
            {
                float deform=1+.055f*Mathf.Sin(unit.x*7+seed)*Mathf.Cos(unit.z*6+seed*.7f);
                Vector3 local=Vector3.Scale(unit,scale)*deform;
                if(pine)
                {
                    // Round bell silhouette: broad lower skirt, tapered upper crown.
                    float taper=Mathf.Lerp(1.15f,.38f,(unit.y+1)*.5f);
                    local.x*=taper; local.z*=taper;
                    local.y=unit.y<0 ? local.y*.40f : local.y;
                }
                Vector3 p=center+local;
                Vector3 n=p-crown;
                if(pine) n.y+=scale.y*.55f;
                g.Add(p,n,Mathf.Lerp(.62f,1,Mathf.InverseLerp(crown.y-scale.y,crown.y+scale.y,p.y)));
            }
            foreach(int index in f) g.leaves.Add(offset+index);
        }

        static int Mid(List<Vector3> v, Dictionary<long,int> cache, int a, int b)
        {
            long key=((long)Math.Min(a,b)<<32)|(uint)Math.Max(a,b);
            int index;
            if(cache.TryGetValue(key,out index)) return index;
            index=v.Count; v.Add((v[a]+v[b]).normalized); cache.Add(key,index); return index;
        }

        static void Tube(Geometry g, Vector3[] centers, float radius, float tip)
        {
            const int sides=8;
            int offset=g.vertices.Count;
            for(int ring=0;ring<centers.Length;ring++)
            {
                Vector3 axis=(centers[Math.Min(ring+1,centers.Length-1)]-centers[Math.Max(0,ring-1)]).normalized;
                Vector3 u=Vector3.Cross(axis,Vector3.forward).normalized;
                Vector3 v=Vector3.Cross(axis,u).normalized;
                float r=Mathf.Lerp(radius,tip,(float)ring/(centers.Length-1));
                for(int j=0;j<sides;j++)
                {
                    float a=j*Mathf.PI*2/sides;
                    Vector3 n=u*Mathf.Cos(a)+v*Mathf.Sin(a);
                    Vector3 p=centers[ring]+n*r;
                    if(ring==0 && centers[0]==Vector3.zero) p.y=0;
                    g.Add(p,n,.85f);
                }
            }
            for(int ring=0;ring<centers.Length-1;ring++) for(int j=0;j<sides;j++)
            {
                int a=offset+ring*sides+j,b=offset+ring*sides+(j+1)%sides,c=a+sides,d=b+sides;
                g.bark.AddRange(new[] {a,b,c,b,d,c});
            }
            int bottom=g.Add(centers[0],-Vector3.up,.8f),top=g.Add(centers[centers.Length-1],Vector3.up,1);
            for(int j=0;j<sides;j++)
            {
                int next=(j+1)%sides;
                g.bark.AddRange(new[] {bottom,offset+next,offset+j,top,offset+(centers.Length-1)*sides+j,offset+(centers.Length-1)*sides+next});
            }
        }

        public static void Validate(Mesh mesh, float height)
        {
            if(mesh==null || mesh.vertexCount==0 || mesh.triangles.Length==0) throw new InvalidOperationException("Malha vazia.");
            if(mesh.normals.Length!=mesh.vertexCount) throw new InvalidOperationException("Normais ausentes.");
            foreach(var n in mesh.normals)
                if(float.IsNaN(n.x+n.y+n.z) || Mathf.Abs(n.magnitude-1)>.001f) throw new InvalidOperationException("Normal nao normalizada.");
            if(Mathf.Abs(mesh.bounds.min.y)>.01f || Mathf.Abs(mesh.bounds.size.y-height)>.02f)
                throw new InvalidOperationException("Pivo/base ou altura invalidos: " + mesh.bounds);
            Debug.Assert(mesh.vertexCount>0 && mesh.triangles.Length>0);
            Debug.Assert(Mathf.Abs(mesh.bounds.min.y)<.01f);
        }
    }
}
