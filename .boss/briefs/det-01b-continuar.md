# det-01b — terminar o det-01 (a execução anterior foi interrompida por falta de memória do sistema, não por erro)

Leia `.boss/briefs/det-00-contexto.md` e `.boss/briefs/det-01-arquitetura.md`. O código do det-01 em
`Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py` já foi escrito por você na execução anterior (log: `.boss/logs/det-01.log`;
scripts em `.boss/det/`). Ela parou durante os renders "antes"; nenhum FBX foi copiado para o projeto.

Faça:
1. Revise o diff do gerador (`git diff -- "Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py"`) contra os itens 1-5 do det-01 e
   complete o que faltar. Não mexa em `ivy()`/`_open`/`OPEN`.
2. Apague `Assets/Art/Models/Vilarejo/Fonte~/_det_build/` e rode o gerador de novo nele.
3. Checagem RANDSTATE (det-00) contra a cópia do HEAD: todos iguais.
4. Renders ANTES|DEPOIS `.boss/renders/det01-*.png` (itens do det-01). Para poupar memória, rode UM Blender por vez e feche-o antes
   do próximo.
5. Copie só os 7 FBX (6 casas + `SM_Moinho_Vento.fbx`); apague `_det_build`.

Done when e relatório: como no det-01.
