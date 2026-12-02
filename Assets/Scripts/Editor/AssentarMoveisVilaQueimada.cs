#if UNITY_EDITOR
using System;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class AssentarMoveisVilaQueimada
{
    const string Grupo = "Assentar mesa e cadeira";
    const string Vila = "História da Demo/Vila Queimada/";
    const float Passo = 0.01f;
    const float LimiteVelocidade = 0.02f;

    sealed class Movel
    {
        public Transform Transform;
        public Mesh Mesh;
        public Vector3 PosicaoOriginal;
        public Quaternion RotacaoOriginal;
        public Vector3 InicioQueda;
        public float ChaoInicial;
        public Rigidbody Corpo;
        public MeshCollider Casco;
    }

    [MenuItem("Tools/Brass Souls/Cena/Assentar mesa e cadeira da Vila Queimada")]
    // A cadeira cai do lado oposto aos "Frascos abandonados" e ao "Vestigio de Eter" (a nordeste da mesa), para nao cobrir os itens da historia.
    static void Menu() => Assentar(seed: 7, direcaoCadeira: new Vector3(-1f, 0f, -1f));

    public static void Assentar(int seed, Vector3? direcaoCadeira = null)
    {
        Scene cena = SceneManager.GetActiveScene();
        if (EditorApplication.isPlayingOrWillChangePlaymode || Application.isPlaying ||
            cena.name != "Scene_World_02" || !cena.isLoaded ||
            PrefabStageUtility.GetCurrentPrefabStage() != null)
        {
            Debug.LogError("[Vila Queimada] Ative Scene_World_02, fora do Play e do modo Prefab.");
            return;
        }

        Movel[] moveis;
        try
        {
            moveis = new[] { Encontrar(cena, "SM_Gen_Prop_Table_01"),
                Encontrar(cena, "SM_Gen_Prop_Chair_01") };
            // Physics.Simulate atua globalmente: não permite mover corpos de outras tarefas.
            foreach (Rigidbody corpo in UnityEngine.Object.FindObjectsByType<Rigidbody>(FindObjectsSortMode.None))
                if (corpo.gameObject.activeInHierarchy && !corpo.isKinematic)
                    throw new InvalidOperationException($"Rigidbody dinâmico preexistente: '{corpo.name}'. " +
                        "A simulação exige que os demais colliders sejam estáticos ou cinemáticos.");
            foreach (ArticulationBody corpo in UnityEngine.Object.FindObjectsByType<ArticulationBody>(FindObjectsSortMode.None))
                if (corpo.gameObject.activeInHierarchy)
                    throw new InvalidOperationException($"ArticulationBody preexistente: '{corpo.name}'. " +
                        "A simulação global poderia alterar outros objetos.");
        }
        catch (Exception erro)
        {
            Debug.LogError($"[Vila Queimada] {erro.Message}");
            return;
        }

        SimulationMode modoOriginal = Physics.simulationMode;
        Undo.IncrementCurrentGroup();
        int grupo = Undo.GetCurrentGroup();
        Undo.SetCurrentGroupName(Grupo);
        bool concluiu = false;
        try
        {
            foreach (Movel movel in moveis)
                Undo.RecordObject(movel.Transform, Grupo);

            Physics.SyncTransforms();
            Movel mesa = moveis[0];
            Movel cadeira = moveis[1];
            Vector3 posMesa = mesa.PosicaoOriginal;
            mesa.ChaoInicial = AcharChao(posMesa, moveis, cena);
            posMesa.y = mesa.ChaoInicial + 0.05f;
            mesa.Transform.SetPositionAndRotation(posMesa, Quaternion.Euler(0f, 25f, 0f));

            Vector3 direcao = direcaoCadeira.HasValue
                ? new Vector3(direcaoCadeira.Value.x, 0f, direcaoCadeira.Value.z)
                : cadeira.PosicaoOriginal - mesa.PosicaoOriginal;
            direcao.y = 0f;
            if (direcao.sqrMagnitude < 0.0001f)
                direcao = new Vector3(2.1f, 0f, 1.3f);
            Vector3 posCadeira = posMesa + direcao.normalized * 0.9f;
            cadeira.ChaoInicial = AcharChao(posCadeira, moveis, cena);
            posCadeira.y = cadeira.ChaoInicial + 0.6f;
            // Uma fonte local de aleatoriedade preserva UnityEngine.Random.state.
            float yaw = Quaternion.LookRotation(direcao).eulerAngles.y +
                (float)new System.Random(seed).NextDouble() * 30f - 15f;
            cadeira.Transform.SetPositionAndRotation(posCadeira, Quaternion.Euler(55f, yaw, 10f));

            Physics.simulationMode = SimulationMode.Script;
            for (int i = 0; i < moveis.Length; i++)
            {
                Movel movel = moveis[i];
                movel.InicioQueda = movel.Transform.position;
                // Componentes temporários não entram no Undo nem permanecem no prefab.
                movel.Casco = movel.Transform.gameObject.AddComponent<MeshCollider>();
                movel.Casco.convex = true;
                movel.Casco.sharedMesh = movel.Mesh;
                movel.Corpo = movel.Transform.gameObject.AddComponent<Rigidbody>();
                movel.Corpo.mass = i == 0 ? 15f : 4f;
                movel.Corpo.interpolation = RigidbodyInterpolation.None;
                movel.Corpo.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
                movel.Corpo.useGravity = true;
            }
            Physics.SyncTransforms();

            int quietos = 0;
            int passos = 0;
            for (; passos < 600 && quietos < 30; passos++)
            {
                Physics.Simulate(Passo);
                bool ambosQuietos = true;
                foreach (Movel movel in moveis)
                {
                    Vector3 posicao = movel.Corpo.position;
                    float chao = AcharChao(posicao, moveis, cena);
                    if (posicao.y < chao - 0.3f ||
                        Vector3.Distance(posicao, movel.InicioQueda) > 3f)
                        throw new InvalidOperationException($"'{movel.Transform.name}' atravessou o chão " +
                            "ou se afastou mais de 3 m da posição inicial de queda.");
                    ambosQuietos &= movel.Corpo.linearVelocity.sqrMagnitude < LimiteVelocidade * LimiteVelocidade &&
                        movel.Corpo.angularVelocity.sqrMagnitude < LimiteVelocidade * LimiteVelocidade;
                }
                quietos = ambosQuietos ? quietos + 1 : 0;
            }

            // Confere o objetivo visual antes de aceitar o resultado da física.
            if (Vector3.Angle(mesa.Transform.up, Vector3.up) > 20f ||
                Vector3.Angle(cadeira.Transform.up, Vector3.up) < 45f)
                throw new InvalidOperationException("A física não deixou a mesa em pé e a cadeira tombada.");

            Physics.SyncTransforms();
            foreach (Movel movel in moveis)
                RegistrarResultado(movel, moveis, cena);
            if (quietos < 30)
                Debug.LogWarning("[Vila Queimada] Limite de 600 passos atingido antes de 30 passos consecutivos de repouso.");
            Debug.Log($"[Vila Queimada] Simulação: {passos} passos de {Passo:F2} s; seed {seed}.");
            concluiu = true;
        }
        catch (Exception erro)
        {
            Debug.LogError($"[Vila Queimada] Assentamento cancelado; poses originais restauradas. {erro.Message}");
        }
        finally
        {
            // Cada limpeza tem seu próprio finally para não impedir a próxima em caso de erro.
            try
            {
                try { RemoverTemporarios(moveis[0]); }
                finally { RemoverTemporarios(moveis[1]); }
            }
            finally
            {
                Physics.simulationMode = modoOriginal;
                try
                {
                    foreach (Movel movel in moveis)
                    {
                        if (!concluiu)
                            movel.Transform.SetPositionAndRotation(movel.PosicaoOriginal, movel.RotacaoOriginal);
                        PrefabUtility.RecordPrefabInstancePropertyModifications(movel.Transform);
                    }
                }
                finally
                {
                    Physics.SyncTransforms();
                    // Fecha os registros dos transforms antes de acrescentar componentes via Undo.
                    Undo.FlushUndoRecordObjects();
                    Undo.CollapseUndoOperations(grupo);
                    EditorSceneManager.MarkSceneDirty(cena);
                }
            }
        }

        if (!concluiu)
            return;

        try
        {
            foreach (Movel movel in moveis)
            {
                if (movel.Transform.GetComponentInChildren<Collider>(true) != null)
                    continue;
                BoxCollider caixa = Undo.AddComponent<BoxCollider>(movel.Transform.gameObject);
                // Usa os bounds locais da malha; o transform aplica escala e rotação.
                Undo.RecordObject(caixa, Grupo);
                caixa.center = movel.Mesh.bounds.center;
                caixa.size = movel.Mesh.bounds.size;
                PrefabUtility.RecordPrefabInstancePropertyModifications(caixa);
            }
            Debug.Log("[Vila Queimada] Mesa e cadeira assentadas, com colliders permanentes. Cena alterada, sem salvar.");
        }
        finally
        {
            Physics.SyncTransforms();
            Undo.CollapseUndoOperations(grupo);
            EditorSceneManager.MarkSceneDirty(cena);
        }
    }

    static Movel Encontrar(Scene cena, string nome)
    {
        string caminho = Vila + nome;
        Transform alvo = null;
        foreach (GameObject raiz in cena.GetRootGameObjects())
        {
            if (raiz.name != "História da Demo")
                continue;
            Transform encontrado = raiz.transform.Find("Vila Queimada/" + nome);
            if (encontrado == null)
                continue;
            if (alvo != null)
                throw new InvalidOperationException($"Caminho duplicado: '{caminho}'.");
            alvo = encontrado;
        }
        MeshFilter filtro = alvo != null ? alvo.GetComponent<MeshFilter>() : null;
        if (filtro == null || filtro.sharedMesh == null || !alvo.gameObject.activeInHierarchy)
            throw new InvalidOperationException($"Móvel ativo com MeshFilter próprio não encontrado: '{caminho}'.");
        if (alvo.GetComponentInParent<Rigidbody>() != null || alvo.GetComponentInChildren<Rigidbody>(true) != null ||
            alvo.GetComponentInParent<ArticulationBody>() != null || alvo.GetComponentInChildren<ArticulationBody>(true) != null)
            throw new InvalidOperationException($"'{caminho}' já pertence a um corpo físico; componentes preservados.");
        return new Movel { Transform = alvo, Mesh = filtro.sharedMesh,
            PosicaoOriginal = alvo.position, RotacaoOriginal = alvo.rotation };
    }

    static float AcharChao(Vector3 ponto, Movel[] moveis, Scene cena)
    {
        // A altura fixa de origem impede que um móvel já penetrado esconda o piso.
        float topo = Mathf.Max(moveis[0].PosicaoOriginal.y, moveis[1].PosicaoOriginal.y) + 20f;
        RaycastHit[] hits = Physics.RaycastAll(new Vector3(ponto.x, topo, ponto.z),
            Vector3.down, 100f, Physics.AllLayers, QueryTriggerInteraction.Ignore);
        float distancia = float.PositiveInfinity;
        float altura = 0f;
        foreach (RaycastHit hit in hits)
        {
            Transform t = hit.collider.transform;
            if (hit.collider.gameObject.scene != cena ||
                t == moveis[0].Transform || t.IsChildOf(moveis[0].Transform) ||
                t == moveis[1].Transform || t.IsChildOf(moveis[1].Transform))
                continue;
            if (hit.distance < distancia)
            {
                distancia = hit.distance;
                altura = hit.point.y;
            }
        }
        if (float.IsPositiveInfinity(distancia))
            throw new InvalidOperationException($"Chão não encontrado sob ({ponto.x:F3}, {ponto.z:F3}).");
        return altura;
    }

    static void RegistrarResultado(Movel movel, Movel[] moveis, Scene cena)
    {
        Bounds b = movel.Casco.bounds;
        Vector3[] pontos = { b.center,
            b.center + new Vector3(-b.extents.x * 0.35f, 0f, -b.extents.z * 0.35f),
            b.center + new Vector3(-b.extents.x * 0.35f, 0f, b.extents.z * 0.35f),
            b.center + new Vector3(b.extents.x * 0.35f, 0f, -b.extents.z * 0.35f),
            b.center + new Vector3(b.extents.x * 0.35f, 0f, b.extents.z * 0.35f) };
        float minimo = float.PositiveInfinity;
        int amostras = 0;
        foreach (Vector3 ponto in pontos)
        {
            // Consulta só o casco por baixo: mede a face inferior sem atingir outros objetos.
            Vector3 amostra = ponto;
            RaycastHit baseMovel = default;
            bool atingiu = false;
            for (int tentativa = 0; tentativa < 6; tentativa++)
            {
                var raio = new Ray(new Vector3(amostra.x, b.min.y - 1f, amostra.z), Vector3.up);
                if (movel.Casco.Raycast(raio, out baseMovel, b.size.y + 2f))
                {
                    atingiu = true;
                    break;
                }
                // Aproxima a amostra do centro quando ela sai da projeção do casco girado.
                amostra = Vector3.Lerp(amostra, b.center, 0.5f);
            }
            if (!atingiu)
                throw new InvalidOperationException($"Não foi possível medir os 5 pontos sob '{movel.Transform.name}'.");
            float chao = AcharChao(amostra, moveis, cena);
            minimo = Mathf.Min(minimo, baseMovel.point.y - chao);
            amostras++;
        }
        string medida = $"{minimo:F4} m";
        Debug.Log($"[Vila Queimada] {movel.Transform.name}: pos {movel.Transform.position.ToString("F3")}, " +
            $"rot {movel.Transform.eulerAngles.ToString("F2")}; vão mínimo assinado do casco convexo {medida} " +
            $"({amostras}/5 raios válidos; positivo = vão, negativo = penetração).", movel.Transform);
    }

    static void RemoverTemporarios(Movel movel)
    {
        try
        {
            if (movel.Corpo != null)
                UnityEngine.Object.DestroyImmediate(movel.Corpo);
        }
        finally
        {
            if (movel.Casco != null)
                UnityEngine.Object.DestroyImmediate(movel.Casco);
        }
    }
}
#endif
