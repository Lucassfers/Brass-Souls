Autorização: a árvore de trabalho tem alterações locais de outras tarefas. Não mexa nelas. Não faça commit.

Goal: capturar imagens "antes" do vilarejo e do terreno da Scene_World_02 na Unity, com câmeras salvas para repetir depois.

Files (criar): .boss/pincel/cameras.json, .boss/pincel/capturar.cs (o C# que você usou, para reuso),
UIReview/Visual/pincel_antes_<nome>.png (pasta ignorada pelo git).

Unity: o Editor está aberto (Unity 6000.0.70f1), fora do Play. Use SÓ a ferramenta unityMCP `execute_code` (C# no Editor);
as outras ferramentas do unityMCP são rejeitadas no codex exec. Se mcpforunity://editor/state disser ready_for_tools:false
com stale_status, ignore: confira EditorApplication.isCompiling/isPlaying pelo próprio execute_code.
NUNCA entre em Play Mode. NUNCA salve a cena. NUNCA altere assets.

Passos:
1. Abra Assets/Scenes/Scene_World_02.unity (EditorSceneManager.OpenScene, modo Single). Se a cena ativa tiver alteração
   não salva, pare e reporte.
2. Ache as instâncias de SM_Casa_Grande, SM_Casa_Pequena, SM_Casa_Roda_Dagua (e _Destruida) do vilarejo e escolha 5 vistas
   (posição + rotação da câmera, FOV 50, perspectiva de jogador ~1.7 m de altura quando fizer sentido):
   - parede: parede de reboco de uma casa a ~4 m, ocupando a maior parte do quadro;
   - madeira: porta/tábuas/cantoneiras de madeira a ~3 m;
   - telhado: vista de cima de ~2 casas mostrando telhado;
   - rua: vista de rua com 3+ casas a 10-20 m;
   - terreno: vista aberta de terreno/grama/terra fora do vilarejo (~30 m), com chão de terra visível.
   Confira cada vista com raycast/bounds para ela não nascer dentro de parede.
3. Para cada vista: câmera TEMPORÁRIA (GameObject novo), UniversalAdditionalCameraData.renderPostProcessing = true,
   RenderTexture 1280x720, Render(), grava PNG em UIReview/Visual/pincel_antes_<nome>.png, destrói a câmera e a RT.
   A grama de runtime só aparece se o GrassComputeScript da cena receber a câmera: atribua por reflexão o campo
   m_MainCamera do GrassComputeScript à câmera temporária e invoque Update antes do Render; restaure o valor depois.
4. Grave .boss/pincel/cameras.json: [{"nome","pos":[x,y,z],"rot":[x,y,z],"fov"}] e .boss/pincel/capturar.cs com o C#
   parametrizado por prefixo ("antes"/"depois") para reuso.

Done when: os 5 PNG existem e não são pretos/vazios (média de luminância > 10), cameras.json tem 5 entradas,
`git status --short -- Assets ProjectSettings` não mostra NADA novo causado por você (compare com o estado inicial:
" M Assets/Art/UI/BrassSouls/Fonts/Cinzel HUD SDF.asset" já existia). Liste os caminhos dos PNG no fim.
