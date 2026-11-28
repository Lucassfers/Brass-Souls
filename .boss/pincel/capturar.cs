// Corpo para unityMCP execute_code. Troque o prefixo para "depois" quando necessário.
string prefixo = "antes";
if (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Editor ocupado ou em Play Mode");
var cena = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
if (cena.path != "Assets/Scenes/Scene_World_02.unity" || cena.isDirty)
    throw new System.InvalidOperationException("Cena incorreta ou com alterações não salvas");
string json = System.IO.File.ReadAllText(".boss/pincel/cameras.json");
string numero = @"(-?\d+(?:\.\d+)?)";
string padrao = "\\{\\s*\\\"nome\\\"\\s*:\\s*\\\"([^\\\"]+)\\\"\\s*,\\s*\\\"pos\\\"\\s*:\\s*\\[\\s*" + numero + @"\s*,\s*" + numero + @"\s*,\s*" + numero + "\\s*\\]\\s*,\\s*\\\"rot\\\"\\s*:\\s*\\[\\s*" + numero + @"\s*,\s*" + numero + @"\s*,\s*" + numero + "\\s*\\]\\s*,\\s*\\\"fov\\\"\\s*:\\s*" + numero + @"\s*\}";
var entradas = System.Text.RegularExpressions.Regex.Matches(json, padrao);
if (entradas.Count != 5) throw new System.InvalidOperationException("Esperadas cinco câmeras");
var gramas = new System.Collections.Generic.List<MonoBehaviour>();
foreach (var m in UnityEngine.Object.FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Include, FindObjectsSortMode.None))
    if (m && m.GetType().Name == "GrassComputeScript" && m.isActiveAndEnabled) gramas.Add(m);
if (gramas.Count == 0) throw new System.InvalidOperationException("GrassComputeScript ativo não encontrado");
System.IO.Directory.CreateDirectory("UIReview/Visual");
var relatorio = new System.Text.StringBuilder();
foreach (System.Text.RegularExpressions.Match entrada in entradas) {
    var g = entrada.Groups;
    float[] n = new float[7];
    for (int i = 0; i < n.Length; i++) n[i] = float.Parse(g[i + 2].Value, System.Globalization.CultureInfo.InvariantCulture);
    var pos = new Vector3(n[0], n[1], n[2]);
    var obstaculos = Physics.OverlapSphere(pos, 0.15f);
    if (obstaculos.Length != 0) throw new System.InvalidOperationException(g[1].Value + ": posição obstruída por " + obstaculos[0].name);
    var go = new GameObject("Captura temporária");
    go.hideFlags = HideFlags.HideAndDontSave;
    RenderTexture rt = null; Texture2D imagem = null;
    var anterior = RenderTexture.active;
    var campos = new System.Collections.Generic.List<System.Reflection.FieldInfo>();
    var valores = new System.Collections.Generic.List<object>();
    try {
        go.transform.position = pos; go.transform.rotation = Quaternion.Euler(n[3], n[4], n[5]);
        var camera = go.AddComponent<Camera>(); camera.enabled = false; camera.fieldOfView = n[6];
        camera.nearClipPlane = 0.1f; camera.farClipPlane = 1000f;
        go.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>().renderPostProcessing = true;
        rt = new RenderTexture(1280, 720, 24); camera.targetTexture = rt;
        foreach (var grama in gramas) {
            var tipo = grama.GetType(); var flags = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic;
            var campo = tipo.GetField("m_MainCamera", flags); var update = tipo.GetMethod("Update", flags);
            if (campo == null || update == null) throw new System.InvalidOperationException("Campo ou Update da grama indisponível");
            campos.Add(campo); valores.Add(campo.GetValue(grama)); campo.SetValue(grama, camera); update.Invoke(grama, null);
        }
        camera.Render(); RenderTexture.active = rt;
        imagem = new Texture2D(1280, 720, TextureFormat.RGB24, false); imagem.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0); imagem.Apply();
        var pixels = imagem.GetPixels32(); double soma = 0;
        foreach (var cor in pixels) soma += 0.2126 * cor.r + 0.7152 * cor.g + 0.0722 * cor.b;
        double media = soma / pixels.Length;
        if (media <= 10) throw new System.InvalidOperationException(g[1].Value + ": imagem escura: " + media);
        string arquivo = "UIReview/Visual/pincel_" + prefixo + "_" + g[1].Value + ".png";
        System.IO.File.WriteAllBytes(arquivo, imagem.EncodeToPNG());
        relatorio.AppendLine(arquivo + " luminância=" + media.ToString("F2", System.Globalization.CultureInfo.InvariantCulture));
    } finally {
        for (int i = 0; i < campos.Count; i++) campos[i].SetValue(gramas[i], valores[i]);
        RenderTexture.active = anterior;
        if (imagem) UnityEngine.Object.DestroyImmediate(imagem);
        if (rt) { rt.Release(); UnityEngine.Object.DestroyImmediate(rt); }
        UnityEngine.Object.DestroyImmediate(go);
    }
}
return relatorio.ToString();
