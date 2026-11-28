if (EditorApplication.isPlaying || EditorApplication.isCompiling) throw new System.Exception("Editor not ready");
System.IO.Directory.CreateDirectory("UIReview/Visual/poco");
Vector3[] positions = {new Vector3(-2.2f,2.6f,21.8f),new Vector3(-4.0f,2.4f,22.6f)};
Vector3[] targets = {new Vector3(-5.0f,1.2f,24.0f),new Vector3(-5.0f,1.3f,24.0f)};
for (int i=0;i<2;i++) {
    var go = new GameObject("Poco03_TemporaryCamera");
    go.hideFlags = HideFlags.HideAndDontSave;
    var cam = go.AddComponent<Camera>();
    if (Camera.main != null) cam.CopyFrom(Camera.main);
    cam.enabled = false;
    cam.fieldOfView = 50f; cam.nearClipPlane = 0.05f; cam.aspect = 1280f/720f;
    cam.transform.position = positions[i]; cam.transform.LookAt(targets[i]);
    var data = go.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
    data.renderPostProcessing = true;
    if (Camera.main != null) {
        var mainData = Camera.main.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
        if (mainData != null) { data.volumeLayerMask = mainData.volumeLayerMask; data.antialiasing = mainData.antialiasing; }
    }
    data.volumeTrigger = cam.transform;
    var rt = new RenderTexture(1280,720,24,RenderTextureFormat.ARGB32);
    var previous = RenderTexture.active;
    Texture2D png = null;
    try {
        rt.Create(); cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
        png = new Texture2D(1280,720,TextureFormat.RGB24,false);
        png.ReadPixels(new Rect(0,0,1280,720),0,0); png.Apply();
        System.IO.File.WriteAllBytes("UIReview/Visual/poco/depois_"+i+".png",png.EncodeToPNG());
    } finally {
        cam.targetTexture = null; RenderTexture.active = previous; rt.Release();
        if (png != null) UnityEngine.Object.DestroyImmediate(png);
        UnityEngine.Object.DestroyImmediate(rt); UnityEngine.Object.DestroyImmediate(go);
    }
}
return "PNG 1280x720; FOV 50; near 0.05; renderPostProcessing=true; both temporary cameras released and destroyed; Play="+EditorApplication.isPlaying;
