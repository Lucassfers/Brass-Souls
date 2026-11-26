# roda-04 — ajuste do material da cascata (só constantes)

Mesmas regras do `.boss/briefs/roda-02-unity.md` (leia só a seção de regras: branch, alterações locais autorizadas, só
`execute_code`, fora do Play, C# 6). Edite APENAS `Assets/Art/Models/Vilarejo/Materiais/Cascata_Roda.mat` pela API do Editor
(`AssetDatabase.LoadAssetAtPath<Material>`, depois `EditorUtility.SetDirty` + `AssetDatabase.SaveAssets`).

Mudanças:
- Ondas desligadas: `_WavesOn` = 0 e `DisableKeyword("_WAVES")` (hoje deformam a lâmina de 0,48 m em fita torcida que sobe acima da calha).
- `_BaseColor` = (0.45, 0.70, 0.85, 0.85); `_ShallowColor` = (0.75, 0.92, 1.00, 0.70); `_FoamBaseAmount` = 0.5; `_FoamStrength` = 1.
- Nada mais (não mexa na cena nem em outros materiais).

Done when: imprima os valores lidos de volta do asset (`_WavesOn`, keyword `_WAVES`, as 2 cores, `_FoamBaseAmount`, `_FoamStrength`)
e o console sem erros. Sem capturas (o Claude faz).
