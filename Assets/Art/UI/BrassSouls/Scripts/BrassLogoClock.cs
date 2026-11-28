using System;
using UnityEngine;

namespace BrassSouls.UI
{
    /// <summary>
    /// Title logo clockwork: the hands follow the local time like a real clock and the gear turns slowly.
    /// Cosmetic and local only; unscaled time, no network state. The gear has one copy per band mask
    /// (above and below the wordmark); the hands pass behind the letters and are shaded by direction.
    /// </summary>
    public sealed class BrassLogoClock : MonoBehaviour
    {
        public RectTransform[] gear;
        public RectTransform[] hourHand;
        public RectTransform[] minuteHand;
        public RectTransform[] secondHand;
        [Tooltip("Degrees per second. Positive turns counter-clockwise, against the hands.")]
        public float gearSpeed = 3;
        [Tooltip("Brightness of a hand pointing at VI; pointing at XII is full. Keeps the light coming from above.")]
        [Range(0, 1)] public float lowerShade = .8f;
        [Tooltip("Mechanical tick: the seconds hand steps once per second with a small overshoot.")]
        public bool tickSeconds = true;
        [Range(.05f, .4f)] public float tickDuration = .16f;
        float gearAngle;

        /// <summary>Quando true, os ponteiros só se movem por ShowTime (usado pelos créditos finais).</summary>
        [NonSerialized] public bool externalControl;

        /// <summary>Aponta os ponteiros para um horário arbitrário (horas contínuas, segundos contínuos).</summary>
        public void ShowTime(float hours, float seconds)
        {
            Point(hourHand, Mathf.Repeat(hours, 12) * 30);
            Point(minuteHand, Mathf.Repeat(hours * 60, 60) * 6);
            Point(secondHand, Mathf.Repeat(seconds, 60) * 6);
        }

        void Update()
        {
            gearAngle = Mathf.Repeat(gearAngle + gearSpeed * Time.unscaledDeltaTime, 360);
            foreach (var part in gear) if (part) part.localRotation = Quaternion.Euler(0, 0, gearAngle);
            if (externalControl) return;

            DateTime now = DateTime.Now;
            float fraction = now.Millisecond / 1000f;
            float seconds = now.Second + fraction;
            float minutes = now.Minute + seconds / 60;
            Point(hourHand, (now.Hour % 12 + minutes / 60) * 30);
            Point(minuteHand, minutes * 6);
            // When second N begins the hand steps from N-1 onto N, then rests there (never a second ahead).
            Point(secondHand, (tickSeconds ? now.Second - 1 + Tick(fraction) : seconds) * 6);
        }

        /// <summary>Ease-out-back over the first moments of a second, then rest until the next tick.</summary>
        float Tick(float fraction)
        {
            if (fraction >= tickDuration) return 1;
            float x = fraction / tickDuration - 1;
            const float overshoot = 1.4f;
            return 1 + (overshoot + 1) * x * x * x + overshoot * x * x;
        }

        void Point(RectTransform[] parts, float clockwiseDegrees)
        {
            float light = Mathf.Lerp(lowerShade, 1, (Mathf.Cos(clockwiseDegrees * Mathf.Deg2Rad) + 1) / 2);
            foreach (var part in parts)
            {
                if (!part) continue;
                part.localRotation = Quaternion.Euler(0, 0, -clockwiseDegrees);
                // Renderer tint: no mesh rebuild, multiplies the Image colour.
                if (part.TryGetComponent(out CanvasRenderer renderer)) renderer.SetColor(new Color(light, light, light, 1));
            }
        }
    }
}
