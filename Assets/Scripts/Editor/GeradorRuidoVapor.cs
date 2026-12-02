using UnityEditor;
using UnityEngine;

/// <summary>Pre-calcula o Worley periodico usado pelo vapor, sem custo de geracao no jogo.</summary>
public static class GeradorRuidoVapor
{
    private const int Resolucao = 128;
    private const int Periodo = 8;
    private const int LadoComBorda = Periodo + 2;
    private const string Pasta = "Assets/Art/Environment/Shaders/Textures";
    private const string Caminho = Pasta + "/Vapor_Worley3D.asset";
    private static readonly string[] Materiais =
    {
        "Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Vapor_Volume.mat",
        "Assets/Art/Models/Vilarejo/Materiais/Fumaca_Incendio_Volume.mat",
        "Assets/Art/Models/Vilarejo/Materiais/Fumaca_Cidadela_Volume.mat"
    };

    [MenuItem("Tools/Brass Souls/VFX/Gerar ruído 3D do vapor")]
    public static void Gerar()
    {
        // Valida os destinos antes de gerar ou alterar qualquer asset.
        var materiais = new Material[Materiais.Length];
        for (int i = 0; i < materiais.Length; i++)
        {
            materiais[i] = AssetDatabase.LoadAssetAtPath<Material>(Materiais[i]);
            if (materiais[i] == null || !materiais[i].HasProperty("_PuffTex"))
            {
                Debug.LogError("Material de vapor ausente ou shader sem _PuffTex: " + Materiais[i]);
                return;
            }
        }

        Object existente = AssetDatabase.LoadMainAssetAtPath(Caminho);
        if (existente != null && !(existente is Texture3D))
        {
            Debug.LogError("O destino do ruido ja contem outro tipo de asset: " + Caminho);
            return;
        }
        if (!SystemInfo.supports3DTextures || !SystemInfo.SupportsTextureFormat(TextureFormat.R8))
        {
            Debug.LogError("A GPU atual nao suporta a textura 3D R8 do vapor.");
            return;
        }

        Texture3D temporaria = null;
        try
        {
            Vector3[] pontos = CriarPontosPeriodicos();
            var dados = new byte[Resolucao * Resolucao * Resolucao];
            float escala = (float)Periodo / Resolucao;
            for (int z = 0; z < Resolucao; z++)
            {
                if (EditorUtility.DisplayCancelableProgressBar("Ruido 3D do vapor",
                    "Calculando Worley periodico 128³ (R8)...", (float)z / Resolucao))
                    return;

                for (int y = 0; y < Resolucao; y++)
                {
                    for (int x = 0; x < Resolucao; x++)
                    {
                        // Centros dos texels: q / Periodo alinha a amostra do shader ao bake.
                        var q = new Vector3((x + 0.5f) * escala,
                            (y + 0.5f) * escala, (z + 0.5f) * escala);
                        float f1 = Mathf.Clamp01(WorleyF1(q, pontos));
                        dados[x + Resolucao * (y + Resolucao * z)] = (byte)Mathf.RoundToInt(f1 * 255f);
                    }
                }
            }

            // R8 ocupa 2 MiB; o filtro linear suaviza os 256 niveis, sem mipmaps.
            temporaria = new Texture3D(Resolucao, Resolucao, Resolucao, TextureFormat.R8, false)
            {
                name = "Vapor_Worley3D",
                wrapMode = TextureWrapMode.Repeat,
                filterMode = FilterMode.Bilinear,
                anisoLevel = 0
            };
            temporaria.SetPixelData(dados, 0);
            temporaria.Apply(false, false);

            if (!AssetDatabase.IsValidFolder(Pasta))
                AssetDatabase.CreateFolder("Assets/Art/Environment/Shaders", "Textures");

            Undo.IncrementCurrentGroup();
            int grupoUndo = Undo.GetCurrentGroup();
            Undo.SetCurrentGroupName("Gerar ruido 3D do vapor");
            var textura = existente as Texture3D;
            if (textura == null)
            {
                textura = temporaria;
                AssetDatabase.CreateAsset(textura, Caminho);
                temporaria = null;
            }
            else
            {
                // Atualiza no mesmo asset para preservar o GUID e as referencias existentes.
                Undo.RegisterCompleteObjectUndo(textura, "Atualizar ruido 3D do vapor");
                EditorUtility.CopySerialized(temporaria, textura);
            }
            EditorUtility.SetDirty(textura);
            AssetDatabase.SaveAssetIfDirty(textura);

            foreach (Material material in materiais)
            {
                Undo.RecordObject(material, "Atribuir ruido 3D do vapor");
                material.SetTexture("_PuffTex", textura);
                EditorUtility.SetDirty(material);
            }
            Undo.CollapseUndoOperations(grupoUndo);
            AssetDatabase.SaveAssets();
            Debug.Log("Ruido 3D R8 gerado e atribuido aos tres materiais: " + Caminho, textura);
        }
        finally
        {
            EditorUtility.ClearProgressBar();
            if (temporaria != null)
                Object.DestroyImmediate(temporaria);
        }
    }

    private static Vector3[] CriarPontosPeriodicos()
    {
        // Cache das celulas e da borda: apenas o hash recebe modulo, nunca a posicao.
        var pontos = new Vector3[LadoComBorda * LadoComBorda * LadoComBorda];
        for (int z = -1; z <= Periodo; z++)
        {
            for (int y = -1; y <= Periodo; y++)
            {
                for (int x = -1; x <= Periodo; x++)
                {
                    var celula = new Vector3(Modulo(x), Modulo(y), Modulo(z));
                    pontos[Indice(x, y, z)] = new Vector3(x, y, z) + PuffHash(celula);
                }
            }
        }
        return pontos;
    }

    private static float WorleyF1(Vector3 q, Vector3[] pontos)
    {
        int cx = Mathf.FloorToInt(q.x);
        int cy = Mathf.FloorToInt(q.y);
        int cz = Mathf.FloorToInt(q.z);
        float menorQuadrado = 8f;
        for (int z = -1; z <= 1; z++)
        {
            for (int y = -1; y <= 1; y++)
            {
                for (int x = -1; x <= 1; x++)
                {
                    Vector3 delta = pontos[Indice(cx + x, cy + y, cz + z)] - q;
                    menorQuadrado = Mathf.Min(menorQuadrado, Vector3.Dot(delta, delta));
                }
            }
        }
        return Mathf.Sqrt(menorQuadrado);
    }

    private static Vector3 PuffHash(Vector3 cell)
    {
        // Mesma formula e constantes de VaporVolumetrico.shader.
        var hashed = new Vector3(
            Vector3.Dot(cell, new Vector3(127.1f, 311.7f, 74.7f)),
            Vector3.Dot(cell, new Vector3(269.5f, 183.3f, 246.1f)),
            Vector3.Dot(cell, new Vector3(113.5f, 271.9f, 124.6f)));
        return new Vector3(Frac(Mathf.Sin(hashed.x) * 43758.5453f),
            Frac(Mathf.Sin(hashed.y) * 43758.5453f),
            Frac(Mathf.Sin(hashed.z) * 43758.5453f));
    }

    private static float Frac(float valor) => valor - Mathf.Floor(valor);
    private static int Modulo(int valor) => (valor % Periodo + Periodo) % Periodo;
    private static int Indice(int x, int y, int z) =>
        x + 1 + LadoComBorda * (y + 1 + LadoComBorda * (z + 1));
}
