# Brief: fazer o pop-up "Caldeira Restored" funcionar

Sem git. Sem pacotes. Mudanças mínimas, só o que está listado.

## 1. Corrigir compilação — Assets/CaldeiraDaOrdemInteractable.cs
- Erro atual: CS1501 na linha ~119, `DescansarAtCaldeiraDaOrdem(player)` e o método não tem parâmetro.
- Mude a assinatura para `private void DescansarAtCaldeiraDaOrdem(PlayerManager player)` (corpo continua vazio).

## 2. Disparar o pop-up — mesmo arquivo
No fim de `RestaurarCaldeiraDaOrdem(PlayerManager player)`, depois do `PlayTargetActionAnimation`, adicione:
```csharp
PlayerUIManager.instance.playerUIPopUpManager.SendCaldeiraRestoredPopUp("CALDEIRA DA ORDEM RESTAURADA");
```
Antes, confirme o nome real do campo do PlayerUIPopUpManager dentro de PlayerUIManager (grep por `PlayerUIPopUpManager` em Assets/Scripts) e use o nome correto.
Não altere `PlayerUIPopUpManager.cs`.

## 3. Ligar as referências no prefab (unityMCP, depois de compilar sem erros)
Prefab: `Assets/Prefabs/World Managers/Player UI Manager.prefab` (pode estar aberto no Prefab Stage; se estiver, edite pelo stage e salve).
No componente `PlayerUIPopUpManager` do objeto `Pop Up Manager`, preencha:
- CaldeiraRestoredPopUpGameObject -> `Pop Up Manager/Caldeira da Ordem Pop Up`
- CaldeiraRestoredPopUpBackgroundText -> `.../Caldeira da Ordem Pop Up/BS Epitaph/Caldeira Background Text`
- CaldeiraRestoredPopUpText -> `.../Caldeira da Ordem Pop Up/BS Epitaph/Caldeira Pop Up Text`
- CaldeiraRestoredPopUpCanvasGroup -> CanvasGroup do próprio `Caldeira da Ordem Pop Up`
Use SerializedObject/SerializedProperty (nomes dos campos exatamente como acima). Não mexa em nenhum outro campo nem objeto.
Troque também o texto dos dois TMP do pop-up para "CALDEIRA DA ORDEM RESTAURADA" (consistência no editor).

## Aceitação
- Console sem erros de compilação.
- As 4 referências preenchidas e o prefab salvo.
- Responda com o diff dos .cs e os 4 valores ligados.
