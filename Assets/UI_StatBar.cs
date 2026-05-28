using UnityEngine;
using UnityEngine.UI;

public class UI_StatBar : MonoBehaviour
{
    private Slider slider;
    // Variavles que vai mexer no tamanho do slider dependendo do status
    // Barra secundaria que vai ficar atras da barra principal para polimento (barra amarela que o quanto a ação ta usando)

    protected virtual void Awake()
    {

        slider = GetComponent<Slider>();
        
    }

    public virtual void SetStat(int newValue)
    {
        slider.value = newValue;
    }

    public virtual void SetMaxStat(int newMaxValue)
    {
        slider.maxValue = newMaxValue;
        slider.value = newMaxValue;
    }
}
