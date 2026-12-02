using System;
using System.Collections.Generic;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class TrocarFogoPorCFXR
{
    private const float EscalaBraseiro = 0.55f;
    private const float EscalaFogueira = 0.6f;
    private const float EscalaResidual = 0.5f;
    private const string CenaAlvo = "Assets/Scenes/Scene_World_02.unity";
    private const string CaminhoPrefab = "Assets/Addons/JMO Assets/Cartoon FX Remaster/CFXR Prefabs/Fire/CFXR Fire.prefab";
    private const string NomeFogo = "Fogo CFXR";
    private const string NomeUndo = "Trocar fogos por CFXR";

    [MenuItem("Tools/Brass Souls/VFX/Trocar fogos da Scene_World_02 por CFXR")]
    private static void Trocar()
    {
        Aplicar(EscalaBraseiro, EscalaFogueira, EscalaResidual);
    }

    public static void Aplicar(float escalaBraseiro, float escalaFogueira, float escalaResidual)
    {
        Scene cena = SceneManager.GetActiveScene();
        if (cena.path != CenaAlvo)
        {
            Debug.LogError("A cena ativa deve ser " + CenaAlvo + ". Nenhuma alteração foi feita.");
            return;
        }

        GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(CaminhoPrefab);
        if (prefab == null)
        {
            Debug.LogError("Prefab de fogo não encontrado: " + CaminhoPrefab);
            return;
        }

        Undo.IncrementCurrentGroup();
        int grupo = Undo.GetCurrentGroup();
        Undo.SetCurrentGroupName(NomeUndo);
        var alterados = new List<string>();
        var pulados = new List<string>();

        Transform arena = Encontrar(cena, "Mapa Novo/Vila Steampunk/Arena");
        if (arena == null)
            Pular("Mapa Novo/Vila Steampunk/Arena", pulados);
        else
        {
            int quantidade = 0;
            foreach (Transform socket in arena.GetComponentsInChildren<Transform>(true))
            {
                if (!socket.name.StartsWith("Socket_Fogo", StringComparison.Ordinal)) continue;
                quantidade++;
                Transform fogo = ObterFilho(socket, prefab, cena);
                if (fogo == null) { Pular(Caminho(socket), pulados); continue; }
                PosicionarLocal(fogo, escalaBraseiro);
                DesativarAntigo(socket.Find("FX_Fire_01"), "FX_Fire_01 (antigo)");
                alterados.Add(Caminho(socket));
            }
            if (quantidade == 0) Pular("Nenhum Socket_Fogo encontrado na arena", pulados);
        }

        const string caminhoFogueira = "Mapa Novo/Estruturas/Acampamento Orc/Fogueira";
        Transform fogueira = Encontrar(cena, caminhoFogueira);
        if (fogueira == null) Pular(caminhoFogueira, pulados);
        else
        {
            Transform fogo = ObterFilho(fogueira, prefab, cena);
            if (fogo == null) Pular(caminhoFogueira, pulados);
            else
            {
                PosicionarLocal(fogo, escalaFogueira);
                DesativarAntigo(fogueira.Find("Fogo"), "Fogo (antigo)");
                alterados.Add(caminhoFogueira);
            }
        }

        var usados = new HashSet<Transform>();
        for (int i = 1; i <= 3; i++)
        {
            string nome = "Fogo residual " + i;
            string caminho = "História da Demo/Vila Queimada/" + nome;
            Transform antigo = Encontrar(cena, caminho) ?? Encontrar(cena, caminho + " (antigo)");
            if (antigo == null) { Pular(caminho, pulados); continue; }

            Transform fogo = EncontrarIrmao(antigo, usados);
            if (fogo == null) fogo = Criar(prefab, cena, antigo.parent);
            if (fogo == null) { Pular(caminho, pulados); continue; }
            usados.Add(fogo);
            Undo.RecordObject(fogo, NomeUndo);
            fogo.SetPositionAndRotation(antigo.position, antigo.rotation);
            Vector3 escalaPai = fogo.parent != null ? fogo.parent.lossyScale : Vector3.one;
            fogo.localScale = new Vector3(DividirEscala(escalaResidual, escalaPai.x),
                DividirEscala(escalaResidual, escalaPai.y), DividirEscala(escalaResidual, escalaPai.z));
            PrefabUtility.RecordPrefabInstancePropertyModifications(fogo);
            Configurar(fogo);

            // Preserva as luzes mesmo se alguma estiver dentro do fogo antigo.
            foreach (Light luz in antigo.GetComponentsInChildren<Light>(true))
            {
                if (luz.transform == antigo)
                {
                    Debug.LogWarning("Luz no próprio objeto de fogo não pode ser preservada ao desativá-lo: " + caminho);
                    continue;
                }
                Undo.SetTransformParent(luz.transform, antigo.parent, NomeUndo);
            }
            DesativarAntigo(antigo, nome + " (antigo)");
            alterados.Add(caminho);
        }

        EditorSceneManager.MarkSceneDirty(cena);
        Undo.CollapseUndoOperations(grupo);
        Debug.Log("Troca de fogos concluída.\nAlterados: " + Listar(alterados) + "\nPulados: " + Listar(pulados));
    }

    private static Transform Encontrar(Scene cena, string caminho)
    {
        string[] partes = caminho.Split('/');
        foreach (GameObject raiz in cena.GetRootGameObjects())
            if (raiz.name == partes[0])
                return partes.Length == 1 ? raiz.transform : raiz.transform.Find(caminho.Substring(partes[0].Length + 1));
        return null;
    }

    private static Transform ObterFilho(Transform pai, GameObject prefab, Scene cena)
    {
        Transform fogo = pai.Find(NomeFogo);
        return fogo != null ? fogo : Criar(prefab, cena, pai);
    }

    private static Transform Criar(GameObject prefab, Scene cena, Transform pai)
    {
        GameObject instancia = PrefabUtility.InstantiatePrefab(prefab, cena) as GameObject;
        if (instancia == null) return null;
        Undo.RegisterCreatedObjectUndo(instancia, NomeUndo);
        Undo.RecordObject(instancia, NomeUndo);
        instancia.name = NomeFogo;
        PrefabUtility.RecordPrefabInstancePropertyModifications(instancia);
        if (pai != null) Undo.SetTransformParent(instancia.transform, pai, NomeUndo);
        return instancia.transform;
    }

    private static void PosicionarLocal(Transform fogo, float escala)
    {
        Undo.RecordObject(fogo, NomeUndo);
        fogo.localPosition = Vector3.zero;
        fogo.localRotation = Quaternion.identity;
        fogo.localScale = Vector3.one * escala;
        PrefabUtility.RecordPrefabInstancePropertyModifications(fogo);
        Configurar(fogo);
    }

    private static void Configurar(Transform fogo)
    {
        foreach (ParticleSystem particulas in fogo.GetComponentsInChildren<ParticleSystem>(true))
        {
            Undo.RecordObject(particulas, NomeUndo);
            var main = particulas.main;
            main.loop = true;
            main.playOnAwake = true;
            PrefabUtility.RecordPrefabInstancePropertyModifications(particulas);
        }
        foreach (Component componente in fogo.GetComponentsInChildren<Component>(true))
        {
            if (componente == null || componente.GetType().Name != "CFXR_Effect") continue;
            FieldInfo campo = componente.GetType().GetField("clearBehavior", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
            if (campo == null || !campo.FieldType.IsEnum || !Enum.IsDefined(campo.FieldType, "None"))
            {
                Debug.LogWarning("Não foi possível configurar clearBehavior em " + Caminho(componente.transform));
                continue;
            }
            Undo.RecordObject(componente, NomeUndo);
            campo.SetValue(componente, Enum.Parse(campo.FieldType, "None"));
            PrefabUtility.RecordPrefabInstancePropertyModifications(componente);
        }
    }

    private static Transform EncontrarIrmao(Transform antigo, HashSet<Transform> usados)
    {
        Transform melhor = null;
        float distancia = float.PositiveInfinity;
        foreach (Transform candidato in antigo.parent)
        {
            if (candidato.name != NomeFogo || usados.Contains(candidato)) continue;
            float atual = (candidato.position - antigo.position).sqrMagnitude;
            if (atual < distancia) { melhor = candidato; distancia = atual; }
        }
        return melhor;
    }

    private static void DesativarAntigo(Transform antigo, string nome)
    {
        if (antigo == null) return;
        Undo.RecordObject(antigo.gameObject, NomeUndo);
        antigo.gameObject.SetActive(false);
        antigo.name = nome;
        PrefabUtility.RecordPrefabInstancePropertyModifications(antigo.gameObject);
    }

    private static float DividirEscala(float escala, float escalaPai)
    {
        return Mathf.Approximately(escalaPai, 0f) ? escala : escala / escalaPai;
    }

    private static string Caminho(Transform alvo)
    {
        string caminho = alvo.name;
        while (alvo.parent != null) { alvo = alvo.parent; caminho = alvo.name + "/" + caminho; }
        return caminho;
    }

    private static void Pular(string alvo, List<string> pulados)
    {
        pulados.Add(alvo);
        Debug.LogWarning("Alvo de fogo não encontrado ou não criado: " + alvo);
    }

    private static string Listar(List<string> itens)
    {
        return itens.Count == 0 ? "nenhum" : "\n- " + string.Join("\n- ", itens);
    }
}
