Contexto: branch feat/renascimento-na-caldeira. Há alterações não commitadas de outras tarefas e do usuário: NÃO toque nelas. NÃO use unityMCP. Não commitar.

Goal: (A) parar o pisca-pisca nas paredes perto das fogueiras: a Point Light animada que vem dentro de cada "CFXR Fire" (CFXR_Effect anima intensidade 2.5–4 e alcance 7–10 por Perlin) soma com a luz fixa que cada fogueira já tem; (B) a fumaça dos incêndios não pode mais sumir quando a câmera chega perto.

Files (só estes):
- Assets/Scripts/Editor/TrocarFogoPorCFXR.cs
- APAGAR: Assets/Scripts/World Managers/FumacaSomeDePerto.cs e Assets/Scripts/World Managers/FumacaSomeDePerto.cs.meta

A) Em TrocarFogoPorCFXR.Configurar(Transform fogo): para cada Light em fogo.GetComponentsInChildren<Light>(true): Undo.RecordObject(luz.gameObject, NomeUndo); luz.gameObject.SetActive(false); PrefabUtility.RecordPrefabInstancePropertyModifications(luz.gameObject). Comentário em português: a fogueira já tem a própria luz fixa; a luz animada do CFXR somava uma segunda fonte que pisca e desenhava o relevo das paredes duas vezes.
   Ao desativar o GameObject da luz, o CFXR_Effect pode tentar animá-la: confirme lendo Assets/Addons/JMO Assets/Cartoon FX Remaster/CFXR Assets/Scripts/CFXR_Effect.cs que ele não lança exceção com a luz inativa (se lançar, em vez de desativar o GameObject, remova a entrada correspondente? NÃO edite o addon; nesse caso use luz.enabled = false e anote no relatório se o CFXR reativa `enabled` — linha ~514 `animLight.light.enabled = !GlobalDisableLights`). Escolha a forma que garanta a luz apagada de verdade em runtime e explique.
B) Apague os dois arquivos do FumacaSomeDePerto (é um MonoBehaviour que se auto-instala em runtime via RuntimeInitializeOnLoadMethod; não há referência serializada em cena/prefab — confirme com uma busca pelo GUID do .meta em Assets/**/*.unity e *.prefab antes de apagar; se houver referência, PARE e relate).

Done when: relatório curto com a escolha do item A e a confirmação da busca do GUID do item B.
