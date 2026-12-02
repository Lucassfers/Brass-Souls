# Tarefa: encurtar e variar o som de quebra de caixas/barris

Problema: BreakableObject toca clipes de `quebraMadeira` (4-6 s, cauda longa de detritos). Quebrar várias caixas seguidas empilha caudas longas e repetidas.

Arquivos (só estes dois):
- Assets/Scripts/Audio/AudioDoJogo.cs  (método estático `TocarEm`, ~linha 268)
- Assets/Scripts/World Managers/BreakableObject.cs  (~linha 263, onde chama TocarEm)

## 1. AudioDoJogo.TocarEm
Adicionar dois parâmetros opcionais no FINAL da assinatura (as outras 6 chamadas existentes não podem quebrar):
`float duracaoMax = 0f, float inicioMax = 0f`
- `inicioMax > 0`: `fonte.time = Random.Range(0f, Mathf.Min(inicioMax, clip.length * .5f))` antes do Play.
- `duracaoMax > 0`: se o restante do clipe (em tempo real, considerando pitch) for maior que duracaoMax, a fonte faz fade-out linear do volume até 0 nos últimos 0,3 s de duracaoMax e o GameObject é destruído em duracaoMax + 0,05. O fade roda numa coroutine na `Instancia` (se `Instancia` for nula, só destrói no tempo). Usar Time.deltaTime (som de mundo, pausa não importa). A coroutine precisa tolerar a fonte já destruída (checar null).
- `duracaoMax == 0`: comportamento atual idêntico.

## 2. BreakableObject
Na chamada do som:
- Não repetir o mesmo clipe da última quebra quando houver 2+ clipes: guardar `static AudioClip ultimoSomDeQuebra`; sortear de novo (ou pegar o próximo índice) se sair igual.
- Anti-empilhamento: `static float ultimaQuebraSom`; se a quebra anterior foi há menos de 0,25 s (Time.time), tocar com volume * 0,45; se há menos de 0,6 s, volume * 0,7.
- Chamar `AudioDoJogo.TocarEm(clip, centro, volumeFinal, .15f, 1.1f, .05f)` (variação de tom .15, corta em 1,1 s, início aleatório até 50 ms).
- Constantes como `const` privadas com nome claro, sem campos novos serializados (não mexer em cena/prefab).

## Restrições
- Não alterar mais nenhum arquivo, cena, prefab ou asset. Não fazer commit.
- Comentários curtos em português, estilo do arquivo.
- Netcode: o som já é local em cada cliente; não mudar isso.

## Aceite
- Compila (sem erros novos). Assinatura compatível com chamadas existentes (`grep -rn "TocarEm(" Assets/Scripts`).
- Diff restrito aos dois arquivos.
