Tarefa mecanica em dois arquivos YAML da Unity. Nao toque em mais nada. Nao reformate os arquivos, altere so as linhas citadas.

1) Arquivo: Assets/Art/Animations/Humanoid/_Core/Interaction/Activate_Caldeira_Da_Ordem_01.fbx.meta
   No unico clip (name: Activate_Caldeira_Da_Ordem_01, internalID: -623603649343465320), troque:
   - loopBlendOrientation: 0  ->  loopBlendOrientation: 1
   - loopBlendPositionY: 0    ->  loopBlendPositionY: 1
   - loopBlendPositionXZ: 0   ->  loopBlendPositionXZ: 1
   Mantenha keepOriginalOrientation/keepOriginalPositionY/keepOriginalPositionXZ como estao (1).

2) Arquivo: Assets/Data/Animator Controllers/Humanoid.controller
   No AnimatorState com m_Name Activate_Caldeira_Da_Ordem_01, troque a linha
     m_Motion: {fileID: 7400000, guid: 6f60956f4b7c65344bea6cb18d0e9f27, type: 2}
   por
     m_Motion: {fileID: -623603649343465320, guid: bd0d35d5023a63c478c11110403b5b1b, type: 3}
   So essa ocorrencia. Preserve o final de linha do arquivo (LF).

Criterio de aceite: git diff desses dois arquivos mostra apenas essas 4 linhas trocadas (alem do diff ja existente no controller). Nao rode git add/commit.
