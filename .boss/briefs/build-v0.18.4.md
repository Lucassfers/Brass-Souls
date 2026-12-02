# Build v0.18.4 (Windows)

Branch atual: chore/build-v0.18.4. NÃO troque de branch, NÃO faça commit/push.

1. Em ProjectSettings/ProjectSettings.asset mude somente `bundleVersion: 0.18.3` para `bundleVersion: 0.18.4`
   (de preferência via Unity: PlayerSettings.bundleVersion = "0.18.4" e salvar o projeto; o diff final deve ser só essa linha).
2. Use o unityMCP (editor já aberto). Confirme que o editor NÃO está em Play Mode antes de qualquer refresh.
   Gere a build Windows 64 (StandaloneWindows64) com as cenas habilitadas em EditorBuildSettings, mesmas opções das builds anteriores,
   saída: D:\Programacao\BrassSouls_Builds\v0.18.4\Projeto Souls.exe
3. Confira que a build terminou com Succeeded e sem erros no console.
4. Compacte a pasta v0.18.4 em D:\Programacao\BrassSouls_Builds\Projeto_Souls_v0.18.4_Windows.zip
   (mesma estrutura do zip v0.18.3; sem a pasta *_BurstDebugInformation_DoNotShip se o zip v0.18.3 não a tiver).
5. Não altere cenas, prefabs nem outros arquivos. Relate: resultado da build, tamanho do zip, `git status --short`.
