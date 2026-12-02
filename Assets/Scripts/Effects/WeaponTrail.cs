using System.Collections.Generic;
using UnityEngine;

// RASTRO DA LÂMINA: FITA ENTRE O CABO E A PONTA DO BoxCollider DA ARMA, DESENHADA ENQUANTO O COLISOR DE DANO ESTÁ ABERTO.
// CRIADO SOB DEMANDA PELO DamageCollider; A MALHA FICA NUM OBJETO SOLTO NO MUNDO PARA NÃO SEGUIR A ARMA.
public class WeaponTrail : MonoBehaviour
{
    const float duracao = 0.22f; // QUANTO TEMPO CADA PEDAÇO DO RASTRO VIVE
    const float continuacao = 0.08f; // A JANELA DE DANO É CURTA: O RASTRO SEGUE A LÂMINA UM POUCO DEPOIS DELA FECHAR
    const int maxAmostras = 40;

    struct Amostra { public Vector3 cabo, ponta; public float tempo; }

    BoxCollider lamina;
    Vector3 caboLocal, pontaLocal;
    readonly List<Amostra> amostras = new List<Amostra>();
    GameObject objetoMalha;
    Mesh malha;
    Color cor;
    bool emitindo;
    float emitirAte;

    readonly List<Vector3> verts = new List<Vector3>();
    readonly List<Vector2> uvs = new List<Vector2>();
    readonly List<Color> cores = new List<Color>();
    readonly List<int> tris = new List<int>();

    public static WeaponTrail Criar(BoxCollider lamina, Material material, Color cor)
    {
        WeaponTrail t = lamina.gameObject.AddComponent<WeaponTrail>();
        t.lamina = lamina;
        t.cor = cor;

        // O EIXO MAIS LONGO DO COLISOR É O COMPRIMENTO DA LÂMINA
        Vector3 s = lamina.size;
        Vector3 eixo = s.x >= s.y && s.x >= s.z ? Vector3.right : (s.y >= s.z ? Vector3.up : Vector3.forward);
        float meio = Vector3.Dot(s, eixo) * 0.5f;
        t.caboLocal = lamina.center - eixo * meio;
        t.pontaLocal = lamina.center + eixo * meio;

        t.objetoMalha = new GameObject("Rastro_" + lamina.name);
        t.malha = new Mesh { name = "Rastro" };
        t.malha.MarkDynamic();
        t.objetoMalha.AddComponent<MeshFilter>().sharedMesh = t.malha;
        MeshRenderer r = t.objetoMalha.AddComponent<MeshRenderer>();
        r.sharedMaterial = material;
        r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        r.receiveShadows = false;
        return t;
    }

    public void SetEmitindo(bool valor)
    {
        if (valor) emitindo = true;
        else if (emitindo) { emitindo = false; emitirAte = Time.time + continuacao; }
    }

    void LateUpdate()
    {
        float agora = Time.time;
        amostras.RemoveAll(a => agora - a.tempo > duracao);

        if ((emitindo || agora < emitirAte) && lamina != null)
        {
            Transform tr = lamina.transform;
            amostras.Add(new Amostra { cabo = tr.TransformPoint(caboLocal), ponta = tr.TransformPoint(pontaLocal), tempo = agora });
            if (amostras.Count > maxAmostras) amostras.RemoveAt(0);
        }

        ConstruirMalha(agora);
    }

    void ConstruirMalha(float agora)
    {
        malha.Clear();
        if (amostras.Count < 2) return;

        verts.Clear(); uvs.Clear(); cores.Clear(); tris.Clear();
        // shortcut: uma fatia por quadro, sem suavizar a curva; em FPS baixo o arco fica facetado — suavizar (Catmull-Rom) se incomodar.
        for (int i = 0; i < amostras.Count; i++)
        {
            Amostra a = amostras[i];
            float idade = Mathf.Clamp01((agora - a.tempo) / duracao); // 0 = NOVO (NA LÂMINA), 1 = SUMINDO
            Color c = cor;
            c.a *= 1f - idade;
            verts.Add(a.cabo); verts.Add(a.ponta);
            uvs.Add(new Vector2(idade, 0f)); uvs.Add(new Vector2(idade, 1f));
            cores.Add(c); cores.Add(c);

            if (i > 0)
            {
                int b = (i - 1) * 2;
                tris.Add(b); tris.Add(b + 1); tris.Add(b + 2);
                tris.Add(b + 1); tris.Add(b + 3); tris.Add(b + 2);
            }
        }

        malha.SetVertices(verts);
        malha.SetUVs(0, uvs);
        malha.SetColors(cores);
        malha.SetTriangles(tris, 0);
        malha.RecalculateBounds();
    }

    void OnDisable()
    {
        emitindo = false;
        emitirAte = 0f;
        amostras.Clear();
        if (malha != null) malha.Clear();
    }

    void OnDestroy()
    {
        if (objetoMalha != null) Destroy(objetoMalha);
        if (malha != null) Destroy(malha);
    }
}
