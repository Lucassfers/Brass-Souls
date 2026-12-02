Contexto: branch feat/renascimento-na-caldeira. Há alterações não commitadas de outras tarefas e do usuário: NÃO toque nelas. NÃO use o unityMCP (bloqueado para você); o Claude roda menus e testa na Unity. Outro agente está criando Assets/Scripts/Editor/TrocarFogoPorCFXR.cs ao mesmo tempo: não mexa nele.

Problema: Assets/Art/Environment/Shaders/VaporVolumetrico.shader (usado por Caldeira_Vapor_Volume.mat, Fumaca_Incendio_Volume.mat, Fumaca_Cidadela_Volume.mat) derruba o FPS quando a câmera chega perto. Diagnóstico:
- raymarch por pixel; de perto o cubo cobre a tela inteira (ZTest Always, Cull Front), então são ~2 milhões de pixels × até 28 passos;
- CADA amostra de densidade chama WorleyF1 procedural (27 células × PuffHash com 3 sin) e, com detalhe, uma segunda WorleyF1 (×2.3); as sondas de sombra chamam VaporDensity mais 2 vezes por passo → até ~4 WorleyF1 = ~108 hashes com sin por passo por pixel.
O visual atual é aprovado pelo usuário ("bem mais lindo"): o resultado tem de ficar visualmente igual ou quase.

Goal: deixar o vapor barato de perto mantendo o visual.

Files (só estes):
- Assets/Art/Environment/Shaders/VaporVolumetrico.shader
- NOVO: Assets/Scripts/Editor/GeradorRuidoVapor.cs (gera a textura 3D)
- Os 3 .mat acima: só para receber a referência da textura nova e, se necessário, novos parâmetros (o gerador pode atribuir via código; não edite YAML à mão).
- A textura gerada: Assets/Art/Environment/Shaders/Textures/Vapor_Worley3D.asset (criada pelo menu, não por você).

Mudanças:
1. Textura 3D pré-calculada no lugar da WorleyF1 procedural:
   - GeradorRuidoVapor: `[MenuItem("Tools/Brass Souls/VFX/Gerar ruído 3D do vapor")]`. Gera Texture3D 128³, formato R8 (ou R16 se R8 mostrar degraus; justifique), wrapMode Repeat, filterMode Bilinear, mipmaps off. Conteúdo = WorleyF1 PERIÓDICO com período P = 8 células por repetição (o hash da célula usa a célula módulo P, para emendar sem costura), usando exatamente a mesma PuffHash do shader (mesmas constantes) para manter a cara dos puffs. Valor salvo = saturate(F1) (o shader usava 1 - saturate(F1)).
   - Depois de salvar, atribui a textura em `_PuffTex` nos 3 materiais (Undo + SetDirty + SaveAssets).
   - Shader: propriedade `_PuffTex ("Puffs 3D", 3D) = "black" {}` e `_PuffPeriod` interno = 8 (constante no HLSL). Função `float WorleyTex(float3 q) { return SAMPLE_TEXTURE3D_LOD(_PuffTex, sampler_PuffTex, q / 8.0, 0).r; }` substituindo WorleyF1(q) e WorleyF1(q*2.3).
   - Mantenha a WorleyF1 procedural no arquivo atrás de `#pragma shader_feature_local _ _VAPOR_RUIDO_PROCEDURAL` (keyword desligada por padrão) para o usuário comparar; com a keyword desligada usa a textura.
2. Sondas de sombra baratas: nas duas chamadas de VaporDensity para luz, passe um modo "só forma" que pula o ruído quando possível OU use 1 amostra de textura sem detalhe (já é detail=false). Não remova as sondas: elas fazem os tons toon. Uma sonda (a de 2.5×) pode ser removida se o visual não mudar — prefira manter as duas, agora baratas.
3. Escala de passos pela cobertura de tela: hoje stepCount cai com a proximidade (camDist/_FullQualityDistance), mas _FullQualityDistance=25/400 nos materiais de incêndio/cidadela faz ele ficar sempre no mínimo de perto; mantenha a lógica e não aumente passos.
4. Nada de mudar cores, forma, parâmetros visuais, blend, fila, ZTest/Cull.

Rules: comentários no estilo do arquivo; HLSL compatível com URP do projeto (Unity 6000.0, target 3.5 ok para Texture3D); não renomear propriedades existentes; não commitar.

Done when: shader e script escritos; explique no relatório (curto) a estimativa de custo por passo antes/depois e qualquer risco visual (ex.: período 8 repetindo em fumaça grande — Fumaca_Cidadela usa _PuffScale? confira o valor nos .mat e diga se a repetição aparece).
