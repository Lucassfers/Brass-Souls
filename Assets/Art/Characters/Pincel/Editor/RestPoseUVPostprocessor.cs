using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

// Grava a pose de repouso (posição e normal da malha) em UV2/UV3 dos personagens (o nó UV do Shader Graph só vai até UV3).
// Os shaders *_Pincel pintam pinceladas triplanares nesse espaço, presas ao corpo
// durante a animação (a posição de objeto de uma malha com skin se mexe).
// shortcut: lista fixa de FBX; ao trocar o modelo de um personagem, acrescente o caminho e reimporte o FBX.
class RestPoseUVPostprocessor : AssetPostprocessor
{
    static readonly string[] Models =
    {
        "Assets/Synty/PolygonFantasyHeroCharacters/Models/ModularCharacters.fbx",
        "Assets/PolyNext/Low Poly Orc Warrior/Meshes/Orc_Warrior_Combined3.fbx",
        "Assets/PolyNext/Low Poly Orc Warrior/Meshes/Orc_Warrior_Axe3.fbx",
    };

    void OnPostprocessModel(GameObject root)
    {
        if (System.Array.IndexOf(Models, assetPath) < 0) return;
        var meshes = new HashSet<Mesh>();
        foreach (var r in root.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            if (r.sharedMesh) meshes.Add(r.sharedMesh);
        foreach (var f in root.GetComponentsInChildren<MeshFilter>(true))
            if (f.sharedMesh) meshes.Add(f.sharedMesh);
        foreach (var m in meshes)
        {
            m.SetUVs(2, new List<Vector3>(m.vertices));
            m.SetUVs(3, new List<Vector3>(m.normals));
        }
    }
}
