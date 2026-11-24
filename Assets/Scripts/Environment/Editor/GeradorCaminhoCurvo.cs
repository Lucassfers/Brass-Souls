using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

/// <summary>
/// Ferramenta de editor: gera um caminho de pedras em curva (Catmull-Rom) que acompanha o terreno.
/// Cada fileira tem tijolos chanfrados em junta desencontrada sobre uma faixa de rejunte (ou terra,
/// na versão destruída). A malha gerada é salva como asset; nada disso roda no jogo.
/// </summary>
public static class GeradorCaminhoCurvo
{
    public class Opcoes
    {
        public float largura = 1.8f;
        public float comprimentoTijolo = 0.42f;
        public float profundidadeTijolo = 0.24f;
        public float junta = 0.035f;
        public float alturaTijolo = 0.08f;
        public bool destruido;
        public int semente = 1;
    }

    /// <summary>Gera a malha (submalhas: 0 = rejunte/terra, 1 = pedra, 2 = pedra escura).</summary>
    public static Mesh GerarMalha(IList<Vector3> pontosControle, Terrain terreno, Opcoes op, Vector3 origem)
    {
        var rnd = new System.Random(op.semente);
        List<Vector3> amostras = AmostrarCurva(pontosControle, 0.05f);
        List<float> distancias = new List<float> { 0f };
        for (int i = 1; i < amostras.Count; i++)
            distancias.Add(distancias[i - 1] + Vector3.Distance(amostras[i - 1], amostras[i]));
        float total = distancias[distancias.Count - 1];

        var vertices = new List<Vector3>();
        var normais = new List<Vector3>();
        var tris = new[] { new List<int>(), new List<int>(), new List<int>() };

        // Faixa de base (rejunte/terra) um pouco mais larga que as pedras.
        float meiaBase = op.largura * 0.5f + (op.destruido ? 0.25f : 0.06f);
        int anterior = -1;
        for (float d = 0f; d <= total + 0.001f; d += 0.25f)
        {
            Ponto(amostras, distancias, Mathf.Min(d, total), out Vector3 c, out Vector3 t);
            Vector3 r = Vector3.Cross(Vector3.up, t).normalized;
            Vector3 a = c - r * meiaBase, b = c + r * meiaBase;
            a.y = Altura(terreno, a) + 0.025f;
            b.y = Altura(terreno, b) + 0.025f;
            int ia = vertices.Count;
            vertices.Add(a - origem); normais.Add(Vector3.up);
            vertices.Add(b - origem); normais.Add(Vector3.up);
            if (anterior >= 0)
            {
                tris[0].AddRange(new[] { anterior, ia, anterior + 1 });
                tris[0].AddRange(new[] { anterior + 1, ia, ia + 1 });
            }
            anterior = ia;
        }

        // Fileiras de tijolos.
        float passo = op.profundidadeTijolo + op.junta;
        int fileira = 0;
        for (float d = passo * 0.5f; d < total - passo * 0.3f; d += passo, fileira++)
        {
            Ponto(amostras, distancias, d, out Vector3 c, out Vector3 t);
            Vector3 r = Vector3.Cross(Vector3.up, t).normalized;
            float meia = op.largura * 0.5f;
            float desloc = (fileira % 2 == 0) ? 0f : (op.comprimentoTijolo + op.junta) * 0.5f;
            for (float x = -meia - desloc; x < meia; x += op.comprimentoTijolo + op.junta)
            {
                float x0 = Mathf.Max(x, -meia);
                float x1 = Mathf.Min(x + op.comprimentoTijolo, meia);
                if (x1 - x0 < 0.12f) continue;
                if (op.destruido && rnd.NextDouble() < 0.22) continue;

                float jx = (float)(rnd.NextDouble() - 0.5) * 0.02f;
                float jz = (float)(rnd.NextDouble() - 0.5) * 0.03f;
                float yaw = (float)(rnd.NextDouble() - 0.5) * (op.destruido ? 14f : 5f);
                float altura = op.alturaTijolo * (0.85f + (float)rnd.NextDouble() * 0.3f);
                int sub = rnd.NextDouble() < 0.3 ? 2 : 1;

                Vector3 centro = c + r * ((x0 + x1) * 0.5f + jx) + t * jz;
                Quaternion giro = Quaternion.AngleAxis(yaw, Vector3.up);
                Vector3 ex = giro * r * ((x1 - x0) * 0.5f);
                Vector3 ez = giro * t * (op.profundidadeTijolo * 0.5f);
                Tijolo(vertices, normais, tris[sub], terreno, centro, ex, ez, altura, origem,
                    op.destruido ? (float)(rnd.NextDouble() - 0.5) * 0.06f : 0f);
            }
        }

        var malha = new Mesh();
        if (vertices.Count > 65000) malha.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
        malha.SetVertices(vertices);
        malha.SetNormals(normais);
        malha.subMeshCount = 3;
        for (int i = 0; i < 3; i++) malha.SetTriangles(tris[i], i);
        malha.RecalculateBounds();
        return malha;
    }

    static void Tijolo(List<Vector3> v, List<Vector3> n, List<int> tri, Terrain terreno, Vector3 c,
        Vector3 ex, Vector3 ez, float altura, Vector3 origem, float inclinacao)
    {
        Vector3[] cantos = { c - ex - ez, c + ex - ez, c + ex + ez, c - ex + ez };
        float baseMin = float.MaxValue;
        var topo = new Vector3[4];
        for (int i = 0; i < 4; i++)
        {
            float h = Altura(terreno, cantos[i]);
            baseMin = Mathf.Min(baseMin, h);
            topo[i] = cantos[i];
            topo[i].y = h + altura + (i < 2 ? inclinacao : -inclinacao);
        }
        float chanfro = 0.025f;
        var meio = new Vector3[4];
        var dentro = new Vector3[4];
        for (int i = 0; i < 4; i++)
        {
            meio[i] = topo[i] - Vector3.up * chanfro;
            Vector3 paraCentro = (new Vector3(c.x, topo[i].y, c.z) - topo[i]);
            paraCentro.y = 0f;
            dentro[i] = topo[i] + paraCentro.normalized * chanfro * 1.4f;
        }
        var fundo = new Vector3[4];
        for (int i = 0; i < 4; i++) { fundo[i] = cantos[i]; fundo[i].y = baseMin - 0.12f; }

        Quad(v, n, tri, dentro[0], dentro[3], dentro[2], dentro[1], origem);
        for (int i = 0; i < 4; i++)
        {
            int j = (i + 1) % 4;
            Quad(v, n, tri, dentro[i], dentro[j], meio[j], meio[i], origem);
            Quad(v, n, tri, meio[i], meio[j], fundo[j], fundo[i], origem);
        }
    }

    static void Quad(List<Vector3> v, List<Vector3> n, List<int> tri, Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 origem)
    {
        // a, b, c, d em sentido horário vistos de fora (face da frente na Unity).
        Vector3 normal = Vector3.Cross(b - a, c - a).normalized;
        if (normal.sqrMagnitude < 0.5f) normal = Vector3.up;
        int i = v.Count;
        v.Add(a - origem); v.Add(b - origem); v.Add(c - origem); v.Add(d - origem);
        n.Add(normal); n.Add(normal); n.Add(normal); n.Add(normal);
        tri.AddRange(new[] { i, i + 1, i + 2, i, i + 2, i + 3 });
    }

    static float Altura(Terrain terreno, Vector3 p)
    {
        return terreno.SampleHeight(p) + terreno.transform.position.y;
    }

    static void Ponto(List<Vector3> amostras, List<float> dist, float d, out Vector3 p, out Vector3 t)
    {
        int i = 1;
        while (i < dist.Count - 1 && dist[i] < d) i++;
        float seg = Mathf.Max(dist[i] - dist[i - 1], 1e-5f);
        p = Vector3.Lerp(amostras[i - 1], amostras[i], (d - dist[i - 1]) / seg);
        t = amostras[i] - amostras[i - 1];
        t.y = 0f;
        t.Normalize();
    }

    static List<Vector3> AmostrarCurva(IList<Vector3> pts, float passo)
    {
        var saida = new List<Vector3>();
        for (int s = 0; s < pts.Count - 1; s++)
        {
            Vector3 p0 = pts[Mathf.Max(s - 1, 0)], p1 = pts[s], p2 = pts[s + 1], p3 = pts[Mathf.Min(s + 2, pts.Count - 1)];
            if (s == 0) p0 = p1 - (p2 - p1);
            if (s + 2 > pts.Count - 1) p3 = p2 + (p2 - p1);
            int n = Mathf.Max(2, Mathf.CeilToInt(Vector3.Distance(p1, p2) / passo));
            for (int k = 0; k < n; k++)
            {
                float u = k / (float)n;
                saida.Add(CatmullRom(p0, p1, p2, p3, u));
            }
        }
        saida.Add(pts[pts.Count - 1]);
        return saida;
    }

    static Vector3 CatmullRom(Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, float u)
    {
        float u2 = u * u, u3 = u2 * u;
        return 0.5f * ((2f * p1) + (-p0 + p2) * u + (2f * p0 - 5f * p1 + 4f * p2 - p3) * u2 + (-p0 + 3f * p1 - 3f * p2 + p3) * u3);
    }

    /// <summary>Remove a grama (detalhes do terreno) ao longo do caminho.</summary>
    public static int LimparGrama(Terrain terreno, IList<Vector3> pontosControle, float meiaLargura)
    {
        TerrainData td = terreno.terrainData;
        List<Vector3> amostras = AmostrarCurva(pontosControle, 0.3f);
        int res = td.detailResolution;
        Vector3 tp = terreno.transform.position;
        int removidos = 0;
        for (int layer = 0; layer < td.detailPrototypes.Length; layer++)
        {
            int[,] mapa = td.GetDetailLayer(0, 0, res, res, layer);
            bool mudou = false;
            foreach (Vector3 p in amostras)
            {
                int cx = Mathf.RoundToInt((p.x - tp.x) / td.size.x * res);
                int cy = Mathf.RoundToInt((p.z - tp.z) / td.size.z * res);
                int raio = Mathf.CeilToInt(meiaLargura / td.size.x * res) + 1;
                for (int y = cy - raio; y <= cy + raio; y++)
                for (int x = cx - raio; x <= cx + raio; x++)
                {
                    if (x < 0 || y < 0 || x >= res || y >= res) continue;
                    float wx = tp.x + (x + 0.5f) / res * td.size.x;
                    float wz = tp.z + (y + 0.5f) / res * td.size.z;
                    if (new Vector2(wx - p.x, wz - p.z).magnitude > meiaLargura) continue;
                    if (mapa[y, x] != 0) { mapa[y, x] = 0; mudou = true; removidos++; }
                }
            }
            if (mudou) td.SetDetailLayer(0, 0, layer, mapa);
        }
        return removidos;
    }
}
