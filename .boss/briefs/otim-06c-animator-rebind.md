Leia antes: `.boss/briefs/otim-00-contexto.md`.

Goal: o corpo mesclado precisa animar. Em Play, o Claude viu o Player em T-pose com o `Merged Body`.
Causa confirmada em runtime: o Animator da raiz (`cullingMode = CullUpdateTransforms`) é inicializado ANTES do `Awake` do
`SkinnedMeshMerger` (que está no filho `Modular_Characters`). Ele registra os renderers que existem nesse momento. Depois as partes
originais são desabilitadas e o `Merged Body` não está na lista, então o Animator acha que o personagem está invisível e não escreve
os bones. Com `AlwaysAnimate` ou com `animator.Rebind()` depois da mescla, anima normalmente (testado em runtime).

Files (só este): `Assets/Scripts/Character/SkinnedMeshMerger.cs`

Mudança mínima, no fim do caminho de sucesso de `Merge()` (depois de desabilitar as fontes):
- `if (Application.isPlaying)`: pegue `GetComponentInParent<Animator>()` e, se não for nulo, chame `Rebind()`.
  Comentário de uma linha com o porquê (o Animator só enxerga os renderers registrados na inicialização).
- Também chame `Rebind()` (mesma condição) no fim de `ReleaseMerge()`, mas só quando ele realmente desfez uma mescla
  (havia `mergedRenderer`), para o Animator voltar a enxergar as partes originais.
- Não troque o `cullingMode` nem mexa nos prefabs.

Done when: `AssetDatabase.Refresh()` e `EditorUtility.scriptCompilationFailed == false` via `execute_code`; o teste de cena
temporária do otim-06 continua passando; `git status --short` sem arquivos novos.
