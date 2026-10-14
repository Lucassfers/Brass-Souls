using UnityEngine;
using UnityEngine.UI;

namespace BrassSouls.UI
{
    /// <summary>Observes the existing Slider. Never writes gameplay values or the Slider value.</summary>
    [RequireComponent(typeof(Slider))]
    public sealed class BrassStatPresentation : MonoBehaviour
    {
        public bool health;
        public RectTransform damageTrail;
        [Header("Damage trail (unscaled seconds)")]
        [Min(0)] public float damageHold = .32f;
        [Min(.01f)] public float damageCatchUp = .7f;
        [Header("Resource smoothing (response per second)")]
        [Min(.01f)] public float consumptionResponse = 24;
        [Min(.01f)] public float recoveryResponse = 18;
        Slider source;
        float target, displayed, holdUntil, previousMax;

        void Awake() { source = GetComponent<Slider>(); }
        void OnEnable()
        {
            if (!source) source=GetComponent<Slider>();
            source.onValueChanged.AddListener(ValueChanged);
            target=displayed=source.normalizedValue;
            previousMax=source.maxValue;
            holdUntil=0;
            DrawTrail();
        }
        void OnDisable() { if(source) source.onValueChanged.RemoveListener(ValueChanged); }
        void ValueChanged(float unused)
        {
            float next=source.normalizedValue;
            if (!Mathf.Approximately(previousMax,source.maxValue))
            {
                // A new maximum initializes the view, without presenting progression as damage.
                displayed=next;
                holdUntil=0;
            }
            else if (health)
            {
                if (next < target) holdUntil=Time.unscaledTime+damageHold;
                else displayed=next; // Healing is immediate, without a false damage trail.
            }
            // Previously consumption snapped immediately. Both stamina directions now animate visually.
            previousMax=source.maxValue;
            target=next;
            DrawTrail();
        }
        void LateUpdate() { UpdateResourceFill(Time.unscaledDeltaTime); }

        // Explicit time inputs let Editor previews verify the same presentation without running gameplay.
        void UpdateResourceFill(float deltaTime)
        {
            if(health || !source || !source.fillRect || source.direction!=Slider.Direction.LeftToRight) return;
            // Interpolate presentation only. The network/Slider value is always authoritative.
            float response=target<displayed ? consumptionResponse : recoveryResponse;
            displayed=Mathf.Lerp(displayed,target,1-Mathf.Exp(-response*deltaTime));
            if(Mathf.Abs(displayed-target)<.0005f) displayed=target;
            Vector2 end=source.fillRect.anchorMax;
            if(!Mathf.Approximately(end.x,displayed)) source.fillRect.anchorMax=new Vector2(displayed,end.y);
        }
        void Update() { UpdateDamageTrail(Time.unscaledTime,Time.unscaledDeltaTime); }

        void UpdateDamageTrail(float now, float deltaTime)
        {
            if (health && damageTrail && displayed>target && now>=holdUntil)
            {
                displayed=Mathf.MoveTowards(displayed,target,deltaTime*damageCatchUp);
                DrawTrail();
            }
            // The shared medallion is static artwork; no low-health pulse or full-stamina glow.
        }
        void DrawTrail()
        {
            if(damageTrail) damageTrail.anchorMax=new Vector2(Mathf.Clamp01(displayed),1);
        }
    }
}
