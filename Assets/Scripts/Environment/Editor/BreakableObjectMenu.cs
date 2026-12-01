using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// Atalhos para transformar barris e caixas de madeira da cena em objetos quebráveis (BreakableObject).
/// Só adicionam/removem o componente nas instâncias da cena; os prefabs originais não são alterados.
/// Menu: Tools > Brass Souls > Quebráveis.
/// </summary>
public static class BreakableObjectMenu
{
    const string ParticulasPath = "Assets/Addons/Polygonal Particles/Assets/Prefabs/Hit Particles/HitTree.prefab";
    const string PedacoPath = "Assets/Synty/PolygonGeneric/Prefabs/Props/SM_Gen_Prop_Plank_01.prefab";

    static readonly string[] PrefixosQuebraveis = { "SM_Gen_Prop_Barrel_Wood_", "SM_Gen_Prop_Crate_0", "SM_Barril" };
    static readonly string[] TrechosExcluidos = { "Metal", "Crate_Preset" };
    static readonly Regex NomeBarrel = new Regex(@"^Barrel( \(\d+\))?$");

    [MenuItem("Tools/Brass Souls/Quebráveis/Selecionar barris e caixas da cena")]
    static void SelecionarBarrisECaixas()
    {
        Scene cena = SceneManager.GetActiveScene();
        var encontrados = new HashSet<GameObject>();

        foreach (GameObject raiz in cena.GetRootGameObjects())
        {
            foreach (Transform t in raiz.GetComponentsInChildren<Transform>(true))
            {
                if (!EhNomeQuebravel(t.name))
                    continue;

                GameObject alvo = PrefabUtility.GetOutermostPrefabInstanceRoot(t.gameObject);
                if (alvo == null || !EhNomeQuebravel(alvo.name))
                    alvo = t.gameObject;

                encontrados.Add(alvo);
            }
        }

        // SE UM PAI E UM FILHO FORAM ENCONTRADOS, FICA SÓ O PAI (O COMPONENTE CUIDA DOS FILHOS)
        var selecao = new List<Object>();
        foreach (GameObject go in encontrados)
        {
            bool temPaiNaLista = false;
            for (Transform p = go.transform.parent; p != null; p = p.parent)
            {
                if (encontrados.Contains(p.gameObject))
                {
                    temPaiNaLista = true;
                    break;
                }
            }

            if (!temPaiNaLista)
                selecao.Add(go);
        }

        Selection.objects = selecao.ToArray();
        Debug.Log("[Quebráveis] " + selecao.Count + " barris/caixas selecionados na cena '" + cena.name + "'.");
    }

    [MenuItem("Tools/Brass Souls/Quebráveis/Tornar seleção quebrável")]
    static void TornarSelecaoQuebravel()
    {
        if (EmModoPrefab())
            return;

        GameObject particulas = AssetDatabase.LoadAssetAtPath<GameObject>(ParticulasPath);
        GameObject pedaco = AssetDatabase.LoadAssetAtPath<GameObject>(PedacoPath);

        if (particulas == null)
            Debug.LogWarning("[Quebráveis] Partículas não encontradas em " + ParticulasPath);
        if (pedaco == null)
            Debug.LogWarning("[Quebráveis] Pedaço não encontrado em " + PedacoPath + " (serão usados cubos).");

        int adicionados = 0;
        int pulados = 0;

        foreach (GameObject go in Selection.gameObjects)
        {
            if (go == null || EditorUtility.IsPersistent(go))
                continue;

            if (EditorSceneManager.IsPreviewScene(go.scene))
            {
                Debug.LogWarning("[Quebráveis] '" + go.name + "' está numa cena de pré-visualização (prefab); pulado.", go);
                continue;
            }

            if (go.GetComponentInChildren<Collider>(true) == null)
            {
                Debug.LogWarning("[Quebráveis] '" + go.name + "' não tem Collider; pulado (não daria para acertar).", go);
                pulados++;
                continue;
            }

            BreakableObject breakable = go.GetComponent<BreakableObject>();
            if (breakable == null)
                breakable = Undo.AddComponent<BreakableObject>(go);

            var so = new SerializedObject(breakable);
            so.FindProperty("particulasPrefab").objectReferenceValue = particulas;
            so.FindProperty("pedacoPrefab").objectReferenceValue = pedaco;
            so.ApplyModifiedProperties();

            EditorSceneManager.MarkSceneDirty(go.scene);
            adicionados++;
        }

        Debug.Log("[Quebráveis] " + adicionados + " objetos quebráveis configurados, " + pulados + " pulados (sem Collider).");
    }

    [MenuItem("Tools/Brass Souls/Quebráveis/Remover da seleção")]
    static void RemoverDaSelecao()
    {
        if (EmModoPrefab())
            return;

        int removidos = 0;

        foreach (GameObject go in Selection.gameObjects)
        {
            if (go == null || EditorUtility.IsPersistent(go))
                continue;

            if (EditorSceneManager.IsPreviewScene(go.scene))
            {
                Debug.LogWarning("[Quebráveis] '" + go.name + "' está numa cena de pré-visualização (prefab); pulado.", go);
                continue;
            }

            BreakableObject breakable = go.GetComponent<BreakableObject>();
            if (breakable == null)
                continue;

            Undo.DestroyObjectImmediate(breakable);
            EditorSceneManager.MarkSceneDirty(go.scene);
            removidos++;
        }

        Debug.Log("[Quebráveis] BreakableObject removido de " + removidos + " objetos.");
    }

    // NUNCA ALTERAR O ASSET DE UM PREFAB (DE PACOTE OU NÃO): SÓ INSTÂNCIAS NA CENA
    static bool EmModoPrefab()
    {
        if (PrefabStageUtility.GetCurrentPrefabStage() == null)
            return false;

        Debug.LogWarning("[Quebráveis] Saia do modo de edição de prefab e selecione as instâncias na cena.");
        return true;
    }

    static bool EhNomeQuebravel(string nome)
    {
        foreach (string trecho in TrechosExcluidos)
        {
            if (nome.Contains(trecho))
                return false;
        }

        foreach (string prefixo in PrefixosQuebraveis)
        {
            if (nome.StartsWith(prefixo))
                return true;
        }

        return NomeBarrel.IsMatch(nome);
    }
}
