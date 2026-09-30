using UnityEngine;
using UnityEngine.UI;

namespace BrassSouls.UI
{
    /// <summary>Title and save-menu decoration using the shared uGUI material.</summary>
    [AddComponentMenu("Brass Souls/UI/Metalwork")]
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class BrassGraphic : MaskableGraphic
    {
        // Keep serialized IDs so existing menu prefabs retain their original appearance.
        public enum Shape { Rule = 2, Atmosphere = 5, Panel = 6 }
        public Shape shape = Shape.Panel;

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            Rect r = rectTransform.rect;
            Color brass = color;
            Color dim = new Color(brass.r * .45f, brass.g * .45f, brass.b * .45f, brass.a);
            if (shape == Shape.Atmosphere)
            {
                // A restrained furnace halo, all vertex color; no textures or material instances.
                Vector2 c = new Vector2(r.center.x, r.center.y + r.height * .1f);
                Color center = new Color(.065f, .047f, .03f, 1);
                Color edge = new Color(.008f, .011f, .013f, 1);
                for (int i = 0; i < 64; i++)
                {
                    float a = i * Mathf.PI / 32, b = (i + 1) * Mathf.PI / 32;
                    Triangle(vh, c, c + new Vector2(Mathf.Cos(a) * r.width, Mathf.Sin(a) * r.height),
                        c + new Vector2(Mathf.Cos(b) * r.width, Mathf.Sin(b) * r.height), center, edge, edge);
                }
                return;
            }
            if (shape == Shape.Rule)
            {
                float y = r.center.y;
                Quad(vh, r.xMin, y, r.center.x - 11, y + 1, Color.clear, dim);
                Quad(vh, r.center.x + 11, y, r.xMax, y + 1, dim, Color.clear);
                Diamond(vh, r.center, 3, brass);
                return;
            }
            float cut = 6;
            Vector2 a0 = new Vector2(r.xMin + cut, r.yMin), a1 = new Vector2(r.xMax - cut, r.yMin);
            Vector2 a2 = new Vector2(r.xMax, r.yMin + cut), a3 = new Vector2(r.xMax, r.yMax - cut);
            Vector2 a4 = new Vector2(r.xMax - cut, r.yMax), a5 = new Vector2(r.xMin + cut, r.yMax);
            Vector2 a6 = new Vector2(r.xMin, r.yMax - cut), a7 = new Vector2(r.xMin, r.yMin + cut);
            Line(vh,a0,a1,1,dim); Line(vh,a1,a2,1,dim); Line(vh,a2,a3,1,dim);
            Line(vh,a3,a4,1,brass); Line(vh,a4,a5,1,brass); Line(vh,a5,a6,1,brass);
            Line(vh,a6,a7,1,dim); Line(vh,a7,a0,1,dim);
        }

        static void Triangle(VertexHelper vh, Vector2 a, Vector2 b, Vector2 c, Color ca, Color cb, Color cc)
        {
            int n = vh.currentVertCount;
            vh.AddVert(a,ca,Vector2.zero); vh.AddVert(b,cb,Vector2.zero); vh.AddVert(c,cc,Vector2.zero);
            vh.AddTriangle(n,n+1,n+2);
        }
        static void Quad(VertexHelper vh,float x0,float y0,float x1,float y1,Color left,Color right)
        {
            int n=vh.currentVertCount;
            vh.AddVert(new Vector2(x0,y0),left,Vector2.zero); vh.AddVert(new Vector2(x0,y1),left,Vector2.zero);
            vh.AddVert(new Vector2(x1,y1),right,Vector2.zero); vh.AddVert(new Vector2(x1,y0),right,Vector2.zero);
            vh.AddTriangle(n,n+1,n+2); vh.AddTriangle(n,n+2,n+3);
        }
        static void Line(VertexHelper vh,Vector2 a,Vector2 b,float width,Color c)
        {
            Vector2 d=b-a; Vector2 normal=new Vector2(-d.y,d.x).normalized*width*.5f;
            int n=vh.currentVertCount;
            vh.AddVert(a-normal,c,Vector2.zero); vh.AddVert(a+normal,c,Vector2.zero);
            vh.AddVert(b+normal,c,Vector2.zero); vh.AddVert(b-normal,c,Vector2.zero);
            vh.AddTriangle(n,n+1,n+2); vh.AddTriangle(n,n+2,n+3);
        }
        static void Diamond(VertexHelper vh,Vector2 c,float size,Color col)
        {
            Triangle(vh,c+Vector2.left*size,c+Vector2.up*size,c+Vector2.right*size,col,col,col);
            Triangle(vh,c+Vector2.left*size,c+Vector2.right*size,c+Vector2.down*size,col,col,col);
        }
    }
}
