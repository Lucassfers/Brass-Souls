using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;

public class WorldFinishWindow : EditorWindow
{
    const string PipelinePath = "Assets/Settings/PC_RPAsset.asset";
    const string RendererPath = "Assets/Settings/PC_Renderer.asset";
    const string MaterialPath = "Assets/Art/Environment/Atmosphere/Retro Filter.mat";

    UniversalRenderPipelineAsset pipeline;
    ScriptableRendererFeature feature;
    Material material;
    float renderScale = 0.5f;
    bool active;
    float colorSteps = 40f;
    float ditherStrength = 1f;

    [MenuItem("Tools/Brass Souls/Mundo/Ajustar filtros...")]
    static void Open() => GetWindow<WorldFinishWindow>("Filtros do Mundo");

    void OnEnable()
    {
        pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelinePath);
        var renderer = AssetDatabase.LoadAssetAtPath<ScriptableRendererData>(RendererPath);
        feature = renderer != null
            ? renderer.rendererFeatures.Find(f => f != null && f.name == "Retro Filter")
            : null;
        material = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);

        if (pipeline != null) renderScale = pipeline.renderScale;
        if (feature != null) active = feature.isActive;
        if (material != null)
        {
            colorSteps = material.GetFloat("_ColorSteps");
            ditherStrength = material.GetFloat("_DitherStrength");
        }
    }

    void OnGUI()
    {
        EditorGUILayout.HelpBox("Os valores são salvos nos assets do URP e aparecem no git diff.", MessageType.Info);

        EditorGUILayout.LabelField("Pixelado", EditorStyles.boldLabel);
        if (pipeline == null)
            EditorGUILayout.HelpBox("Asset do URP não encontrado: " + PipelinePath, MessageType.Warning);
        using (new EditorGUI.DisabledScope(pipeline == null))
        {
            EditorGUI.BeginChangeCheck();
            renderScale = EditorGUILayout.Slider("Escala da resolução", renderScale, 0.1f, 1f);
            if (EditorGUI.EndChangeCheck()) WorldFinishMenu.SetPixelation(renderScale);
        }

        var camera = Camera.main;
        if (camera != null && camera.pixelWidth > 0 && camera.pixelHeight > 0)
            EditorGUILayout.LabelField("Resolução interna aproximada", $"{Mathf.RoundToInt(camera.pixelWidth * renderScale)} × {Mathf.RoundToInt(camera.pixelHeight * renderScale)}");

        EditorGUILayout.Space();
        EditorGUILayout.LabelField("Posterização", EditorStyles.boldLabel);
        if (feature == null)
            EditorGUILayout.HelpBox("Renderer ou feature 'Retro Filter' não encontrado: " + RendererPath, MessageType.Warning);
        if (material == null)
            EditorGUILayout.HelpBox("Material não encontrado: " + MaterialPath, MessageType.Warning);
        using (new EditorGUI.DisabledScope(feature == null || material == null))
        {
            EditorGUI.BeginChangeCheck();
            active = EditorGUILayout.Toggle("Ativa", active);
            colorSteps = EditorGUILayout.Slider("Degraus de cor por canal", colorSteps, 2f, 64f);
            ditherStrength = EditorGUILayout.Slider("Força do pontilhado", ditherStrength, 0f, 2f);
            if (EditorGUI.EndChangeCheck())
                WorldFinishMenu.SetPosterization(active, colorSteps, ditherStrength);
        }

        EditorGUILayout.Space();
        using (new EditorGUI.DisabledScope(pipeline == null || feature == null || material == null))
        {
            if (GUILayout.Button("Restaurar padrão"))
            {
                WorldFinishMenu.SetPixelation(0.5f);
                WorldFinishMenu.SetPosterization(true, 40f, 1f);
                WorldFinishMenu.SetPosterization(false, 40f, 1f);
                OnEnable();
            }
        }
    }
}
