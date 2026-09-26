using UnityEngine;
using UnityEngine.UI;

namespace BrassSouls.UI
{
    [AddComponentMenu("Brass Souls/UI/Reservoir shading")]
    public sealed class BrassFillShading : BaseMeshEffect
    {
        public override void ModifyMesh(VertexHelper vh)
        {
            if (!IsActive()) return;
            Rect r = graphic.rectTransform.rect;
            UIVertex v = default;
            for (int i = 0; i < vh.currentVertCount; i++)
            {
                vh.PopulateUIVertex(ref v, i);
                float y = Mathf.InverseLerp(r.yMin,r.yMax,v.position.y);
                Color c = v.color;
                float light = Mathf.Lerp(.48f, 1.15f, y);
                v.color = new Color(c.r*light,c.g*light,c.b*light,c.a);
                vh.SetUIVertex(v,i);
            }
        }
    }
}
