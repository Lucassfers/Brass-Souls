using UnityEngine;
using UnityEngine.UI;

public class UI_StatBar : MonoBehaviour
{
    protected Slider slider;
    protected RectTransform rectTransform;

    [Header("Bar Options")]
    [SerializeField] protected bool scaleBarLengthWithStats = true;
    [SerializeField] protected float widthScaleMultiplier = 1;

    // Barra secundaria que vai ficar atras da barra principal para polimento (barra amarela que o quanto a ação ta usando)

    protected virtual void Awake()
    {
        slider = GetComponent<Slider>();
        rectTransform = GetComponent<RectTransform>();
    }

    public virtual void SetStat(int newValue)
    {
        slider.value = newValue;
    }

    protected virtual void Start()
    {
        
    }

    public virtual void SetMaxStat(int newMaxValue)
    {
        slider.maxValue = newMaxValue;
        slider.value = newMaxValue;

        if (scaleBarLengthWithStats)
        {
            rectTransform.sizeDelta = new Vector2(newMaxValue * widthScaleMultiplier, rectTransform.sizeDelta.y);

            // RESETA A POSIÇÃO DAS BARRAS NO LAYOUT GROUP
            PlayerUIManager.instance.playerUIHudManager.RefreshHUD();
        }
    }
}
