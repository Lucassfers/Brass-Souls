using UnityEngine;
using UnityEngine.Rendering;

/// <summary>
/// Aplica céu, névoa e luz ambiente à cena em que este objeto está.
/// Essas configurações pertencem à cena (RenderSettings) e não cabem num prefab;
/// este componente as carrega junto com o prefab de atmosfera, para qualquer cena
/// receber o mesmo clima só de instanciá-lo.
/// É apenas visual e local: nada é enviado pela rede.
/// </summary>
[ExecuteAlways]
[DisallowMultipleComponent]
public class WorldAtmosphere : MonoBehaviour
{
    [Header("Céu")]
    [SerializeField] Material skybox;
    [SerializeField] Light sun;

    [Header("Névoa")]
    [SerializeField] bool fog = true;
    [Tooltip("Use a mesma cor do horizonte no material do céu, para o cenário distante sumir sem emenda.")]
    [SerializeField] Color fogColor = new Color(0.34f, 0.36f, 0.40f);
    [SerializeField, Min(0f)] float fogDensity = 0.018f;

    [Header("Luz ambiente (três tons)")]
    [SerializeField] Color ambientSky = new Color(0.30f, 0.35f, 0.44f);
    [SerializeField] Color ambientEquator = new Color(0.36f, 0.32f, 0.29f);
    [SerializeField] Color ambientGround = new Color(0.16f, 0.14f, 0.12f);

    private void OnEnable()
    {
        Apply();
    }

#if UNITY_EDITOR
    private void OnValidate()
    {
        if (isActiveAndEnabled)
        {
            Apply();
        }
    }
#endif

    public void Apply()
    {
#if UNITY_EDITOR
        // O asset do prefab e o modo de edição de prefab não devem alterar a cena aberta.
        if (UnityEditor.EditorUtility.IsPersistent(this) ||
            UnityEditor.SceneManagement.PrefabStageUtility.GetPrefabStage(gameObject) != null)
        {
            return;
        }
#endif

        if (skybox != null)
        {
            RenderSettings.skybox = skybox;
        }

        if (sun != null)
        {
            RenderSettings.sun = sun;
        }

        RenderSettings.fog = fog;
        RenderSettings.fogMode = FogMode.Exponential;
        RenderSettings.fogColor = fogColor;
        RenderSettings.fogDensity = fogDensity;

        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = ambientSky;
        RenderSettings.ambientEquatorColor = ambientEquator;
        RenderSettings.ambientGroundColor = ambientGround;

        // Atualiza os reflexos de ambiente para o céu novo.
        DynamicGI.UpdateEnvironment();
    }
}
