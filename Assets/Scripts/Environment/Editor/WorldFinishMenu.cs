using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;

/// <summary>
/// Atalhos para comparar o acabamento da imagem do mundo: resolução interna (pixelado)
/// e posterização. São decisões ainda em aberto no briefing de arte; estes comandos só
/// trocam as configurações do URP, sem alterar cenas. A interface não é afetada:
/// ela é desenhada depois, na resolução nativa.
/// Menu: Tools > Brass Souls > Mundo.
/// </summary>
public static class WorldFinishMenu
{
    const string PipelineAssetPath = "Assets/Settings/PC_RPAsset.asset";
    const string RendererDataPath = "Assets/Settings/PC_Renderer.asset";
    const string RetroMaterialPath = "Assets/Art/Environment/Atmosphere/Retro Filter.mat";
    const string RetroFeatureName = "Retro Filter";

    [MenuItem("Tools/Brass Souls/Mundo/Pixelado/Desligado (resolução nativa)")]
    static void PixelOff() => SetPixelation(1f);

    [MenuItem("Tools/Brass Souls/Mundo/Pixelado/Leve (metade da resolução)")]
    static void PixelLight() => SetPixelation(0.5f);

    [MenuItem("Tools/Brass Souls/Mundo/Pixelado/Moderado (um terço da resolução)")]
    static void PixelModerate() => SetPixelation(1f / 3f);

    [MenuItem("Tools/Brass Souls/Mundo/Posterização/Desligada")]
    static void PosterizeOff() => SetPosterization(false, 0f, 0f);

    [MenuItem("Tools/Brass Souls/Mundo/Posterização/Leve")]
    static void PosterizeLight() => SetPosterization(true, 40f, 1f);

    [MenuItem("Tools/Brass Souls/Mundo/Posterização/Moderada")]
    static void PosterizeModerate() => SetPosterization(true, 20f, 1f);

    /// <summary>Escala 1 desliga o pixelado; abaixo disso a cena é ampliada sem filtro.</summary>
    public static void SetPixelation(float renderScale)
    {
        var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelineAssetPath);
        if (pipeline == null)
        {
            Debug.LogError("Asset do URP não encontrado em " + PipelineAssetPath);
            return;
        }

        pipeline.renderScale = renderScale;
        pipeline.upscalingFilter = renderScale < 0.99f ? UpscalingFilterSelection.Point : UpscalingFilterSelection.Auto;
        EditorUtility.SetDirty(pipeline);
        AssetDatabase.SaveAssetIfDirty(pipeline);
    }

    /// <summary>Liga ou desliga o passe de redução de cor com pontilhado.</summary>
    public static void SetPosterization(bool enabled, float colorSteps, float ditherStrength)
    {
        var rendererData = AssetDatabase.LoadAssetAtPath<ScriptableRendererData>(RendererDataPath);
        var feature = rendererData != null
            ? rendererData.rendererFeatures.Find(f => f != null && f.name == RetroFeatureName)
            : null;
        if (feature == null)
        {
            Debug.LogError("Renderer feature '" + RetroFeatureName + "' não encontrada em " + RendererDataPath);
            return;
        }

        if (enabled)
        {
            var material = AssetDatabase.LoadAssetAtPath<Material>(RetroMaterialPath);
            material.SetFloat("_ColorSteps", colorSteps);
            material.SetFloat("_DitherStrength", ditherStrength);
            EditorUtility.SetDirty(material);
            AssetDatabase.SaveAssetIfDirty(material);
        }

        feature.SetActive(enabled);
        EditorUtility.SetDirty(feature);
        EditorUtility.SetDirty(rendererData);
        AssetDatabase.SaveAssetIfDirty(rendererData);
    }
}
