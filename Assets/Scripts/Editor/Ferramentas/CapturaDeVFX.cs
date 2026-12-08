using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEngine;

public static class CapturaDeVFX
{
    private const int Celula = 384;
    private const int Margem = 240;
    private const int Cabecalho = 48;
    private static readonly float[] TemposCombate = { 0.03f, 0.08f, 0.15f, 0.3f, 0.5f, 0.8f, 1.2f };
    private static readonly Color Fundo = new Color(0.12f, 0.12f, 0.12f, 1f);

    [MenuItem("Tools/Brass Souls/VFX/Capturar efeitos de combate novos")]
    private static void CapturarCombateNovo()
    {
        const string pasta = "Assets/Prefabs/Visual FX/Combate/";
        const string pastaSangue = "Assets/Prefabs/Visual FX/";
        CapturarGrupo("combate_novo", new[]
        {
            pasta + "FX_Faiscas_Bloqueio.prefab",
            pasta + "FX_Impacto_Golpe.prefab",
            pasta + "FX_Impacto_Pesado.prefab",
            pasta + "FX_Alma_Escapando.prefab",
            pastaSangue + "HitBlood.prefab",
            pastaSangue + "HitBlood Critical.prefab"
        }, TemposCombate, distanciaFixa: 3.5f);
        CapturarGrupo("alma_nova", new[]
        {
            pasta + "FX_Alma_Escapando.prefab"
        }, new[] { 0.1f, 0.3f, 0.6f, 1f, 1.5f, 2.2f, 3f }, distanciaFixa: 4.5f);
    }

    [MenuItem("Tools/Brass Souls/VFX/Capturar efeitos de combate atuais")]
    private static void CapturarCombateAtual()
    {
        const string caminho = "Assets/Prefabs/World Managers/World Character Effects Manager.prefab";
        GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(caminho);
        WorldCharacterEffectsManager gerente = prefab != null
            ? prefab.GetComponentInChildren<WorldCharacterEffectsManager>(true) : null;
        if (gerente == null)
        {
            Debug.LogWarning("Captura de VFX: gerente não encontrado em " + caminho);
            return;
        }

        var serializado = new SerializedObject(gerente);
        var caminhos = new List<string>();
        foreach (string campo in new[] { "blockSparksVFX", "hitImpactVFX", "deathVFX",
                     "heavyGroundHitVFX", "parryVFX", "parryTellVFX" })
        {
            SerializedProperty propriedade = serializado.FindProperty(campo);
            string referencia = propriedade != null
                ? AssetDatabase.GetAssetPath(propriedade.objectReferenceValue) : null;
            if (string.IsNullOrEmpty(referencia))
                Debug.LogWarning("Captura de VFX: campo sem prefab: " + campo);
            else
                caminhos.Add(referencia);
        }
        CapturarGrupo("combate_atual", caminhos.ToArray(), TemposCombate);
    }

    public static void CapturarGrupo(string nomeGrupo, string[] caminhosPrefab, float[] tempos, float escala = 1f, float distanciaFixa = 0f)
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode)
            throw new InvalidOperationException("Capture os VFX fora do modo Play.");
        if (string.IsNullOrWhiteSpace(nomeGrupo) || nomeGrupo == "." || nomeGrupo == ".." ||
            nomeGrupo.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0)
            throw new ArgumentException("Informe um nome de arquivo válido para o grupo.", nameof(nomeGrupo));
        if (caminhosPrefab == null || tempos == null || tempos.Length == 0)
            throw new ArgumentException("Informe prefabs e ao menos um tempo.");
        if (!float.IsFinite(escala) || escala <= 0f)
            throw new ArgumentOutOfRangeException(nameof(escala));
        foreach (float tempo in tempos)
            if (!float.IsFinite(tempo) || tempo < 0f)
                throw new ArgumentOutOfRangeException(nameof(tempos));

        var prefabs = new List<GameObject>();
        foreach (string caminho in caminhosPrefab)
        {
            GameObject prefab = string.IsNullOrEmpty(caminho) ? null : AssetDatabase.LoadAssetAtPath<GameObject>(caminho);
            if (prefab == null)
                Debug.LogWarning("Captura de VFX: prefab inexistente, pulando: " + caminho);
            else
                prefabs.Add(prefab);
        }
        if (prefabs.Count == 0)
        {
            Debug.LogWarning("Captura de VFX: nenhum prefab válido em " + nomeGrupo);
            return;
        }

        string pasta = Path.GetFullPath(Path.Combine(Application.dataPath, "../.boss/renders/vfx"));
        Directory.CreateDirectory(pasta);
        int largura = checked(Margem + tempos.Length * Celula);
        int altura = checked(Cabecalho + prefabs.Count * Celula);
        // Reserva conservadora para texturas, leitura e codificação, antes de gerar os arquivos.
        if (new DriveInfo(Path.GetPathRoot(pasta)).AvailableFreeSpace < (long)largura * altura * 16)
            throw new IOException("Espaço insuficiente para a folha de VFX em " + pasta);

        PreviewRenderUtility preview = null;
        Texture2D folha = null;
        RenderTexture ativoAnterior = RenderTexture.active;
        try
        {
            preview = new PreviewRenderUtility();
            preview.cameraFieldOfView = 35f;
            Camera camera = preview.camera;
            camera.orthographic = false;
            camera.allowHDR = false;
            camera.allowMSAA = false;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = Fundo;
            camera.nearClipPlane = 0.01f;
            preview.ambientColor = Color.gray;
            preview.lights[0].intensity = 1f;
            preview.lights[0].transform.rotation = Quaternion.Euler(40f, 30f, 0f);
            preview.lights[1].intensity = 0.5f;

            folha = new Texture2D(largura, altura, TextureFormat.RGB24, false);
            var pixels = new Color32[largura * altura];
            Color32 fundo = Fundo;
            for (int i = 0; i < pixels.Length; i++) pixels[i] = fundo;
            folha.SetPixels32(pixels);
            Escrever(folha, "PREFAB / TEMPO", 12, 16, 18);
            for (int coluna = 0; coluna < tempos.Length; coluna++)
                Escrever(folha, tempos[coluna].ToString("0.##", CultureInfo.InvariantCulture) + " S",
                    Margem + coluna * Celula + 16, 16, 28);

            // Mede todos os prefabs antes de fixar o enquadramento comum ao grupo.
            float raioGrupo = 0f;
            if (distanciaFixa <= 0f) foreach (GameObject prefab in prefabs)
            {
                // A instanciação ocorre diretamente na preview, sem passar pela cena aberta.
                GameObject instancia = preview.InstantiatePrefabInScene(prefab);
                try
                {
                    ParticleSystem[] sistemas = PrepararInstancia(instancia, escala);
                    Simular(sistemas, 0.3f);
                    foreach (Renderer renderer in instancia.GetComponentsInChildren<Renderer>())
                    {
                        if (!renderer.enabled) continue;
                        Bounds bounds = renderer.bounds;
                        raioGrupo = Mathf.Max(raioGrupo, bounds.center.magnitude + bounds.extents.magnitude);
                    }
                }
                finally
                {
                    if (instancia != null) UnityEngine.Object.DestroyImmediate(instancia);
                }
            }
            float distancia = distanciaFixa > 0f ? distanciaFixa : Mathf.Max(3f, raioGrupo * 1.1f / Mathf.Sin(35f * Mathf.Deg2Rad * 0.5f));
            camera.transform.rotation = Quaternion.Euler(15f, 0f, 0f);
            camera.transform.position = -(camera.transform.rotation * Vector3.forward) * distancia;
            camera.farClipPlane = distanciaFixa > 0f ? Mathf.Max(100f, distancia + 10f) : Mathf.Max(100f, distancia + raioGrupo * 2f + 10f);

            for (int linha = 0; linha < prefabs.Count; linha++)
            {
                GameObject instancia = preview.InstantiatePrefabInScene(prefabs[linha]);
                try
                {
                    ParticleSystem[] sistemas = PrepararInstancia(instancia, escala);
                    Escrever(folha, Path.GetFileNameWithoutExtension(AssetDatabase.GetAssetPath(prefabs[linha])),
                        12, Cabecalho + linha * Celula + 16, 18);

                    for (int coluna = 0; coluna < tempos.Length; coluna++)
                    {
                        Simular(sistemas, tempos[coluna]);
                        Texture2D foto = null;
                        try
                        {
                            // A variante sem HDR usa um alvo LDR; valores acima de 1 ficam brancos.
                            preview.BeginStaticPreview(new Rect(0, 0, Celula, Celula));
                            preview.Render(true);
                            foto = preview.EndStaticPreview();
                            folha.SetPixels(Margem + coluna * Celula, altura - Cabecalho - (linha + 1) * Celula,
                                Celula, Celula, foto.GetPixels());
                        }
                        finally
                        {
                            if (foto != null) UnityEngine.Object.DestroyImmediate(foto);
                        }
                    }
                }
                finally
                {
                    if (instancia != null) UnityEngine.Object.DestroyImmediate(instancia);
                }
            }
            folha.Apply(false, false);
            string destino = Path.Combine(pasta, nomeGrupo + ".png");
            File.WriteAllBytes(destino, folha.EncodeToPNG());
            Debug.Log("Captura de VFX salva: " + destino + " (" + prefabs.Count + " linhas)");
        }
        finally
        {
            try { if (preview != null) preview.Cleanup(); }
            finally
            {
                RenderTexture.active = ativoAnterior;
                if (folha != null) UnityEngine.Object.DestroyImmediate(folha);
            }
        }
    }

    private static ParticleSystem[] PrepararInstancia(GameObject instancia, float escala)
    {
        instancia.transform.position = Vector3.zero;
        instancia.transform.localScale *= escala;
        instancia.SetActive(true);
        ParticleSystem[] sistemas = instancia.GetComponentsInChildren<ParticleSystem>(true);
        foreach (ParticleSystem sistema in sistemas)
        {
            sistema.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            sistema.useAutoRandomSeed = false;
            sistema.randomSeed = 12345;
            var principal = sistema.main;
            principal.stopAction = ParticleSystemStopAction.None;
        }
        return sistemas;
    }

    private static void Simular(ParticleSystem[] sistemas, float tempo)
    {
        // Reinicia cada sistema, inclusive filhos, para não acumular tempo entre colunas.
        foreach (ParticleSystem sistema in sistemas)
        {
            sistema.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            sistema.randomSeed = 12345;
            sistema.Simulate(tempo, true, true, true);
        }
    }

    // Fonte bitmap 3x5 embutida; não depende de fontes importadas nem de uma janela GUI.
    private const string Caracteres = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_/()";
    private static readonly string[] Glifos = {
        "010101111101101", "110101110101110", "011100100100011", "110101101101110",
        "111100110100111", "111100110100100", "011100101101011", "101101111101101",
        "111010010010111", "001001001101010", "101101110101101", "100100100100111",
        "101111111101101", "101111111111101", "010101101101010", "110101110100100",
        "010101101111011", "110101110101101", "011100010001110", "111010010010010",
        "101101101101111", "101101101101010", "101101111111101", "101101010101101",
        "101101010010010", "111001010100111", "111101101101111", "010110010010111",
        "110001111100111", "110001010001110", "101101111001001", "111100110001110",
        "011100111101111", "111001010010010", "111101111101111", "111101111001110",
        "000000000000010", "000000111000000", "000000000000111", "001001010100100",
        "001010010010001", "100010010010100"
    };

    private static void Escrever(Texture2D textura, string texto, int x, int topo, int limite)
    {
        int coluna = 0;
        foreach (char letra in texto.ToUpperInvariant())
        {
            if (coluna == limite) { coluna = 0; topo += 16; }
            int indice = Caracteres.IndexOf(letra);
            if (indice >= 0)
                for (int y = 0; y < 5; y++)
                    for (int px = 0; px < 3; px++)
                        if (Glifos[indice][y * 3 + px] == '1')
                            for (int dy = 0; dy < 2; dy++)
                                for (int dx = 0; dx < 2; dx++)
                                    textura.SetPixel(x + coluna * 12 + px * 2 + dx,
                                        textura.height - 1 - topo - y * 2 - dy, Color.white);
            coluna++;
        }
    }
}
