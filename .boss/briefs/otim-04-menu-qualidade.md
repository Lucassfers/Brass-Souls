Leia antes: `.boss/briefs/otim-00-contexto.md` e `Assets/Scripts/Utility/PerformanceOverlay.cs` (siga o mesmo padrão de bootstrap, Canvas criado em runtime e leitura de teclado).

Goal: ao abrir o jogo, aplicar o preset gráfico e o limite de FPS salvos; um painel no F4 permite trocar os dois durante o jogo.

Files (só este): criar `Assets/Scripts/Utility/GraphicsQualityManager.cs` (+ .meta gerado pela Unity).
Pré-requisito já feito: níveis de qualidade "Baixo", "Médio" e "Alto" em QualitySettings e `GrassComputeScript.DrawDistanceScale` (estático).

Comportamento:
- `[RuntimeInitializeOnLoadMethod(BeforeSceneLoad)]` cria o objeto com `DontDestroyOnLoad`, singleton `public static GraphicsQualityManager Instance`.
  Não faz nada se `Application.isBatchMode`.
- Presets, procurados pelo NOME em `QualitySettings.names` (nunca por índice fixo): "Baixo", "Médio", "Alto".
  `QualitySettings.SetQualityLevel(i, true)` e `GrassComputeScript.DrawDistanceScale` = 0,5 / 0,7 / 1,0.
  Se o nome não existir, registre um aviso e não troque.
- Limite de FPS (aplique DEPOIS do SetQualityLevel, porque o nível redefine o vSync): VSync (padrão: vSyncCount 1, targetFrameRate -1),
  30, 60, 120, 144 (vSyncCount 0, targetFrameRate N), "Sem limite" (vSyncCount 0, targetFrameRate -1).
- PlayerPrefs: `BrassSouls.Graphics.Preset` (string, padrão "Alto") e `BrassSouls.Graphics.FpsLimit` (int, padrão 0 = VSync). Salve a cada mudança.
- API pública (usada nos testes): `void SetPreset(string nome)`, `void SetFpsLimit(int indice)`, `string CurrentPreset`, `int CurrentFpsLimit`.
- Só no Editor (`#if UNITY_EDITOR`): guarde o NOME do nível de qualidade ao iniciar e restaure-o (por nome) em `Application.quitting`,
  para o Play Mode não deixar `m_CurrentQuality` alterado no projeto. Medido pelo Claude: em Play no Editor, `QualitySettings.names`
  omite o nível "Mobile" (excluído do Standalone) e os índices andam uma casa; por isso nunca guarde nem use índice.

Painel (só teclado; o botão esquerdo do mouse é ataque, então não use botões clicáveis nem EventSystem):
- F4 abre e fecha; Esc também fecha. ↑/↓ escolhe a linha; ←/→ muda o valor e aplica na hora.
- Canvas próprio em Screen Space Overlay, `sortingOrder` 1001 (o overlay F3 usa 1000), painel escuro translúcido no centro,
  texto TMP com a fonte padrão: título "Gráficos", linhas "Qualidade: ◄ Alto ►" e "Limite de FPS: ◄ VSync ►" (linha selecionada destacada),
  rodapé "↑↓ escolher · ←→ alterar · F4 fechar".
- Leitura de teclado igual ao PerformanceOverlay (`Keyboard.current` com `#if ENABLE_INPUT_SYSTEM`, senão `Input.GetKeyDown`).

Done when (`execute_code`, sem Play Mode):
- `AssetDatabase.Refresh()`; depois `EditorUtility.scriptCompilationFailed == false`.
- Reflexão confirma o método de bootstrap com `RuntimeInitializeLoadType.BeforeSceneLoad` e a API pública acima.
- `git status --short` mostra só o novo .cs e o .meta.
