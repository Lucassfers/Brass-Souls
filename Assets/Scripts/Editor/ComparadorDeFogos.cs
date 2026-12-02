using System;
using System.IO;
using System.Reflection;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class ComparadorDeFogos
{
    private const string PastaCFXR = "Assets/Addons/JMO Assets/Cartoon FX Remaster/CFXR Prefabs/Fire/";
    private const string PastaPolygonal = "Assets/Addons/Polygonal Particles/Assets/Prefabs/Fire/";
    private const string PastaLowPoly = "Assets/Addons/Low Poly Fire Particles/Prefabs/";
    private const string Cena = "Assets/Scenes/Testes/Comparar_Fogos.unity";

    private struct Candidato
    {
        public string Nome, Caminho;
        public Candidato(string nome, string caminho) { Nome = nome; Caminho = caminho; }
    }

    [MenuItem("Tools/Brass Souls/VFX/Montar comparação de fogos")]
    private static void Montar()
    {
        if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;

        var fileiras = new[]
        {
            new[] {
                new Candidato("ATUAL: Fogo 1", AssetDatabase.GUIDToAssetPath("cc46b771562eb3e4793292607fc3f72b")),
                new Candidato("ATUAL: Fogo 2", AssetDatabase.GUIDToAssetPath("10c4920ca2e71004db91ab714d902b66")),
                new Candidato("CFXR: Fire", PastaCFXR + "CFXR Fire.prefab"),
                new Candidato("CFXR: Fire Plain", PastaCFXR + "CFXR Fire Plain.prefab"),
                new Candidato("CFXR: Fire Crisp", PastaCFXR + "CFXR Fire Crisp.prefab"),
                new Candidato("CFXR: Fire (circle)", PastaCFXR + "Variants/CFXR Fire (circle).prefab"),
                new Candidato("CFXR: Flame", PastaCFXR + "CFXR Flame.prefab"),
                new Candidato("CFXR: Flame Plain", PastaCFXR + "CFXR Flame Plain.prefab"),
                new Candidato("CFXR: Flame Crisp", PastaCFXR + "CFXR Flame Crisp.prefab"),
                new Candidato("CFXR: Flame (calm)", PastaCFXR + "Variants/CFXR Flame (calm).prefab"),
                new Candidato("CFXR: Flame Crisp (calm)", PastaCFXR + "Variants/CFXR Flame Crisp (calm).prefab"),
                new Candidato("CFXR: Flame (unstable)", PastaCFXR + "Variants/CFXR Flame (unstable).prefab")
            },
            new[] {
                new Candidato("Polygonal: Fire01", PastaPolygonal + "Fire01.prefab"),
                new Candidato("Polygonal: Fire02", PastaPolygonal + "Fire02.prefab"),
                new Candidato("Polygonal: Fire03", PastaPolygonal + "Fire03.prefab"),
                new Candidato("Polygonal: Flame", PastaPolygonal + "Flame.prefab"),
                new Candidato("Low Poly: Yellow-FireWood", PastaLowPoly + "Yellow-FireWood.prefab"),
                new Candidato("Low Poly: Blue-FireWood", PastaLowPoly + "Blue-FireWood.prefab"),
                new Candidato("SimpleFX: FX_Fire", "Assets/Addons/SimpleFX/Prefabs/FX_Fire.prefab"),
                new Candidato("48 Effects: Flame", "Assets/Addons/48 Particle Effect Pack/Effect/Flame.prefab"),
                new Candidato("48 Effects: Flame2", "Assets/Addons/48 Particle Effect Pack/Effect/Flame2.prefab"),
                new Candidato("48 Effects: FlameEmission", "Assets/Addons/48 Particle Effect Pack/Effect/FlameEmission.prefab"),
                new Candidato("Sherbbs: Ground Embers", "Assets/Addons/Sherbbs Particle Collection/Particles/Atmosphere/Ground Embers.prefab")
            }
        };

        var cena = EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);
        var chao = GameObject.CreatePrimitive(PrimitiveType.Plane);
        chao.name = "Chão";
        chao.transform.localScale = new Vector3(6, 1, 3);
        AplicarMaterial(chao, "Assets/Synty/PolygonGeneric/Materials/Generic_Dirt.mat");

        var luz = UnityEngine.Object.FindFirstObjectByType<Light>();
        if (luz != null)
        {
            luz.intensity = 0.6f;
            luz.color = new Color(1f, 0.83f, 0.68f);
            luz.transform.rotation = Quaternion.Euler(35, -35, 0);
        }

        int numero = 0;
        for (int linha = 0; linha < fileiras.Length; linha++)
        {
            for (int coluna = 0; coluna < fileiras[linha].Length; coluna++)
            {
                var candidato = fileiras[linha][coluna];
                string rotulo = string.Format("{0:00}  {1}", ++numero, candidato.Nome);
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(candidato.Caminho);
                if (prefab == null)
                {
                    Debug.LogWarning("Comparador de fogos: prefab ausente para " + rotulo + ": " + candidato.Caminho);
                    continue;
                }

                var posicao = new Vector3((coluna - 5.5f) * 3f, 0, linha == 0 ? 2.5f : -2.5f);
                var instancia = (GameObject)PrefabUtility.InstantiatePrefab(prefab, cena);
                instancia.name = rotulo;
                instancia.transform.position = posicao;
                PrepararEfeito(instancia);
                CriarLenha(posicao);
                CriarRotulo(rotulo, posicao + Vector3.up * 2.2f);
            }
        }

        var camera = Camera.main;
        if (camera != null)
        {
            camera.transform.position = new Vector3(0, 15, -39);
            camera.transform.LookAt(new Vector3(0, 1, 0));
            camera.fieldOfView = 50;
            camera.farClipPlane = 200;
        }

        Directory.CreateDirectory("Assets/Scenes/Testes");
        AssetDatabase.Refresh();
        if (!EditorSceneManager.SaveScene(cena, Cena))
            Debug.LogError("Comparador de fogos: não foi possível salvar a cena em " + Cena);
    }

    private static void PrepararEfeito(GameObject instancia)
    {
        foreach (var particulas in instancia.GetComponentsInChildren<ParticleSystem>(true))
        {
            var main = particulas.main;
            main.loop = true;
            main.playOnAwake = true;
            main.stopAction = ParticleSystemStopAction.None;
        }

        foreach (var componente in instancia.GetComponentsInChildren<MonoBehaviour>(true))
        {
            if (componente == null) continue;
            var tipo = componente.GetType();
            const BindingFlags flags = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
            var campo = tipo.GetField("clearBehavior", flags);
            var propriedade = tipo.GetProperty("clearBehavior", flags);
            Type tipoValor = campo != null ? campo.FieldType : propriedade != null ? propriedade.PropertyType : null;
            if (tipoValor != null && tipoValor.IsEnum && Array.IndexOf(Enum.GetNames(tipoValor), "None") >= 0)
            {
                var nenhum = Enum.Parse(tipoValor, "None");
                if (campo != null) campo.SetValue(componente, nenhum);
                else if (propriedade.CanWrite) propriedade.SetValue(componente, nenhum, null);
                else componente.enabled = false;
            }
            if (tipo.Name == "csDestroyEffect") componente.enabled = false;
        }
    }

    private static void CriarLenha(Vector3 posicao)
    {
        var monte = new GameObject("Monte de lenha");
        monte.transform.position = posicao;
        for (int i = 0; i < 3; i++)
        {
            var lenha = GameObject.CreatePrimitive(PrimitiveType.Cube);
            lenha.name = "Lenha " + (i + 1);
            lenha.transform.SetParent(monte.transform, false);
            lenha.transform.localPosition = new Vector3(0, 0.07f + i * 0.06f, 0);
            lenha.transform.localRotation = Quaternion.Euler(0, i * 60, 0);
            lenha.transform.localScale = new Vector3(0.6f, 0.12f, 0.12f);
            AplicarMaterial(lenha, "Assets/Art/Models/Vilarejo/Materiais/M_Vil_Madeira.mat");
        }
    }

    private static void CriarRotulo(string texto, Vector3 posicao)
    {
        var objeto = new GameObject("Rótulo " + texto);
        objeto.transform.position = posicao;
        var rotulo = objeto.AddComponent<TextMeshPro>();
        rotulo.text = texto;
        rotulo.fontSize = 3;
        rotulo.alignment = TextAlignmentOptions.Center;
        rotulo.color = new Color(1, 0.95f, 0.8f);
        rotulo.enableWordWrapping = true;
        rotulo.rectTransform.sizeDelta = new Vector2(2.8f, 1.2f);
    }

    private static void AplicarMaterial(GameObject objeto, string caminho)
    {
        var material = AssetDatabase.LoadAssetAtPath<Material>(caminho);
        if (material != null) objeto.GetComponent<Renderer>().sharedMaterial = material;
        else Debug.LogWarning("Comparador de fogos: material ausente: " + caminho);
    }
}
