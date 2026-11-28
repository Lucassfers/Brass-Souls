Autorização: a árvore de trabalho tem alterações locais de outras tarefas. Não mexa nelas. Não faça commit.

Goal: acrescentar 3 vistas às câmeras salvas e capturar o "antes" delas na Scene_World_02.

Files: .boss/pincel/cameras.json (acrescentar 3 entradas, manter as 5), UIReview/Visual/pincel_antes_{cidadela,portao,arvore}.png.

Unity: use SÓ a ferramenta unityMCP `execute_code`. NUNCA entre em Play, NUNCA salve a cena, NUNCA altere assets.
ready_for_tools:false com stale_status não bloqueia (confira EditorApplication.isCompiling/isPlaying).
Reaproveite .boss/pincel/capturar.cs (câmera temporária, renderPostProcessing, RT 1280x720, truque do GrassComputeScript).
A Scene_World_02 já deve estar aberta; se não estiver, abra (Single). Se houver alteração não salva, pare e reporte.

Vistas novas (confira com raycast/bounds para não nascer dentro de nada):
- cidadela: instância de SM_Cidadela_Ordem enquadrada a uma distância em que paredes e telhado ocupem metade do quadro;
- portao: instância de SM_Arena_Portao_Grande de frente, a ~8 m, portão inteiro no quadro;
- arvore: uma árvore Genshin (árvore de terreno ou GameObject "Arvore Genshin") a ~4 m, tronco no centro, altura do olho 1.7 m.

Done when: os 3 PNG existem e não estão pretos (média de luminância > 10); cameras.json tem 8 entradas; nenhum asset alterado.
