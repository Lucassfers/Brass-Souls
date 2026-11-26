Leia antes: `.boss/briefs/otim-00-contexto.md`.

Goal: quando `GrassComputeScript.DrawDistanceScale` mudar durante o jogo (painel F4), o fade da grama acompanha na hora.
Hoje o far plane de culling já relê a escala a cada frame (`GetFrustumData`), mas `_MinFadeDist`/`_MaxFadeDist` só são enviados em
`SetGrassDataBase(full)` na inicialização. Resultado: com escala 0,5 a grama é cortada seco em ~62 m, sem fade.

Files (só este): `Assets/Tools/GrassTool MinionsART/GrassComputeScript.cs`

Mudança mínima:
- Campo privado `float m_AppliedDistanceScale`, gravado com o valor usado sempre que o ramo `full` (e o ramo não-full que usa a escala)
  de `SetGrassDataBase` envia `_MinFadeDist`/`_MaxFadeDist`.
- No `Update()`, só com `Application.isPlaying` e `m_InstantiatedComputeShader != null`: se `DrawDistanceScale` difere de
  `m_AppliedDistanceScale`, reenviar os dois floats com a mesma fórmula do ramo `full` e atualizar `m_AppliedDistanceScale`.
  Não altere o modo rápido do editor (40/50) nem mais nada.

Done when: `AssetDatabase.Refresh()` via `execute_code` e, em outra chamada, `EditorUtility.scriptCompilationFailed == false`;
`git diff` do arquivo mostra só essa adição além das mudanças já existentes do otim-03.
