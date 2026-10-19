# Plano: testes de FPS com Unity Test Framework e contador de FPS no HUD

Branch: `feat/testes-de-fps` (criada a partir da `dev` em 2026-10-18).

## Objetivo

1. Medir o desempenho (frames por segundo) do jogo de forma automatizada e repetível,
   usando o Unity Test Framework com o pacote Performance Testing.
2. Exibir FPS, tempo de CPU/GPU, memória RAM e de vídeo, contadores de render e ping
   em tempo real na interface do jogo, com uma tecla para alternar a exibição.

## Contexto levantado no projeto

| Item | Situação atual |
|------|----------------|
| Unity | 6000.0.70f1, URP 17.3 |
| Multiplayer | Netcode for GameObjects 2.11.0 |
| Test Framework | `com.unity.test-framework` 1.6.0 já instalado |
| Performance Testing | `com.unity.test-framework.performance` 3.2.1 já instalado |
| Testes existentes | Nenhum. Não há pasta `Assets/Tests` nem `.asmdef` no código do jogo |
| Assembly do jogo | Tudo compila no `Assembly-CSharp` (sem asmdef) |
| Cenas na Build Settings | `Scene_Main_Menu_01` (índice 0) e `Scene_World_01` (índice 1) |
| Host de rede | `TittleScreenManager.StartNetworkAsHost()` chama `NetworkManager.Singleton.StartHost()` |
| Entrada no mundo | `WorldSaveGameManager.LoadWorldScene()` exige jogador spawnado e carrega a cena pelo índice |
| HUD | Prefab `Assets/Prefabs/World Managers/Player UI Manager.prefab`, instanciado na cena do menu, marcado com `DontDestroyOnLoad` |
| Scripts do HUD | `PlayerUIManager`, `PlayerUIHudManager`, e a camada visual em `Assets/Art/UI/BrassSouls/Scripts` (namespace `BrassSouls.UI`) |
| Fonte do HUD | `Assets/Art/UI/BrassSouls/Fonts/Cinzel HUD SDF.asset` (TextMeshPro) |

Nenhum pacote novo precisa ser instalado.

## Restrição técnica importante

Um `.asmdef` de testes **não pode referenciar o `Assembly-CSharp`** (assembly
predefinido da Unity). Isso define duas decisões:

- Os testes de FPS não vão depender de tipos do jogo. Eles carregam a cena pelo
  nome e medem frames com a API `Measure`. Isso é suficiente para o objetivo.
- O contador de FPS do HUD fica no `Assembly-CSharp` como os outros scripts.
  Se no futuro quisermos testá-lo diretamente, ele pode ser movido para um
  pequeno asmdef próprio. Isso fica fora do escopo desta branch.

## Fase 1: painel de desempenho na interface do jogo (implementada)

### Entregáveis

1. **Script `Assets/Scripts/Utility/PerformanceOverlay.cs`**
   - Calcula o FPS com média móvel baseada em `Time.unscaledDeltaTime`, para não
     ser afetado por pausa ou slow motion.
   - Expõe `CurrentFps`, `AverageFps`, `MinFps`, `MaxFps`, `CpuFrameMs`, `GpuFrameMs`
     e os bytes de memória como propriedades públicas.
   - Atualiza o texto na tela a cada 0,5 s, para não gerar lixo de string todo frame.
   - A tecla **F3** alterna entre três modos: escondido, só FPS, painel completo.
     Lida via `Keyboard.current` do Input System, sem alterar `PlayerControls.inputactions`.
   - Guarda o modo em `PlayerPrefs` para manter o estado entre sessões.
   - Cor do FPS muda por faixa: verde acima de 55, amarelo entre 30 e 55,
     vermelho abaixo de 30.

   Métricas do painel completo e de onde vêm:

   | Linha | Fonte | Disponível em |
   |-------|-------|---------------|
   | FPS atual, média, mín, máx | `Time.unscaledDeltaTime` | Sempre |
   | CPU e GPU por frame (ms) | `FrameTimingManager` | Editor e build de desenvolvimento. Em build final exige ligar **Frame Timing Stats** nas Player Settings |
   | RAM usada / total | `ProfilerRecorder` "Total Used Memory" e `SystemInfo.systemMemorySize` | Sempre |
   | Heap C# | `ProfilerRecorder` "GC Used Memory" | Sempre |
   | VRAM usada / total | `ProfilerRecorder` "Gfx Used Memory" e `SystemInfo.graphicsMemorySize` | Sempre |
   | Draw calls, batches, SetPass, triângulos | `ProfilerRecorder` categoria Render | Editor e build de desenvolvimento. Em build final mostra "n/d" |
   | Ping | `NetworkTransport.GetCurrentRtt` do Netcode | Quando conectado como cliente. Host mostra 0 |

   O que **não** é mostrado, porque a Unity não expõe: porcentagem de uso da GPU
   e porcentagem de CPU do processo. O tempo de GPU por frame substitui a primeira
   com mais utilidade para otimização.

2. **Elemento visual criado em tempo de execução** (decisão tomada na implementação)
   - O script se inicializa sozinho via `RuntimeInitializeOnLoadMethod`, cria um
     GameObject `Performance Overlay` com `DontDestroyOnLoad` e um Canvas próprio em
     Screen Space Overlay, com `sortingOrder` alto para ficar acima do HUD.
   - O texto é um `TextMeshProUGUI` ancorado no canto superior direito, com a
     fonte padrão do TextMeshPro.
   - Começa escondido por padrão.
   - **Nenhum prefab ou cena é alterado.** Isso elimina o risco de referência
     quebrada e segue a regra do projeto de não mexer em prefabs sem necessidade.
   - Se quiser integrar ao visual do HUD depois, basta colocar o componente no
     prefab `Player UI Manager` e preencher os campos `overlayText` e `fontOverride`
     (fonte `Cinzel HUD SDF`) no Inspector. O script detecta e usa o texto atribuído
     em vez de criar o próprio Canvas.

3. **Sem acoplamento com o HUD existente.** O `PlayerUIHudManager` não precisa
   conhecer o painel. O componente é independente para não interferir nas
   barras de status nem no fluxo do Netcode.

### Como testar na Unity

1. Abrir `Scene_Main_Menu_01` e dar Play.
2. Pressionar F3 uma vez. O FPS deve aparecer no canto superior direito.
3. Pressionar F3 de novo. Aparece o painel completo com CPU/GPU, RAM, VRAM,
   contadores de render e ping.
4. Entrar no mundo. O painel continua visível, porque o objeto sobrevive
   à troca de cena.
5. Pressionar F3 mais uma vez para esconder. Parar o Play, dar Play de novo e
   confirmar que o último modo foi lembrado.

## Fase 2: testes automatizados de FPS (implementada, aguardando validação na Unity)

### Estrutura de pastas

```
Assets/
  Tests/
    PlayMode/
      BrassSouls.Tests.PlayMode.asmdef
      FpsPerformanceTests.cs
```

### Assembly de testes

`BrassSouls.Tests.PlayMode.asmdef`:

- `includePlatforms`: vazio (roda no Editor e em build de testes).
- `references`: `UnityEngine.TestRunner`, `UnityEditor.TestRunner`,
  `Unity.PerformanceTesting`, `Unity.Netcode.Runtime`.
- `precompiledReferences`: `nunit.framework.dll`.
- `defineConstraints`: `UNITY_INCLUDE_TESTS`.
- `optionalUnityReferences`: `TestAssemblies`.

### Testes planejados

| Teste | O que faz | Depende de |
|-------|-----------|------------|
| `MainMenu_FrameTime` | Carrega `Scene_Main_Menu_01`, aquece 60 frames, mede 300 frames e registra memória e contadores de render | Nada além da cena |
| `World01_Host_FrameTime` | Carrega o menu, inicia host via `NetworkManager.Singleton.StartHost()`, aguarda o jogador spawnar, carrega `Scene_World_01`, aquece 120 frames, mede 600 frames e registra memória e contadores de render | Netcode e porta de rede livre |
| `World01_FrameTime_Threshold` (opcional) | Mesmo cenário acima, com `Assert` de que a mediana do frame time fica abaixo de 33,3 ms (30 FPS) | Decisão sobre limiar |

Os dois primeiros testes só coletam dados. O terceiro falha de propósito
abaixo do limiar e deve ser adicionado só depois de termos uma base de medições.

### Esqueleto do teste principal

```csharp
[UnityTest, Performance]
public IEnumerator World01_Host_FrameTime()
{
    SceneManager.LoadScene("Scene_Main_Menu_01");
    yield return null;

    NetworkManager.Singleton.StartHost();
    yield return new WaitUntil(() => NetworkManager.Singleton.IsListening);
    yield return new WaitForSeconds(1f);

    SceneManager.LoadScene("Scene_World_01");
    yield return new WaitForSeconds(2f);

    yield return Measure.Frames()
        .WarmupCount(120)
        .MeasurementCount(600)
        .Run();

    NetworkManager.Singleton.Shutdown();
}
```

Ponto a validar na implementação: o jogo carrega o mundo por
`WorldSaveGameManager.LoadWorldScene()`, que exige o jogador spawnado. O teste
pode precisar reproduzir essa espera, ou carregar a cena direto se o spawn do
jogador não for necessário para medir o cenário.

### Como rodar na Unity

1. `Window > General > Test Runner`, aba **PlayMode**.
2. Clicar em **Run All**, ou selecionar um teste.
3. Ver o resultado em `Window > Analysis > Performance Test Report`.
   O relatório mostra mediana, média, mínimo, máximo e desvio padrão do frame
   time em milissegundos. FPS = 1000 / frame time.

Para medir em build, e não no Editor, usar **Run All in player** na mesma aba.
Os números do Editor são sempre piores do que os da build.

### Linha de comando (opcional, para relatório do TCC)

```
Unity.exe -batchmode -projectPath "<caminho>" -runTests -testPlatform PlayMode ^
  -testResults results.xml -perfTestResults perf.json
```

O arquivo `perf.json` pode ser aberto no Performance Test Report ou lido em
qualquer ferramenta.

## Fase 3: documentação e commits

Commits separados, em português, seguindo Conventional Commits:

1. `feat: adicionar painel de desempenho no hud`
   - `Assets/Scripts/Utility/PerformanceOverlay.cs` (+ `.meta`)
2. `test: adicionar testes de desempenho de fps, memoria e render`
   - `Assets/Tests/PlayMode/BrassSouls.Tests.PlayMode.asmdef` (+ `.meta`)
   - `Assets/Tests/PlayMode/FpsPerformanceTests.cs` (+ `.meta`)
   - `Assets/Tests.meta`, `Assets/Tests/PlayMode.meta`
3. `docs: adicionar plano de testes de fps`
   - `docs/plano-testes-de-fps.md`

Nenhum commit ou push será feito sem autorização explícita.

## Riscos e decisões em aberto

- **Porta de rede ocupada.** Se houver outra instância do jogo aberta (ParrelSync,
  por exemplo), `StartHost` falha e o teste do mundo não roda. O teste vai
  registrar uma mensagem clara nesse caso.
- **Spawn do jogador.** Se a cena do mundo depender do jogador para ativar
  inimigos e o boss, a medição sem jogador fica otimista. Validar na implementação.
- **Variância entre máquinas.** Teste com limiar duro pode falhar em computador
  mais fraco. Por isso o limiar fica opcional e folgado.
- **Arquivos `.meta`.** Toda pasta e arquivo novo em `Assets` gera `.meta` ao abrir a
  Unity. Eles precisam entrar no commit junto com o arquivo correspondente.
- **Interpretação do "aparecer na interface".** Este plano assume um contador de FPS
  na tela do jogo. Se a ideia for também mostrar o resultado dos testes dentro do
  jogo, isso vira uma fase extra e precisa ser discutido.

## Ordem de execução sugerida

1. Fase 1 (contador no HUD), porque dá feedback visual imediato.
2. Fase 2 (testes), começando pelo teste do menu, que é o mais simples.
3. Teste do mundo com host.
4. Documentar como rodar e preparar os commits.
