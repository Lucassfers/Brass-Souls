using System.Collections.Generic;
using UnityEngine;

// Preferências do jogador fora dos gráficos de qualidade (esses ficam no GraphicsQualityManager).
// A resolução e o modo de tela o próprio Unity lembra entre sessões; a sensibilidade fica no PlayerPrefs.
public static class ConfiguracoesDoJogo
{
    const string ChaveSensibilidade = "BrassSouls.Camera.Sensibilidade";

    public static readonly float[] Sensibilidades = { .25f, .5f, .75f, 1f, 1.25f, 1.5f, 1.75f, 2f, 2.5f, 3f };
    public static readonly string[] NomesDosModos = { "Tela cheia", "Janela" };
    static readonly FullScreenMode[] Modos = { FullScreenMode.FullScreenWindow, FullScreenMode.Windowed };

    static float? sensibilidade;

    // Multiplica a velocidade da câmera (mouse e controle). 1 = padrão.
    public static float Sensibilidade
    {
        get
        {
            if (sensibilidade == null) sensibilidade = PlayerPrefs.GetFloat(ChaveSensibilidade, 1f);
            return sensibilidade.Value;
        }
        set
        {
            sensibilidade = Mathf.Clamp(value, Sensibilidades[0], Sensibilidades[Sensibilidades.Length - 1]);
            PlayerPrefs.SetFloat(ChaveSensibilidade, sensibilidade.Value);
            PlayerPrefs.Save();
        }
    }

    public static int IndiceDaSensibilidade()
    {
        int melhor = 0;
        for (int i = 1; i < Sensibilidades.Length; i++)
            if (Mathf.Abs(Sensibilidades[i] - Sensibilidade) < Mathf.Abs(Sensibilidades[melhor] - Sensibilidade)) melhor = i;
        return melhor;
    }

    public static int IndiceDoModo() => Screen.fullScreenMode == FullScreenMode.Windowed ? 1 : 0;

    public static void DefinirModo(int indice)
    {
        Screen.SetResolution(Screen.width, Screen.height, Modos[Mathf.Clamp(indice, 0, Modos.Length - 1)]);
    }

    // Resoluções do monitor, sem repetir a mesma largura×altura em taxas diferentes, a partir de 1280×720.
    public static List<Vector2Int> Resolucoes()
    {
        var lista = new List<Vector2Int>();
        foreach (Resolution r in Screen.resolutions)
        {
            var tamanho = new Vector2Int(r.width, r.height);
            if (tamanho.x >= 1280 && tamanho.y >= 720 && !lista.Contains(tamanho)) lista.Add(tamanho);
        }
        var atual = new Vector2Int(Screen.width, Screen.height);
        if (!lista.Contains(atual)) lista.Add(atual);
        lista.Sort((a, b) => a.x != b.x ? a.x.CompareTo(b.x) : a.y.CompareTo(b.y));
        return lista;
    }

    public static void DefinirResolucao(Vector2Int tamanho)
    {
        Screen.SetResolution(tamanho.x, tamanho.y, Screen.fullScreenMode);
    }
}
