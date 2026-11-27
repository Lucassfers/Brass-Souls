Autorização: a árvore de trabalho tem alterações locais de outras tarefas. Não mexa nelas. Não faça commit.

Goal: capturar o "depois" nas 8 câmeras salvas e montar a comparação antes × depois.

Files: UIReview/Visual/pincel_depois_<nome>.png (8), .boss/pincel/comparacao.png.

Unity: use SÓ unityMCP `execute_code`. NUNCA entre em Play, NUNCA salve a cena, NUNCA altere assets.
ready_for_tools:false com stale_status não bloqueia (confira EditorApplication.isCompiling/isPlaying; espere terminar).
Se a Scene_World_02 estiver suja (isDirty), salve uma CÓPIA com EditorSceneManager.SaveScene(scene, "UIReview/cena_copia.unity", true),
compare com o arquivo do disco (ignorando \r); se forem idênticas, siga; se não, pare e reporte o diff. Apague a cópia no fim.

1. Rode .boss/pincel/capturar.cs com prefixo "depois" para as 8 entradas de .boss/pincel/cameras.json (mesmas posições).
2. Monte .boss/pincel/comparacao.png com Python (Pillow): uma linha por vista, antes à esquerda e depois à direita,
   cada imagem a 640x360, com o nome da vista.

Done when: 8 PNG "depois" existem, luminância média > 10; comparacao.png tem 8 linhas; nenhum asset alterado.
