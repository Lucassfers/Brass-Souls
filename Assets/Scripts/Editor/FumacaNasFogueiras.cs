using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

public static class FumacaNasFogueiras
{
    private const string CenaAlvo = "Assets/Scenes/Scene_World_02.unity";
    private const string MaterialOrigem = "Assets/Art/Models/Vilarejo/Materiais/Fumaca_Incendio_Volume.mat";
    private const string MaterialDestino = "Assets/Art/Models/Vilarejo/Materiais/Fumaca_Fogueira_Volume.mat";
    private const string NomeFumaca = "Fumaça volumétrica";
    private const string NomeUndo = "Fumaça volumétrica nas fogueiras";

    public sealed class Ajuste
    {
        public Vector3 tamanhoBraseiro = new(1.8f, 4.5f, 1.8f);
        public Vector3 tamanhoFogueira = new(2f, 5.5f, 2f);
        public Vector3 tamanhoResidual = new(1.4f, 4f, 1.4f);
        public float alturaBase = 0.75f;
        public Dictionary<string, float> floats;
        public Dictionary<string, Color> cores;
    }

    public static Ajuste Padrao = new()
    {
        // A fumaça nasce acima da ponta da chama e aparece aos poucos (zona do chapéu com densidade 0), sem o anel de chaminé herdado da caldeira.
        floats = new Dictionary<string, float>
        {
            { "_MouthRadius", 0f },
            { "_RingRadius", 0f },
            { "_RingMergeStart", 0f },
            { "_RingMergeEnd", 0.9f },
            { "_CapBrimHeight", 0f },
            { "_CapTipHeight", 0f },
            { "_CapRadius", 0.001f },
            { "_CapZoneDensity", 0f },
            { "_CapZoneErode", 0.35f },
            { "_RadiusBottom", 0.14f },
            { "_RadiusTop", 0.5f },
            { "_SpreadPower", 0.6f },
            { "_Density", 16f },
            { "_NoiseAmount", 1.4f },
            { "_Cutoff", 0.5f },
            { "_Softness", 0.12f },
            { "_HeightErode", 1.1f },
            { "_HeightErodeStart", 0.1f },
            { "_TopFade", 0.25f },
            { "_TopThin", 0.35f },
            { "_RiseSpeed", 0.6f },
            { "_PuffScale", 2.2f },
            { "_Sway", 0.35f },
            { "_Wobble", 0.06f },
            { "_NearFadeStart", 0.15f },
            { "_NearFadeEnd", 0.5f },
            { "_FullQualityDistance", 12f },
            { "_MinSteps", 16f },
            { "_StepCount", 28f },
            { "_GlowFalloff", 14f }
        },
        cores = new Dictionary<string, Color>
        {
            { "_LitColor", new Color(0.68f, 0.66f, 0.64f, 1f) },
            { "_MidColor", new Color(0.48f, 0.46f, 0.45f, 1f) },
            { "_ShadowColor", new Color(0.26f, 0.25f, 0.26f, 1f) },
            { "_GlowColor", new Color(0.25f, 0.1f, 0.03f, 1f) },
            // _Lean é um vetor de vento no shader; SetColor grava o mesmo Vector4.
            { "_Lean", new Color(0.3f, 0.1f, 0f, 0f) }
        }
    };

    [MenuItem("Tools/Brass Souls/VFX/Fumaça volumétrica nas fogueiras")]
    private static void Menu()
    {
        Aplicar(Padrao);
    }

    public static void Aplicar(Ajuste a)
    {
        Scene cena = SceneManager.GetActiveScene();
        if (cena.path != CenaAlvo)
        {
            Debug.LogError("A cena ativa deve ser " + CenaAlvo + ". Nenhuma alteração foi feita.");
            return;
        }
        if (a == null)
        {
            Debug.LogError("Informe um ajuste para a fumaça das fogueiras.");
            return;
        }

        Mesh cubo = Resources.GetBuiltinResource<Mesh>("Cube.fbx");
        if (cubo == null)
        {
            Debug.LogError("Não foi possível carregar a malha Cube.fbx.");
            return;
        }

        Undo.IncrementCurrentGroup();
        int grupo = Undo.GetCurrentGroup();
        Undo.SetCurrentGroupName(NomeUndo);
        try
        {
            Material material = ObterMaterial(a);
            if (material == null) return;

            // Captura os fogos antes de criar irmãos na hierarquia.
            var fogos = new List<Transform>();
            foreach (GameObject raiz in cena.GetRootGameObjects())
                foreach (Transform candidato in raiz.GetComponentsInChildren<Transform>(false))
                    if (candidato.name == "Fogo CFXR" && candidato.gameObject.activeInHierarchy)
                        fogos.Add(candidato);

            var usados = new HashSet<Transform>();
            int braseiros = 0, fogueiras = 0, residuais = 0;
            foreach (Transform fogo in fogos)
            {
                Transform pai = fogo.parent;
                Vector3 tamanho;
                if (pai != null && pai.name.StartsWith("Socket_Fogo", StringComparison.Ordinal))
                {
                    tamanho = a.tamanhoBraseiro;
                    braseiros++;
                }
                else if (pai != null && pai.name == "Fogueira")
                {
                    tamanho = a.tamanhoFogueira;
                    fogueiras++;

                    Transform fumacaAntiga = pai.Find("Fumaca");
                    if (fumacaAntiga != null && fumacaAntiga.GetComponent<ParticleSystem>() != null)
                    {
                        // A fumaça antiga da Synty seria duplicada pela volumétrica.
                        Undo.RecordObject(fumacaAntiga.gameObject, NomeUndo);
                        fumacaAntiga.gameObject.SetActive(false);
                        PrefabUtility.RecordPrefabInstancePropertyModifications(fumacaAntiga.gameObject);
                    }
                }
                else
                {
                    tamanho = a.tamanhoResidual;
                    residuais++;
                }

                Transform smoke = fogo.Find("Smoke");
                if (smoke != null && smoke.GetComponent<ParticleSystem>() != null)
                {
                    Undo.RecordObject(smoke.gameObject, NomeUndo);
                    smoke.gameObject.SetActive(false);
                    PrefabUtility.RecordPrefabInstancePropertyModifications(smoke.gameObject);
                }

                Transform fumaca = EncontrarIrmao(fogo, cena, a.alturaBase, usados);
                if (fumaca == null)
                {
                    var novo = new GameObject(NomeFumaca);
                    Undo.RegisterCreatedObjectUndo(novo, NomeUndo);
                    fumaca = novo.transform;
                    if (pai != null) Undo.SetTransformParent(fumaca, pai, NomeUndo);
                }
                usados.Add(fumaca);

                Undo.RecordObject(fumaca, NomeUndo);
                fumaca.SetPositionAndRotation(
                    fogo.position + Vector3.up * (a.alturaBase + tamanho.y * 0.5f),
                    Quaternion.identity);
                Vector3 escalaPai = pai != null ? pai.lossyScale : Vector3.one;
                fumaca.localScale = new Vector3(
                    DividirEscala(tamanho.x, escalaPai.x),
                    DividirEscala(tamanho.y, escalaPai.y),
                    DividirEscala(tamanho.z, escalaPai.z));
                PrefabUtility.RecordPrefabInstancePropertyModifications(fumaca);

                Undo.RecordObject(fumaca.gameObject, NomeUndo);
                fumaca.gameObject.SetActive(true);
                PrefabUtility.RecordPrefabInstancePropertyModifications(fumaca.gameObject);

                MeshFilter filtro = fumaca.GetComponent<MeshFilter>();
                if (filtro == null) filtro = Undo.AddComponent<MeshFilter>(fumaca.gameObject);
                Undo.RecordObject(filtro, NomeUndo);
                filtro.sharedMesh = cubo;
                PrefabUtility.RecordPrefabInstancePropertyModifications(filtro);

                MeshRenderer renderer = fumaca.GetComponent<MeshRenderer>();
                if (renderer == null) renderer = Undo.AddComponent<MeshRenderer>(fumaca.gameObject);
                Undo.RecordObject(renderer, NomeUndo);
                renderer.sharedMaterial = material;
                renderer.enabled = true;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                renderer.lightProbeUsage = LightProbeUsage.Off;
                renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
                PrefabUtility.RecordPrefabInstancePropertyModifications(renderer);

                // O volume não deve interferir na física, inclusive ao reaproveitar um cubo.
                foreach (Collider collider in fumaca.GetComponents<Collider>())
                    Undo.DestroyObjectImmediate(collider);
            }

            EditorSceneManager.MarkSceneDirty(cena);
            Debug.Log($"Fumaça volumétrica aplicada a {fogos.Count} fogos: " +
                $"{braseiros} braseiros, {fogueiras} fogueiras e {residuais} residuais.");
        }
        finally
        {
            Undo.CollapseUndoOperations(grupo);
        }
    }

    private static Material ObterMaterial(Ajuste a)
    {
        Material material = AssetDatabase.LoadAssetAtPath<Material>(MaterialDestino);
        if (material == null)
        {
            Material origem = AssetDatabase.LoadAssetAtPath<Material>(MaterialOrigem);
            if (origem == null)
            {
                Debug.LogError("Material de origem não encontrado: " + MaterialOrigem);
                return null;
            }

            // A cópia preserva a textura _PuffTex e as demais propriedades da origem.
            material = new Material(origem);
            AssetDatabase.CreateAsset(material, MaterialDestino);
            Undo.RegisterCreatedObjectUndo(material, NomeUndo);
        }

        Undo.RecordObject(material, NomeUndo);
        if (a.floats != null)
            foreach (KeyValuePair<string, float> valor in a.floats)
                material.SetFloat(valor.Key, valor.Value);
        if (a.cores != null)
            foreach (KeyValuePair<string, Color> cor in a.cores)
                material.SetColor(cor.Key, cor.Value);
        EditorUtility.SetDirty(material);
        AssetDatabase.SaveAssetIfDirty(material);
        return material;
    }

    private static Transform EncontrarIrmao(Transform fogo, Scene cena, float alturaBase,
        HashSet<Transform> usados)
    {
        Transform melhor = null;
        float menorDistancia = 1f;
        if (fogo.parent != null)
        {
            foreach (Transform candidato in fogo.parent)
                Considerar(candidato);
        }
        else
        {
            foreach (GameObject raiz in cena.GetRootGameObjects())
                Considerar(raiz.transform);
        }
        return melhor;

        void Considerar(Transform candidato)
        {
            if (candidato.name != NomeFumaca || usados.Contains(candidato)) return;

            // O centro fica acima de 1 m: também compara a base com a origem da chama.
            // Usa o tamanho existente para permitir reajustar a altura sem duplicar volumes.
            Vector3 origemChama = candidato.TransformPoint(Vector3.down * 0.5f)
                - Vector3.up * alturaBase;
            float distancia = Mathf.Min((candidato.position - fogo.position).sqrMagnitude,
                (origemChama - fogo.position).sqrMagnitude);
            if (distancia >= menorDistancia) return;
            menorDistancia = distancia;
            melhor = candidato;
        }
    }

    private static float DividirEscala(float tamanho, float escalaPai)
    {
        return Mathf.Approximately(escalaPai, 0f) ? tamanho : tamanho / escalaPai;
    }
}
