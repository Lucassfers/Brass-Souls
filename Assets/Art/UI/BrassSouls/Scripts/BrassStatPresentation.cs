using UnityEngine;
using UnityEngine.UI;

namespace BrassSouls.UI
{
    [RequireComponent(typeof(Slider))]
    public sealed class BrassStatPresentation : MonoBehaviour
    {
        public bool health;
        public RectTransform damageTrail;
        [Header("Damage trail (unscaled seconds)")]
        [Min(0)] public float damageHold = .32f;
        [Min(.01f)] public float damageCatchUp = .7f;
        [Header("Stamina trail (unscaled seconds)")]
        [Min(0)] public float staminaHold = .8f;
        [Min(.01f)] public float staminaCatchUp = .6f;
        [Header("Resource smoothing (response per second)")]
        [Min(.01f)] public float consumptionResponse = 24;
        [Min(.01f)] public float recoveryResponse = 18;
        Slider source;
        float target, displayed, holdUntil, previousMax, staminaTrail;

        void Awake() { source = GetComponent<Slider>(); }
        void OnEnable()
        {
            if (!source) source=GetComponent<Slider>();
            source.onValueChanged.AddListener(ValueChanged);
            target=displayed=staminaTrail=source.normalizedValue;
            previousMax=source.maxValue;
            holdUntil=0;
            if(!health && !damageTrail) CreateStaminaTrail();
            DrawTrail();
        }
        void OnDisable() { if(source) source.onValueChanged.RemoveListener(ValueChanged); }
        void ValueChanged(float unused)
        {
            float next=source.normalizedValue;
            if (!Mathf.Approximately(previousMax,source.maxValue))
            {
                // Evita mostrar a troca de maximo como gasto.
                displayed=staminaTrail=next;
                holdUntil=0;
            }
            else if (health)
            {
                if (next < target) holdUntil=Time.unscaledTime+damageHold;
                else displayed=next; // Evita um falso rastro de dano ao curar.
            }
            else if (next < target)
            {
                holdUntil=Time.unscaledTime+staminaHold;
                displayed=next;
                staminaTrail=Mathf.Max(staminaTrail,displayed);
            }
            previousMax=source.maxValue;
            target=next;
            DrawTrail();
        }
        void LateUpdate() { UpdateResourceFill(Time.unscaledDeltaTime); }

        void UpdateResourceFill(float deltaTime)
        {
            if(health || !source || !source.fillRect || source.direction!=Slider.Direction.LeftToRight) return;
            // Suaviza apenas a apresentacao; o Slider continua autoritativo.
            displayed=Mathf.Lerp(displayed,target,1-Mathf.Exp(-recoveryResponse*deltaTime));
            if(Mathf.Abs(displayed-target)<.0005f) displayed=target;
            Vector2 end=source.fillRect.anchorMax;
            if(!Mathf.Approximately(end.x,displayed)) source.fillRect.anchorMax=new Vector2(displayed,end.y);
            if(Time.unscaledTime>=holdUntil)
                staminaTrail=Mathf.MoveTowards(staminaTrail,displayed,deltaTime*staminaCatchUp);
            staminaTrail=Mathf.Max(staminaTrail,displayed);
            DrawTrail();
        }
        void Update() { UpdateDamageTrail(Time.unscaledTime,Time.unscaledDeltaTime); }

        void UpdateDamageTrail(float now, float deltaTime)
        {
            if (health && damageTrail && displayed>target && now>=holdUntil)
            {
                displayed=Mathf.MoveTowards(displayed,target,deltaTime*damageCatchUp);
                DrawTrail();
            }
        }
        void CreateStaminaTrail()
        {
            if(!source.fillRect) return;
            Image fill=source.fillRect.GetComponent<Image>();
            if(!fill) return;
            var trail=new GameObject("Stamina Trail",typeof(RectTransform),typeof(Image));
            damageTrail=trail.GetComponent<RectTransform>();
            damageTrail.SetParent(source.fillRect.parent,false);
            damageTrail.SetSiblingIndex(source.fillRect.GetSiblingIndex());
            damageTrail.pivot=source.fillRect.pivot;
            damageTrail.anchorMin=new Vector2(0,source.fillRect.anchorMin.y);
            damageTrail.anchorMax=source.fillRect.anchorMax;
            damageTrail.offsetMin=source.fillRect.offsetMin;
            damageTrail.offsetMax=source.fillRect.offsetMax;
            Image image=trail.GetComponent<Image>();
            image.sprite=fill.sprite;
            image.type=fill.type;
            image.material=fill.material;
            image.pixelsPerUnitMultiplier=fill.pixelsPerUnitMultiplier;
            Color color=Color.Lerp(fill.color,new Color(.12f,.1f,.07f),.55f);
            color.a=1;
            image.color=color;
            image.raycastTarget=false;
        }
        void DrawTrail()
        {
            if(!damageTrail) return;
            if(health) damageTrail.anchorMax=new Vector2(Mathf.Clamp01(displayed),1);
            else damageTrail.anchorMax=new Vector2(Mathf.Clamp01(staminaTrail),damageTrail.anchorMax.y);
        }
    }
}
