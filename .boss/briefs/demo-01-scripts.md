AUTORIZAÇÃO: a árvore de trabalho tem muitas alterações locais do usuário (branch feat/visual-do-mundo). Você está autorizado a trabalhar sobre elas. Não toque, reverta nem formate nenhum arquivo além dos listados em Files.

Goal: Criar o sistema mínimo de narrativa da demo: cartões de texto em tela cheia (abertura e final), legendas temporizadas (falas e notas), pontos de "Examinar", gatilhos de área e um diretor que toca a abertura e o final após a derrota do boss.

Files (só estes; Unity gera os .meta):
- Assets/Scripts/Story/StoryUI.cs
- Assets/Scripts/Story/StoryNote.cs
- Assets/Scripts/Story/StoryTrigger.cs
- Assets/Scripts/Story/StoryDirector.cs

Contexto (leia antes):
- `Assets/Interactable.cs` (base NetworkBehaviour; `Interact` desabilita o collider e fecha o pop-up; `OnTriggerEnter` só aceita o dono e respeita `hostOnlyInteractable`).
- `Assets/PlayerInteractionManager.cs`, `Assets/Scripts/World Managers/FogWallInteractable.cs` (exemplo de subclasse).
- `Assets/Scripts/Character/AI Character/AIBossCharacterManager.cs` (`bossID`, `hasBeenDefeated` é NetworkVariable<bool>; o servidor a regrava a partir do save em `OnNetworkSpawn`).
- `Assets/Scripts/Game Saving/CharacterSaveData.cs` (`bossesAwakened`/`bossesDefeated`, SerializableDictionary<int,bool>).
- `Assets/Art/UI/BrassSouls/Scripts/BrassDeathPresentation.cs` (estilo de fade com tempo não escalado).
- Sem asmdef: tudo cai no Assembly-CSharp. Projeto usa o Input System novo e TextMeshPro.

Interface:

StoryUI.cs
```csharp
[System.Serializable] public struct StoryLine { public string speaker; [TextArea(2,4)] public string text; public float seconds; } // seconds <= 0 = automático
public class StoryUI : MonoBehaviour {
    public static StoryUI instance;                 // da cena, NÃO DontDestroyOnLoad; limpar em OnDestroy se for this
    [SerializeField] TMP_FontAsset font;            // nulo = fonte padrão do TMP
    [SerializeField] Color textColor = #D6CFB8;     // marfim da UI
    [SerializeField] Color speakerColor = #C9A46A;  // latão claro
    [SerializeField] int sortingOrder = 90;         // acima da HUD (Player UI Manager usa 0)
    public bool IsPlayingCard { get; }
    public Coroutine PlayCard(IList<string> lines, string footer = null);
    public void PlaySubtitles(IList<StoryLine> lines);
}
```
- Constrói a própria UI em Awake (nada de prefab): Canvas Screen Space Overlay com `sortingOrder`, CanvasScaler 1920x1080 casando altura (como o resto do projeto). Nada bloqueia raycast nem input.
- Cartão: Image preta em tela cheia + texto central (tamanho ~40, centralizado, largura máx. ~1200, quebra de linha). Sequência: fundo 0->1 em 1,2 s; cada linha entra (0,6 s), fica `max(3.2, 1.5 + 0.045 * chars)` s, sai (0,6 s); `footer` (se houver) igual, num tamanho menor; fundo 1->0 em 1,2 s. Dica discreta no canto inferior direito "Enter — pular" (cor apagada). Após 1 s visível, Enter, Esc ou Start do gamepad pula para o fade final (`Keyboard.current`, `Gamepad.current`, checar nulos).
- Legendas: faixa preta translúcida (alfa ~0,45) no terço inferior, nome do falante (pequeno, `speakerColor`, oculto se vazio) acima do texto (~34, `textColor`). Cada linha: fade 0,25 s, fica `seconds > 0 ? seconds : Clamp(2 + 0.055 * chars, 3, 9)`, fade 0,25 s. Nova chamada de `PlaySubtitles` interrompe a anterior.
- Tudo em tempo não escalado. Legendas não aparecem enquanto o cartão estiver visível (espere ele acabar).

StoryNote.cs — `public class StoryNote : Interactable`
- `[SerializeField] StoryLine[] lines; [SerializeField] GameObject marker; [SerializeField] bool repeatable;`
- `Reset()`: `interactableText = "Examinar"; hostOnlyInteractable = false;`
- `Interact(PlayerManager player)`: se `!player.IsOwner` retorna; chama `base.Interact`; toca `lines` no `StoryUI.instance` (checar com `if (StoryUI.instance)`, nunca `?.` em UnityEngine.Object). Não repetível: desativa `marker`. Repetível: reativa `interactableCollider` quando as legendas acabarem (o jogador precisa sair e entrar de novo no trigger; isso é aceitável).

StoryTrigger.cs — `public class StoryTrigger : MonoBehaviour`
- `[SerializeField] StoryLine[] lines;` toca uma vez quando o jogador local entra: `other.GetComponentInParent<PlayerManager>()`, exige `IsOwner`. Mesmo esquema do `Assets/EventTriggerBossFight.cs` (BoxCollider trigger, sem Rigidbody).

StoryDirector.cs — `public class StoryDirector : MonoBehaviour`
```csharp
[SerializeField] int bossID = 0;
[SerializeField, TextArea(2,4)] string[] openingLines;
[SerializeField] StoryLine[] afterOpening;            // objetivo em legenda depois do cartão
[SerializeField, TextArea(2,4)] string[] endingLines;
[SerializeField] string endingFooter = "Fim da demonstração — obrigado por jogar";
[SerializeField] float endingDelay = 7f;              // espera "GRANDE INIMIGO DERROTADO" (~6,5 s no tema)
[SerializeField] float releaseToCardDelay = 4f;
[SerializeField] GameObject[] enableOnRelease;        // almas subindo
[SerializeField] GameObject[] disableOnRelease;       // brilho dos frascos presos
```
- Start: lê `WorldSaveGameManager.instance?.currentCharacterData` com checagem de nulo (cena aberta direto no Editor não tem save). `defeatedAtStart` e `awakenedAtStart` via `TryGetValue(bossID, ...)`.
- Se `defeatedAtStart`: desativa `disableOnRelease` e não toca nada (sem abertura, sem final).
- Senão: se `!awakenedAtStart`, toca o cartão de abertura e depois `afterOpening`; em paralelo, procura o boss a cada 0,5 s com `FindObjectsByType<AIBossCharacterManager>(FindObjectsSortMode.None)` filtrando `bossID` e `IsSpawned` (não use `WorldAIManager`, que só tem a lista no servidor) e assina `hasBeenDefeated.OnValueChanged`.
- Ao virar true (uma vez só): espera `endingDelay`, ativa `enableOnRelease`, desativa `disableOnRelease`, espera `releaseToCardDelay`, toca `PlayCard(endingLines, endingFooter)`. O jogo continua jogável depois.
- Desassina em OnDestroy. Nada passa pela rede: tudo é local de cada jogador.

Rules:
- Não altere nenhum script existente, cena, prefab ou ProjectSettings. Não instale pacotes. Nada de git.
- C# compatível com Unity 6000.0 (TMPro, UnityEngine.UI, UnityEngine.InputSystem).
- Comentários curtos, em português, só para o porquê.
- Pequeno e direto: sem abstração extra, sem eventos genéricos, sem ScriptableObject.

Done when:
- Os 4 arquivos existem e compilam. Se o servidor MCP `unityMCP` estiver disponível, chame `refresh_unity` e depois `read_console` (erros) e confirme zero erros de compilação vindos de `Assets/Scripts/Story/`. Se não estiver, diga isso explicitamente e revise à mão os `using` e as assinaturas (`Interactable.Interact(PlayerManager)` é `public virtual`, `Awake/Start` são `protected virtual`).
- Responda no fim com: arquivos criados, e se a compilação foi verificada na Unity ou não.
