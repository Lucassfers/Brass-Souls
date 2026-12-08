using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

public static class ConstrutorVFXCombate
{
    private const string PastaTexturas = "Assets/Art/VFX/Texturas/Combate";
    private const string PastaMateriais = "Assets/Art/VFX/Materiais/Combate";
    private const string PastaPrefabs = "Assets/Prefabs/Visual FX/Combate";
    private const string CaminhoGerente = "Assets/Prefabs/World Managers/World Character Effects Manager.prefab";
    private const string NomeShader = "Universal Render Pipeline/Particles/Unlit";
    private const string GuidMaterialSangueAntigo = "19c73fd36c6145b184650b82dc9e46ce";
    private static readonly string[] PrefabsSangue =
    {
        "Assets/Prefabs/Visual FX/HitBlood.prefab",
        "Assets/Prefabs/Visual FX/HitBlood Critical.prefab"
    };
    private static readonly string[] Texturas =
    {
        "T_Faisca", "T_Brilho", "T_Estrela_Golpe", "T_Espinhos", "T_Anel", "T_Espirito", "T_Rastro_Arma",
        "T_Estrela_Golpe_Vazada", "T_Raio_Luz", "T_Nevoa", "T_Gota_Sangue"
    };
    private static readonly string[] Materiais =
    {
        "M_VFX_Faisca", "M_VFX_Brilho", "M_VFX_Estrela", "M_VFX_Espinhos", "M_VFX_Anel", "M_VFX_Espirito", "M_Rastro_Arma",
        "M_VFX_Estrela_Vazada", "M_VFX_Raio_Luz", "M_VFX_Nevoa", "M_VFX_Sangue"
    };
    private static readonly string[] Campos =
    {
        "blockSparksVFX", "hitImpactVFX", "deathVFX", "heavyGroundHitVFX", "parryVFX", "weaponTrailMaterial"
    };

    [MenuItem("Tools/Brass Souls/VFX/Construir efeitos de combate")]
    public static void Construir()
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode)
            throw new InvalidOperationException("Construa os efeitos fora do modo Play.");
        Shader shader = Shader.Find(NomeShader);
        if (shader == null) throw new InvalidOperationException("Shader URP ausente: " + NomeShader);
        foreach (string nome in Texturas)
            if (!File.Exists(PastaTexturas + "/" + nome + ".png"))
                throw new FileNotFoundException("Execute primeiro gerar_texturas_combate.py: " + nome);

        // Valida os seis campos antes de modificar assets. Os demais ficam intactos.
        GameObject gerente = PrefabUtility.LoadPrefabContents(CaminhoGerente);
        try
        {
            var componente = gerente.GetComponentInChildren<WorldCharacterEffectsManager>(true);
            if (componente == null) throw new InvalidOperationException("Gerente de efeitos não encontrado.");
            var serializado = new SerializedObject(componente);
            foreach (string campo in Campos)
            {
                SerializedProperty propriedade = serializado.FindProperty(campo);
                if (propriedade == null || propriedade.propertyType != SerializedPropertyType.ObjectReference)
                    throw new InvalidOperationException("Campo de referência ausente: " + campo);
            }

            CriarPasta(PastaMateriais);
            CriarPasta(PastaPrefabs);
            var materiais = new Material[Materiais.Length];
            for (int i = 0; i < materiais.Length; i++)
                materiais[i] = PrepararMaterial(Materiais[i], ImportarTextura(Texturas[i]), shader,
                    Materiais[i] == "M_VFX_Nevoa" || Materiais[i] == "M_VFX_Sangue");

            materiais[10].SetColor("_BaseColor", new Color(0.68f, 0.68f, 0.68f, 1f));
            EditorUtility.SetDirty(materiais[10]);
            foreach (string caminho in PrefabsSangue)
                SubstituirMaterialSangue(caminho, materiais[10]);

            GameObject bloqueio = SalvarPrefab("FX_Faiscas_Bloqueio", raiz => ConstruirBloqueio(raiz, materiais));
            GameObject golpe = SalvarPrefab("FX_Impacto_Golpe", raiz => ConstruirGolpe(raiz, materiais));
            GameObject pesado = SalvarPrefab("FX_Impacto_Pesado", raiz => ConstruirPesado(raiz, materiais));
            GameObject alma = SalvarPrefab("FX_Alma_Escapando", raiz => ConstruirAlma(raiz, materiais));
            UnityEngine.Object[] referencias = { bloqueio, golpe, alma, pesado, pesado, materiais[6] };
            serializado.Update();
            for (int i = 0; i < Campos.Length; i++)
            {
                SerializedProperty propriedade = serializado.FindProperty(Campos[i]);
                string antigo = CaminhoOuNulo(propriedade.objectReferenceValue);
                propriedade.objectReferenceValue = referencias[i];
                Debug.Log("VFX combate: " + Campos[i] + ": " + antigo + " -> " + CaminhoOuNulo(referencias[i]));
            }
            serializado.ApplyModifiedPropertiesWithoutUndo();
            if (PrefabUtility.SaveAsPrefabAsset(gerente, CaminhoGerente) == null)
                throw new IOException("Não foi possível salvar o gerente de efeitos.");

            AssetDatabase.SaveAssets();
            bool dependenciasLimpas = true;
            foreach (UnityEngine.Object asset in new UnityEngine.Object[] { bloqueio, golpe, pesado, alma, materiais[6] })
                dependenciasLimpas &= VerificarDependencias(asset);
            foreach (string caminho in PrefabsSangue)
                dependenciasLimpas &= VerificarDependencias(AssetDatabase.LoadAssetAtPath<GameObject>(caminho));
            Debug.Log("VFX combate: " + Texturas.Length + " texturas importadas, " + Materiais.Length + " materiais e 4 prefabs atualizados; " +
                "6 referências atribuídas no gerente. Dependências próprias: " + dependenciasLimpas + ".");
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(gerente);
        }
    }

    private static void CriarPasta(string caminho)
    {
        if (AssetDatabase.IsValidFolder(caminho)) return;
        string pai = caminho.Substring(0, caminho.LastIndexOf('/'));
        CriarPasta(pai);
        AssetDatabase.CreateFolder(pai, caminho.Substring(pai.Length + 1));
    }

    private static Texture2D ImportarTextura(string nome)
    {
        string caminho = PastaTexturas + "/" + nome + ".png";
        AssetDatabase.ImportAsset(caminho, ImportAssetOptions.ForceSynchronousImport);
        var importador = AssetImporter.GetAtPath(caminho) as TextureImporter;
        if (importador == null) throw new InvalidOperationException("Importador ausente: " + caminho);
        importador.textureType = TextureImporterType.Default;
        importador.wrapMode = TextureWrapMode.Clamp;
        importador.filterMode = FilterMode.Bilinear;
        importador.mipmapEnabled = true;
        importador.alphaSource = TextureImporterAlphaSource.FromInput;
        importador.alphaIsTransparency = true;
        importador.sRGBTexture = true;
        importador.npotScale = TextureImporterNPOTScale.None;
        importador.maxTextureSize = 512;
        importador.textureCompression = TextureImporterCompression.Uncompressed;
        importador.crunchedCompression = false;
        importador.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(caminho);
    }

    private static Material PrepararMaterial(string nome, Texture2D textura, Shader shader, bool alphaBlended)
    {
        string caminho = PastaMateriais + "/" + nome + ".mat";
        Material material = AssetDatabase.LoadAssetAtPath<Material>(caminho);
        if (material == null)
        {
            if (AssetDatabase.LoadMainAssetAtPath(caminho) != null)
                throw new InvalidOperationException("O destino não é um material: " + caminho);
            material = new Material(shader) { name = nome };
            AssetDatabase.CreateAsset(material, caminho);
        }
        AplicarTransparencia(material, textura, shader, alphaBlended);
        EditorUtility.SetDirty(material);
        return material;
    }

    private static void AplicarTransparencia(Material material, Texture2D textura, Shader shader, bool alphaBlended)
    {
        material.shader = shader;
        material.shaderKeywords = Array.Empty<string>();
        material.SetTexture("_BaseMap", textura);
        material.SetTextureScale("_BaseMap", Vector2.one);
        material.SetTextureOffset("_BaseMap", Vector2.zero);
        material.SetColor("_BaseColor", Color.white);
        material.SetTexture("_BumpMap", null);
        material.SetTexture("_EmissionMap", null);
        material.SetColor("_EmissionColor", Color.black);
        material.SetFloat("_Surface", 1f);
        material.SetFloat("_Blend", alphaBlended ? 0f : 2f);
        material.SetFloat("_BlendOp", (float)BlendOp.Add);
        material.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
        material.SetFloat("_DstBlend", (float)(alphaBlended ? BlendMode.OneMinusSrcAlpha : BlendMode.One));
        material.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
        material.SetFloat("_DstBlendAlpha", (float)(alphaBlended ? BlendMode.OneMinusSrcAlpha : BlendMode.One));
        material.SetFloat("_ZWrite", 0f);
        material.SetFloat("_Cull", (float)CullMode.Off);
        material.SetFloat("_AlphaClip", 0f);
        material.SetFloat("_AlphaToMask", 0f);
        material.SetFloat("_ColorMode", 0f);
        material.SetFloat("_FlipbookBlending", 0f);
        material.SetFloat("_SoftParticlesEnabled", 0f);
        material.SetFloat("_CameraFadingEnabled", 0f);
        material.SetFloat("_DistortionEnabled", 0f);
        material.SetFloat("_QueueOffset", 0f);
        material.SetOverrideTag("RenderType", "Transparent");
        material.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
        material.SetShaderPassEnabled("DepthOnly", false);
        material.SetShaderPassEnabled("ShadowCaster", false);
        material.renderQueue = (int)RenderQueue.Transparent;

        // O ShaderGUI do URP também sincroniza suas keywords específicas de partículas.
        var editor = UnityEditor.Editor.CreateEditor(material) as MaterialEditor;
        try { if (editor != null) editor.customShaderGUI?.ValidateMaterial(material); }
        finally { if (editor != null) UnityEngine.Object.DestroyImmediate(editor); }
    }

    private static GameObject SalvarPrefab(string nome, Action<GameObject> configurar)
    {
        Scene previa = EditorSceneManager.NewPreviewScene();
        GameObject raiz = null;
        try
        {
            raiz = EditorUtility.CreateGameObjectWithHideFlags(nome, HideFlags.HideAndDontSave);
            SceneManager.MoveGameObjectToScene(raiz, previa);
            raiz.hideFlags = HideFlags.None;
            configurar(raiz);
            // Mesmo caminho e nomes estáveis preservam o GUID e a correspondência dos filhos.
            GameObject salvo = PrefabUtility.SaveAsPrefabAsset(raiz, PastaPrefabs + "/" + nome + ".prefab");
            if (salvo == null) throw new IOException("Não foi possível salvar " + nome);
            return salvo;
        }
        finally
        {
            if (raiz != null) UnityEngine.Object.DestroyImmediate(raiz);
            EditorSceneManager.ClosePreviewScene(previa);
        }
    }

    private static ParticleSystem Sistema(GameObject objeto, Material material, float duracao,
        float vidaMin, float vidaMax, float tamanhoMin, float tamanhoMax, Color cor,
        int quantidadeMin = 1, int quantidadeMax = 1)
    {
        var sistema = objeto.AddComponent<ParticleSystem>();
        sistema.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
        var principal = sistema.main;
        principal.loop = false;
        principal.prewarm = false;
        principal.playOnAwake = true;
        principal.duration = duracao;
        principal.startDelay = 0f;
        principal.startLifetime = new ParticleSystem.MinMaxCurve(vidaMin, vidaMax);
        principal.startSpeed = 0f;
        principal.startSize = new ParticleSystem.MinMaxCurve(tamanhoMin, tamanhoMax);
        principal.startColor = cor;
        principal.simulationSpace = ParticleSystemSimulationSpace.World;
        principal.scalingMode = ParticleSystemScalingMode.Hierarchy;
        principal.stopAction = ParticleSystemStopAction.None;
        principal.cullingMode = ParticleSystemCullingMode.AlwaysSimulate;
        principal.maxParticles = 128;
        var emissao = sistema.emission;
        emissao.enabled = true;
        emissao.rateOverTime = 0f;
        emissao.rateOverDistance = 0f;
        emissao.SetBursts(quantidadeMax > 0
            ? new[] { new ParticleSystem.Burst(0f, (short)quantidadeMin, (short)quantidadeMax) }
            : Array.Empty<ParticleSystem.Burst>());
        var forma = sistema.shape;
        forma.enabled = false;
        var renderer = sistema.GetComponent<ParticleSystemRenderer>();
        renderer.sharedMaterial = material;
        renderer.renderMode = ParticleSystemRenderMode.Billboard;
        renderer.alignment = ParticleSystemRenderSpace.View;
        renderer.shadowCastingMode = ShadowCastingMode.Off;
        renderer.receiveShadows = false;
        renderer.lightProbeUsage = LightProbeUsage.Off;
        renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
        renderer.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
        renderer.maxParticleSize = 1f;
        renderer.SetActiveVertexStreams(new List<ParticleSystemVertexStream>
        {
            ParticleSystemVertexStream.Position, ParticleSystemVertexStream.Color, ParticleSystemVertexStream.UV
        });
        Desvanecer(sistema, 0f);
        return sistema;
    }

    private static GameObject Filho(GameObject raiz, string nome)
    {
        var filho = new GameObject(nome);
        filho.transform.SetParent(raiz.transform, false);
        return filho;
    }

    // Os valores RGB fornecidos já estão em espaço linear; HDR não multiplica o alfa.
    private static Color HDR(float r, float g, float b, float intensidade) =>
        new Color(r * intensidade, g * intensidade, b * intensidade, 1f);

    private static void Tamanho(ParticleSystem sistema, AnimationCurve curva)
    {
        var tamanho = sistema.sizeOverLifetime;
        tamanho.enabled = true;
        tamanho.size = new ParticleSystem.MinMaxCurve(1f, curva);
    }

    private static void CorAoLongo(ParticleSystem sistema, GradientColorKey[] cores, params GradientAlphaKey[] alfas)
    {
        var gradiente = new Gradient();
        gradiente.SetKeys(cores, alfas);
        var cor = sistema.colorOverLifetime;
        cor.enabled = true;
        cor.color = new ParticleSystem.MinMaxGradient(gradiente);
    }

    private static void Desvanecer(ParticleSystem sistema, float inicio, float alfa = 1f)
    {
        CorAoLongo(sistema, new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
            new GradientAlphaKey(alfa, inicio), new GradientAlphaKey(0f, 1f));
    }

    private static void SurgirEDesvanecer(ParticleSystem sistema, float pico, float entrada = 0.1f, float saida = 0.5f)
    {
        CorAoLongo(sistema, new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
            new GradientAlphaKey(0f, 0f), new GradientAlphaKey(pico, entrada),
            new GradientAlphaKey(pico, saida), new GradientAlphaKey(0f, 1f));
    }

    private static void RotacaoAleatoria(ParticleSystem sistema)
    {
        var principal = sistema.main;
        principal.startRotation = new ParticleSystem.MinMaxCurve(0f, 2f * Mathf.PI);
    }

    private static void Movimento(ParticleSystem sistema, float velocidadeMin, float velocidadeMax,
        float raio, float gravidade = 0f, bool cone = false)
    {
        var principal = sistema.main;
        principal.startSpeed = new ParticleSystem.MinMaxCurve(velocidadeMin, velocidadeMax);
        principal.gravityModifier = gravidade;
        var forma = sistema.shape;
        forma.enabled = true;
        forma.shapeType = cone ? ParticleSystemShapeType.Cone : ParticleSystemShapeType.Sphere;
        forma.radius = raio;
        forma.angle = 15f;
        forma.radiusThickness = 1f;
    }

    private static void Alongar(ParticleSystem sistema, float velocidade = 0.035f, float comprimento = 1f)
    {
        var renderer = sistema.GetComponent<ParticleSystemRenderer>();
        renderer.renderMode = ParticleSystemRenderMode.Stretch;
        renderer.velocityScale = velocidade;
        renderer.lengthScale = comprimento;
        renderer.cameraVelocityScale = 0f;
    }

    private static void Ruido(ParticleSystem sistema, float intensidade, float frequencia = 0.6f)
    {
        var ruido = sistema.noise;
        ruido.enabled = true;
        ruido.strength = intensidade;
        ruido.frequency = frequencia;
        ruido.scrollSpeed = 0.4f;
        ruido.quality = ParticleSystemNoiseQuality.High;
    }

    private static void ConstruirBloqueio(GameObject raiz, Material[] m)
    {
        ParticleSystem faiscas = Sistema(raiz, m[0], 0.5f, 0.45f, 0.9f, 0.06f, 0.1f, HDR(1f, 0.95f, 0.85f, 4f), 45, 60);
        Movimento(faiscas, 14f, 26f, 0.05f, 1f);
        Alongar(faiscas, 0.06f);
        var limite = faiscas.limitVelocityOverLifetime;
        limite.enabled = true;
        limite.limit = 5f;
        limite.dampen = 0.05f;
        // Compensa a cor inicial para chegar ao laranja linear (1, 0.55, 0.15).
        Color laranja = new Color(1f / 4f, 0.55f / 3.8f, 0.15f / 3.4f);
        CorAoLongo(faiscas, new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(laranja, 0.65f) },
            new GradientAlphaKey(1f, 0f), new GradientAlphaKey(0.8f, 0.35f), new GradientAlphaKey(0f, 1f));
        Tamanho(faiscas, AnimationCurve.Linear(0f, 1f, 1f, 0.5f));
        ParticleSystem pontos = Sistema(Filho(raiz, "Pontos"), m[1], 0.5f, 0.5f, 0.8f,
            0.03f, 0.05f, HDR(1f, 0.55f, 0.15f, 3f), 20, 30);
        Movimento(pontos, 6f, 12f, 0.05f, 1f);
        Desvanecer(pontos, 0.6f);
        ParticleSystem clarao = Sistema(Filho(raiz, "Clarão"), m[1], 0.09f, 0.09f, 0.09f, 1.6f, 1.6f, HDR(1f, 0.8f, 0.5f, 3f));
        Tamanho(clarao, AnimationCurve.Linear(0f, 0.6f, 1f, 1.2f));
    }

    private static void ConstruirGolpe(GameObject raiz, Material[] m)
    {
        ParticleSystem estrela = Sistema(raiz, m[2], 0.2f, 0.2f, 0.2f, 3.36f, 4.08f, HDR(1f, 0.95f, 0.85f, 3f));
        ParticleSystem estrelaVazada = Sistema(Filho(raiz, "Estrela_Vazada"), m[7], 0.2f, 0.2f, 0.2f,
            3.36f, 4.08f, HDR(1f, 0.95f, 0.85f, 3f));
        // Mesma semente e configuração inicial mantêm tamanho e rotação coincidentes.
        foreach (ParticleSystem camada in new[] { estrela, estrelaVazada })
        {
            camada.useAutoRandomSeed = false;
            camada.randomSeed = 12345;
            RotacaoAleatoria(camada);
            Tamanho(camada, new AnimationCurve(new Keyframe(0f, 0.55f, 3f, 3f),
                new Keyframe(0.25f, 1f, 0.5f, 0.5f), new Keyframe(1f, 1.15f, 0f, 0f)));
        }
        var coresEstrela = new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) };
        CorAoLongo(estrela, coresEstrela, new GradientAlphaKey(1f, 0f), new GradientAlphaKey(1f, 0.3f),
            new GradientAlphaKey(0f, 0.55f), new GradientAlphaKey(0f, 1f));
        CorAoLongo(estrelaVazada, coresEstrela, new GradientAlphaKey(0f, 0f), new GradientAlphaKey(0f, 0.3f),
            new GradientAlphaKey(1f, 0.55f), new GradientAlphaKey(0f, 1f));
        ParticleSystem riscos = Sistema(Filho(raiz, "Riscos"), m[0], 0.2f, 0.1f, 0.2f, 0.096f, 0.168f, HDR(1f, 0.95f, 0.85f, 2.5f), 8, 12);
        Movimento(riscos, 12f, 21.6f, 0.05f);
        Alongar(riscos);
        ParticleSystem brilho = Sistema(Filho(raiz, "Brilho"), m[1], 0.12f, 0.12f, 0.12f, 1.44f, 1.44f, HDR(1f, 0.95f, 0.85f, 3f));
        Desvanecer(brilho, 0f, 0.5f);
    }

    private static void ConstruirPesado(GameObject raiz, Material[] m)
    {
        Sistema(raiz, m[1], 0.12f, 0.12f, 0.12f, 2.52f, 2.52f, HDR(1f, 0.92f, 0.8f, 4f));
        ParticleSystem espinhos = Sistema(Filho(raiz, "Espinhos"), m[3], 0.4f, 0.4f, 0.4f, 4.68f, 5.4f, HDR(1f, 0.92f, 0.8f, 4f));
        RotacaoAleatoria(espinhos);
        Tamanho(espinhos, AnimationCurve.Linear(0f, 0.35f, 1f, 1.25f));
        Desvanecer(espinhos, 0.45f);
        ParticleSystem onda = Sistema(Filho(raiz, "Onda"), m[4], 0.35f, 0.35f, 0.35f, 1.8f, 1.8f, HDR(1f, 0.97f, 0.9f, 2f));
        var principalOnda = onda.main;
        principalOnda.startDelay = 0.05f;
        Tamanho(onda, new AnimationCurve(new Keyframe(0f, 0.8f, 5.2f, 5.2f), new Keyframe(1f, 3.4f, 0f, 0f)));
        Desvanecer(onda, 0f, 0.6f);
        ParticleSystem detritos = Sistema(Filho(raiz, "Detritos"), m[0], 0.6f, 0.25f, 0.6f, 0.03f, 0.05f, HDR(1f, 0.55f, 0.15f, 3f), 18, 26);
        Movimento(detritos, 6.4f, 16f, 0.1f, 1.8f);
        Alongar(detritos);
    }

    private static void ConstruirAlma(GameObject raiz, Material[] m)
    {
        raiz.transform.localRotation = Quaternion.Euler(-90f, 0f, 0f);
        ParticleSystem raios = Sistema(Filho(raiz, "Raios"), m[8], 0.2f, 2.4f, 3f,
            1f, 1f, HDR(0.45f, 0.9f, 1f, 1.8f), 0, 0);
        var emissaoRaios = raios.emission;
        emissaoRaios.SetBursts(new[] { new ParticleSystem.Burst(0.18f, (short)7) });
        var principalRaios = raios.main;
        principalRaios.startSize3D = true;
        principalRaios.startSizeX = new ParticleSystem.MinMaxCurve(0.22f, 0.35f);
        principalRaios.startSizeY = new ParticleSystem.MinMaxCurve(1.8f, 2.5f);
        principalRaios.startSizeZ = 1f;
        principalRaios.startRotation3D = false;
        principalRaios.startRotation = new ParticleSystem.MinMaxCurve(-55f * Mathf.Deg2Rad, 55f * Mathf.Deg2Rad);
        var rendererRaios = raios.GetComponent<ParticleSystemRenderer>();
        rendererRaios.renderMode = ParticleSystemRenderMode.Billboard;
        // O deslocamento de meia altura mantém a base no ponto, inclusive ao girar o leque.
        rendererRaios.pivot = new Vector3(0f, 0.5f, 0f);
        var tamanhoRaios = raios.sizeOverLifetime;
        tamanhoRaios.enabled = true;
        tamanhoRaios.separateAxes = true;
        tamanhoRaios.x = 1f;
        tamanhoRaios.y = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.EaseInOut(0f, 0.6f, 1f, 1f));
        tamanhoRaios.z = 1f;
        // Amostra uma transição suave no gradiente, cuja interpolação é linear entre chaves.
        CorAoLongo(raios, new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
            new GradientAlphaKey(0f, 0f), new GradientAlphaKey(0.35f, 0.04f),
            new GradientAlphaKey(0.7f, 0.08f), new GradientAlphaKey(0.7f, 0.4f),
            new GradientAlphaKey(0.590625f, 0.55f), new GradientAlphaKey(0.35f, 0.7f),
            new GradientAlphaKey(0.109375f, 0.85f), new GradientAlphaKey(0f, 1f));

        ParticleSystem nevoa = Sistema(Filho(raiz, "Nevoa"), m[9], 0.1f, 2f, 3f,
            0.8f, 0.8f, new Color(0.35f, 0.7f, 0.75f, 1f), 0, 0);
        var emissaoNevoa = nevoa.emission;
        emissaoNevoa.SetBursts(new[] { new ParticleSystem.Burst(0.08f, (short)6) });
        Movimento(nevoa, 0.15f, 0.4f, 0.25f);
        RotacaoAleatoria(nevoa);
        var rotacaoNevoa = nevoa.rotationOverLifetime;
        rotacaoNevoa.enabled = true;
        rotacaoNevoa.separateAxes = false;
        rotacaoNevoa.z = new ParticleSystem.MinMaxCurve(-20f * Mathf.Deg2Rad, 20f * Mathf.Deg2Rad);
        Tamanho(nevoa, AnimationCurve.Linear(0f, 1f, 1f, 1.3f / 0.8f));
        SurgirEDesvanecer(nevoa, 0.35f, 0.1f, 0.4f);

        ParticleSystem centelhas = Sistema(Filho(raiz, "Centelhas"), m[1], 1.4f, 1f, 2f, 0.02f, 0.04f, HDR(0.7f, 1f, 1f, 3f), 0, 0);
        var emissaoCentelhas = centelhas.emission;
        emissaoCentelhas.rateOverTime = 10f;
        Movimento(centelhas, 0.4f, 1.2f, 0.15f, 0f, true);
        Ruido(centelhas, 0.5f);
        SurgirEDesvanecer(centelhas, 1f);
        ParticleSystem nucleo = Sistema(Filho(raiz, "Nucleo"), m[1], 0.35f, 0.35f, 0.35f,
            0.8f, 0.8f, HDR(0.5f, 0.95f, 1f, 2f));
        Desvanecer(nucleo, 0f);
    }

    private static string CaminhoOuNulo(UnityEngine.Object asset) =>
        asset == null ? "(nenhum)" : AssetDatabase.GetAssetPath(asset);

    private static void SubstituirMaterialSangue(string caminho, Material novo)
    {
        GameObject raiz = PrefabUtility.LoadPrefabContents(caminho);
        try
        {
            bool alterado = false;
            foreach (ParticleSystemRenderer renderer in raiz.GetComponentsInChildren<ParticleSystemRenderer>(true))
            {
                Material antigo = renderer.sharedMaterial;
                if (antigo == null || AssetDatabase.AssetPathToGUID(AssetDatabase.GetAssetPath(antigo)) != GuidMaterialSangueAntigo)
                    continue;
                renderer.sharedMaterial = novo;
                alterado = true;
                string objeto = renderer.name;
                for (Transform pai = renderer.transform.parent; pai != null; pai = pai.parent)
                    objeto = pai.name + "/" + objeto;
                Debug.Log(caminho + "/" + objeto + ": " + CaminhoOuNulo(antigo) + " -> " + CaminhoOuNulo(novo));
            }
            if (alterado && PrefabUtility.SaveAsPrefabAsset(raiz, caminho) == null)
                throw new IOException("Não foi possível salvar " + caminho);
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(raiz);
        }
    }

    private static bool VerificarDependencias(UnityEngine.Object asset)
    {
        string caminho = AssetDatabase.GetAssetPath(asset);
        bool valido = true;
        foreach (string dependencia in AssetDatabase.GetDependencies(caminho, true))
        {
            // Os efeitos só podem depender de arquivos do próprio projeto ou de pacotes da Unity.
            if (dependencia.StartsWith("Assets/Art/", StringComparison.OrdinalIgnoreCase) ||
                dependencia.StartsWith("Assets/Prefabs/", StringComparison.OrdinalIgnoreCase) ||
                dependencia.StartsWith("Assets/Scripts/", StringComparison.OrdinalIgnoreCase) ||
                dependencia.StartsWith("Packages/", StringComparison.OrdinalIgnoreCase)) continue;
            Debug.LogError("VFX combate: dependência externa em " + caminho + " -> " + dependencia, asset);
            valido = false;
        }
        return valido;
    }
}
