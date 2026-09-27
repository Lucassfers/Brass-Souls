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
        public Graphic emblem;
        Slider source;
        Color baseColor;
        float target, displayed, holdUntil, previousMax;

        void Awake() { source = GetComponent<Slider>(); if (emblem) baseColor = emblem.color; }
        void OnEnable()
        {
            if (!source) source=GetComponent<Slider>();
            source.onValueChanged.AddListener(ValueChanged);
            target=displayed=source.normalizedValue;
            previousMax=source.maxValue;
            DrawTrail();
        }
        void OnDisable() { if(source) source.onValueChanged.RemoveListener(ValueChanged); }
        void ValueChanged(float unused)
        {
            float next=source.normalizedValue;
            if (!Mathf.Approximately(previousMax,source.maxValue)) displayed=next;
            else if (health)
            {
                if (next < target) holdUntil=Time.unscaledTime+.32f;
                else displayed=next; // Healing is immediate, without a false damage trail.
            }
            else if (next < target) displayed=next; // Stamina expenditure is always immediate.
            previousMax=source.maxValue;
            target=next;
            DrawTrail();
        }
        void LateUpdate()
        {
            if(health || !source.fillRect || source.direction!=Slider.Direction.LeftToRight) return;
            // Interpolate only the visible regeneration, never the authoritative Slider value.
            displayed=Mathf.Lerp(displayed,target,1-Mathf.Exp(-18*Time.unscaledDeltaTime));
            if(Mathf.Abs(displayed-target)<.0005f) displayed=target;
            Vector2 end=source.fillRect.anchorMax;
            if(!Mathf.Approximately(end.x,displayed)) source.fillRect.anchorMax=new Vector2(displayed,end.y);
        }
        void Update()
        {
            if (damageTrail && displayed>target && Time.unscaledTime>holdUntil)
            {
                displayed=Mathf.MoveTowards(displayed,target,Time.unscaledDeltaTime*.7f);
                DrawTrail();
            }
            if (!emblem) return;
            float intensity=health && target>0 && target<.25f ? .82f + .18f*Mathf.Sin(Time.unscaledTime*3f) : 1;
            if (!health && target>=.999f) intensity=1.12f;
            Color c=new Color(baseColor.r*intensity,baseColor.g*intensity,baseColor.b*intensity,baseColor.a);
            if(emblem.color!=c) emblem.color=c;
        }
        void DrawTrail()
        {
            if(damageTrail) damageTrail.anchorMax=new Vector2(Mathf.Clamp01(displayed),1);
        }
    }
}
