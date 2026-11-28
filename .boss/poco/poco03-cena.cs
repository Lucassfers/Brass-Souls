if (EditorApplication.isPlaying || EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling)
    throw new System.Exception("Editor must be idle and out of Play");
var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
if (scene.path != "Assets/Scenes/Scene_World_02.unity") throw new System.Exception("Wrong scene");
string path = "Assets/Art/Models/Vilarejo/SM_Poco.fbx";
AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);
var go = GameObject.Find("Mapa Novo/Vila Steampunk/Vila (spawn)/SM_Poco");
if (go == null) throw new System.Exception("Well not found");
var mf = go.GetComponent<MeshFilter>();
var source = PrefabUtility.GetCorrespondingObjectFromSource(mf);
if (source == null || AssetDatabase.GetAssetPath(source.sharedMesh) != path) throw new System.Exception("Unexpected prefab source");
var so = new SerializedObject(mf);
PrefabUtility.RevertPropertyOverride(so.FindProperty("m_Mesh"), InteractionMode.AutomatedAction);
if (mf.sharedMesh != source.sharedMesh) throw new System.Exception("Mesh override not reverted");
var sb = new System.Text.StringBuilder();
int changed = 0;
foreach (var root in scene.GetRootGameObjects()) {
    foreach (var comp in root.GetComponentsInChildren<Component>(true)) {
        if (comp == null) continue;
        var cs = new SerializedObject(comp);
        var prop = cs.GetIterator();
        bool dirty = false;
        while (prop.Next(true)) {
            if (prop.propertyType != SerializedPropertyType.ObjectReference || prop.objectReferenceValue == null) continue;
            if (AssetDatabase.GetAssetPath(prop.objectReferenceValue) != "Assets/Art/Models/Vilarejo/SM_Poco_SemTampa.asset") continue;
            sb.AppendLine("REPOINT " + comp.name + " " + comp.GetType().Name + " " + prop.propertyPath);
            prop.objectReferenceValue = mf.sharedMesh;
            dirty = true; changed++;
        }
        if (dirty) { cs.ApplyModifiedProperties(); PrefabUtility.RecordPrefabInstancePropertyModifications(comp); }
    }
}
UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
if (!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene)) throw new System.Exception("Scene save failed");
sb.AppendLine("MeshFilter: " + AssetDatabase.GetAssetPath(mf.sharedMesh) + " / " + mf.sharedMesh.name);
sb.AppendLine("MeshFilter override: " + new SerializedObject(mf).FindProperty("m_Mesh").prefabOverride);
sb.AppendLine("Other references changed: " + changed);
sb.AppendLine("Play: " + EditorApplication.isPlaying + "; scene dirty: " + scene.isDirty);
System.IO.File.WriteAllText(".boss/poco/poco03-unity-depois.txt", sb.ToString());
return sb.ToString();
