#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class CorrigirVilaQueimada
{
    const string Cena = "Assets/Scenes/Scene_World_02.unity";
    const string Grupo = "Corrigir props da Vila Queimada";
    const string Vila = "História da Demo/Vila Queimada";
    const string Referencia = "Mapa Novo/Estruturas/Acampamento Orc/SM_Gen_Prop_Crate_01";
    const string Pedra = "Mapa Novo/Vila Steampunk/Distrito Queimado/SM_Pedras";

    [MenuItem("Tools/Brass Souls/Cena/Corrigir props da Vila Queimada")]
    static void Menu()
    {
        if (!ValidarCena())
            return;

        Undo.IncrementCurrentGroup();
        int grupo = Undo.GetCurrentGroup();
        Undo.SetCurrentGroupName(Grupo);
        try
        {
            int quantidade = CorrigirQuebraveis();
            AssentarPedra(Pedra, 0.9f, 0.03f);
            Debug.Log($"[Vila Queimada] Correção concluída: {quantidade} caixas, barris, mesas e cadeiras configurados. " +
                "Confira os registros da pedra e eventuais erros. Cena marcada como alterada, sem salvar.");
        }
        finally
        {
            EditorSceneManager.MarkSceneDirty(SceneManager.GetActiveScene());
            Undo.CollapseUndoOperations(grupo);
        }
    }

    public static int CorrigirQuebraveis()
    {
        if (!ValidarCena())
            return 0;

        Transform vila = Encontrar(Vila);
        Transform origem = Encontrar(Referencia);
        BreakableObject referencia = origem != null ? origem.GetComponent<BreakableObject>() : null;
        if (vila == null || referencia == null)
        {
            Debug.LogError($"[Vila Queimada] Vila ou BreakableObject de referência ausente: '{Vila}', '{Referencia}'. Nenhum quebrável adicionado.");
            return 0;
        }

        var alvos = new List<Transform>();
        foreach (Transform filho in vila)
        {
            if (filho.name.StartsWith("SM_Gen_Prop_Crate", StringComparison.Ordinal) ||
                filho.name.StartsWith("SM_Gen_Prop_Barrel", StringComparison.Ordinal) ||
                filho.name.StartsWith("SM_Gen_Prop_Table", StringComparison.Ordinal) ||
                filho.name.StartsWith("SM_Gen_Prop_Chair", StringComparison.Ordinal))
                alvos.Add(filho);
        }

        // Inclui os já configurados no aviso para também detectar colisões numa segunda execução.
        for (int i = 0; i < alvos.Count; i++)
        for (int j = i + 1; j < alvos.Count; j++)
        {
            if ((alvos[i].position - alvos[j].position).sqrMagnitude < 0.0001f)
                Debug.LogWarning($"[Vila Queimada] '{alvos[i].name}' e '{alvos[j].name}' estão a menos de 1 cm: risco de ID duplicado no multiplayer.", alvos[i]);
        }

        int quantidade = 0;
        foreach (Transform alvo in alvos)
        {
            GameObject objeto = alvo.gameObject;
            if (objeto.GetComponent<BreakableObject>() != null)
                continue;

            if (objeto.GetComponentInChildren<Collider>(true) == null)
            {
                if (objeto.name.StartsWith("SM_Gen_Prop_Crate", StringComparison.Ordinal) ||
                    objeto.name.StartsWith("SM_Gen_Prop_Table", StringComparison.Ordinal) ||
                    objeto.name.StartsWith("SM_Gen_Prop_Chair", StringComparison.Ordinal))
                    Undo.AddComponent<BoxCollider>(objeto);
                else
                {
                    MeshCollider collider = Undo.AddComponent<MeshCollider>(objeto);
                    Undo.RecordObject(collider, Grupo);
                    collider.convex = true;
                    RegistrarPrefab(collider);
                }
            }

            BreakableObject novo = Undo.AddComponent<BreakableObject>(objeto);
            Undo.RecordObject(novo, Grupo);
            EditorUtility.CopySerialized(referencia, novo);
            RegistrarPrefab(novo);

            Undo.RecordObject(objeto, Grupo);
            objeto.layer = origem.gameObject.layer;
            StaticEditorFlags flags = GameObjectUtility.GetStaticEditorFlags(objeto);
            if ((flags & StaticEditorFlags.BatchingStatic) != 0)
            {
                GameObjectUtility.SetStaticEditorFlags(objeto, flags & ~StaticEditorFlags.BatchingStatic);
                Debug.Log($"[Vila Queimada] BatchingStatic removido de '{objeto.name}'; demais flags preservadas.", objeto);
            }
            RegistrarPrefab(objeto);
            quantidade++;
        }

        if (quantidade > 0)
            EditorSceneManager.MarkSceneDirty(SceneManager.GetActiveScene());
        return quantidade;
    }

    public static void AssentarPedra(string caminho = Pedra, float raioAmostra = 0.9f, float folga = 0.03f)
    {
        if (!ValidarCena())
            return;
        if (!(raioAmostra > 0f) || float.IsInfinity(raioAmostra) ||
            float.IsNaN(folga) || float.IsInfinity(folga) || folga < 0f)
        {
            Debug.LogError("[Vila Queimada] Raio deve ser positivo e finito; folga deve ser finita e não negativa.");
            return;
        }

        Transform pedra = Encontrar(caminho);
        MeshCollider mesh = pedra != null ? pedra.GetComponent<MeshCollider>() : null;
        if (mesh == null || mesh.sharedMesh == null || !mesh.enabled || !mesh.gameObject.activeInHierarchy || mesh.isTrigger)
        {
            Debug.LogError($"[Vila Queimada] '{caminho}' precisa de MeshCollider ativo, com mesh e sem trigger.");
            return;
        }

        Physics.SyncTransforms();
        Bounds limites = mesh.bounds;
        List<Vector2> grade = CriarGrade(limites, raioAmostra);
        var chao = new List<Vector3>();
        foreach (Vector2 ponto in grade)
        {
            // Descarta pontos fora da projeção real do mesh, mesmo dentro de seus bounds.
            if (AcharBase(mesh, limites, ponto, out _) && AcharChao(pedra, limites, ponto, out float altura))
                chao.Add(new Vector3(ponto.x, altura, ponto.y));
        }

        if (!AjustarPlano(chao, out Vector3 normal) ||
            !MedirVao(pedra, mesh, grade, out float vaoAntes, out _))
        {
            Debug.LogError("[Vila Queimada] Amostras insuficientes de chão/base ou plano degenerado; pedra preservada.", pedra);
            return;
        }

        normal = Vector3.RotateTowards(Vector3.up, normal, 25f * Mathf.Deg2Rad, 0f).normalized;
        float inclinacao = Vector3.Angle(Vector3.up, normal);
        Vector3 posicaoOriginal = pedra.position;
        Quaternion rotacaoOriginal = pedra.rotation;
        float yaw = pedra.eulerAngles.y;

        // A ordem Z-X-Y dos ângulos da Unity permite manter exatamente o yaw atual.
        Vector3 normalLocal = Quaternion.Inverse(Quaternion.Euler(0f, yaw, 0f)) * normal;
        float roll = Mathf.Asin(Mathf.Clamp(-normalLocal.x, -1f, 1f)) * Mathf.Rad2Deg;
        float pitch = Mathf.Atan2(normalLocal.z, normalLocal.y) * Mathf.Rad2Deg;
        Quaternion rotacao = Quaternion.Euler(pitch, yaw, roll);
        Quaternion delta = rotacao * Quaternion.Inverse(rotacaoOriginal);

        Undo.RecordObject(pedra, Grupo);
        pedra.SetPositionAndRotation(limites.center + delta * (posicaoOriginal - limites.center), rotacao);
        Physics.SyncTransforms();

        // Recalcula o contorno após girar; raios ascendentes atingem a face inferior do mesh.
        grade = CriarGrade(mesh.bounds, raioAmostra);
        if (!MedirVao(pedra, mesh, grade, out float vaoInclinado, out int amostras))
        {
            RestaurarPedra(pedra, posicaoOriginal, rotacaoOriginal);
            Debug.LogError("[Vila Queimada] Sem cobertura suficiente após inclinar; posição e rotação restauradas.", pedra);
            return;
        }

        float descida = Mathf.Max(0f, vaoInclinado + folga);
        pedra.position += Vector3.down * descida;
        Physics.SyncTransforms();
        if (!MedirVao(pedra, mesh, grade, out float vaoDepois, out _) || vaoDepois > 0.001f)
        {
            RestaurarPedra(pedra, posicaoOriginal, rotacaoOriginal);
            Debug.LogError("[Vila Queimada] Falha na conferência final; posição e rotação restauradas.", pedra);
            return;
        }

        RegistrarPrefab(pedra);
        EditorSceneManager.MarkSceneDirty(pedra.gameObject.scene);
        Debug.Log($"[Vila Queimada] Pedra assentada ({amostras} amostras): vão máximo antes {vaoAntes:F3} m, " +
            $"após inclinar {vaoInclinado:F3} m, depois {vaoDepois:F3} m; " +
            $"inclinação aplicada {inclinacao:F2}° (limite 25°), yaw {yaw:F2}°, descida {descida:F3} m.", pedra);
    }

    static List<Vector2> CriarGrade(Bounds limites, float raio)
    {
        // Raio relativo aos semieixos dos bounds: 0,9 cobre 90% do contorno XZ.
        // Assim a grade acompanha o tamanho da pedra, evitando a borda exata do mesh.
        float fracao = Mathf.Min(raio, 0.99f);
        float rx = limites.extents.x * fracao;
        float rz = limites.extents.z * fracao;
        var pontos = new List<Vector2>(25);
        for (int x = 0; x < 5; x++)
        for (int z = 0; z < 5; z++)
            pontos.Add(new Vector2(limites.center.x + (x - 2) * rx / 2f,
                limites.center.z + (z - 2) * rz / 2f));
        return pontos;
    }

    static bool AcharChao(Transform pedra, Bounds limites, Vector2 ponto, out float altura)
    {
        float margem = Mathf.Max(10f, limites.size.y * 2f);
        Vector3 origem = new Vector3(ponto.x, limites.max.y + margem, ponto.y);
        RaycastHit[] hits = Physics.RaycastAll(origem, Vector3.down, limites.size.y + margem * 2f,
            Physics.AllLayers, QueryTriggerInteraction.Ignore);
        float distancia = float.PositiveInfinity;
        altura = 0f;
        foreach (RaycastHit hit in hits)
        {
            Transform alvo = hit.collider.transform;
            if (alvo == pedra || alvo.IsChildOf(pedra) || hit.collider.gameObject.scene != pedra.gameObject.scene)
                continue;
            if (hit.distance < distancia)
            {
                distancia = hit.distance;
                altura = hit.point.y;
            }
        }
        return !float.IsPositiveInfinity(distancia);
    }

    static bool MedirVao(Transform pedra, MeshCollider mesh, List<Vector2> grade, out float maior, out int quantidade)
    {
        Bounds limites = mesh.bounds;
        maior = float.NegativeInfinity;
        quantidade = 0;
        foreach (Vector2 ponto in grade)
        {
            if (!AcharBase(mesh, limites, ponto, out RaycastHit basePedra))
                continue;
            if (!AcharChao(pedra, limites, ponto, out float chao))
                return false;
            maior = Mathf.Max(maior, basePedra.point.y - chao);
            quantidade++;
        }
        return quantidade >= 3;
    }

    static bool AcharBase(MeshCollider mesh, Bounds limites, Vector2 ponto, out RaycastHit hit)
    {
        float margem = Mathf.Max(10f, limites.size.y * 2f);
        var raio = new Ray(new Vector3(ponto.x, limites.min.y - margem, ponto.y), Vector3.up);
        // Collider.Raycast consulta somente a pedra, sem alterar o estado global de backfaces.
        return mesh.Raycast(raio, out hit, limites.size.y + margem * 2f);
    }

    static bool AjustarPlano(List<Vector3> pontos, out Vector3 normal)
    {
        normal = Vector3.up;
        if (pontos.Count < 3)
            return false;

        // Centralizar as coordenadas evita perda de precisão longe da origem do mundo.
        double mx = 0, my = 0, mz = 0;
        foreach (Vector3 p in pontos) { mx += p.x; my += p.y; mz += p.z; }
        mx /= pontos.Count; my /= pontos.Count; mz /= pontos.Count;
        double xx = 0, xz = 0, zz = 0, xy = 0, zy = 0;
        foreach (Vector3 p in pontos)
        {
            double x = p.x - mx, y = p.y - my, z = p.z - mz;
            xx += x * x; xz += x * z; zz += z * z;
            xy += x * y; zy += z * y;
        }
        double determinante = xx * zz - xz * xz;
        if (xx <= 0 || zz <= 0 || determinante <= 1e-8 * xx * zz)
            return false;
        double a = (xy * zz - zy * xz) / determinante;
        double b = (zy * xx - xy * xz) / determinante;
        normal = new Vector3((float)-a, 1f, (float)-b).normalized;
        return true;
    }

    static void RestaurarPedra(Transform pedra, Vector3 posicao, Quaternion rotacao)
    {
        pedra.SetPositionAndRotation(posicao, rotacao);
        Physics.SyncTransforms();
    }

    static Transform Encontrar(string caminho)
    {
        // Restringe a busca à cena ativa e também encontra objetos inativos.
        string[] partes = caminho.Split('/');
        foreach (GameObject raiz in SceneManager.GetActiveScene().GetRootGameObjects())
        {
            if (raiz.name != partes[0])
                continue;
            return partes.Length == 1 ? raiz.transform : raiz.transform.Find(caminho.Substring(partes[0].Length + 1));
        }
        return null;
    }

    static bool ValidarCena()
    {
        if (EditorApplication.isPlaying || EditorApplication.isPlayingOrWillChangePlaymode)
        {
            Debug.LogError("[Vila Queimada] Saia do Play antes de executar a correção.");
            return false;
        }
        if (SceneManager.GetActiveScene().path != Cena || PrefabStageUtility.GetCurrentPrefabStage() != null)
        {
            Debug.LogError($"[Vila Queimada] Abra a cena '{Cena}' como cena ativa, fora do modo Prefab.");
            return false;
        }
        return true;
    }

    static void RegistrarPrefab(UnityEngine.Object objeto)
    {
        if (PrefabUtility.IsPartOfPrefabInstance(objeto))
            PrefabUtility.RecordPrefabInstancePropertyModifications(objeto);
    }
}
#endif
