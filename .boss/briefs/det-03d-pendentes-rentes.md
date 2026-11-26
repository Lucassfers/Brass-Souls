# det-03d — raminhos pendentes encostados na caixa (edição mecânica)

Leia `.boss/briefs/det-00-contexto.md` (regras, RANDSTATE, onde gerar/copiar). Um Blender por vez, sem renders.

Problema (print do usuário): de lado, os raminhos que caem pela frente das floreiras ficam "flutuando", longe da caixa.
Em `planter()` (`Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`), bloco "Pendentes saem pela frente", a posição usa
`side*(depth/2+.10+.03*math.sin(f*math.pi))` = 10-13 cm à frente da tábua.

Troque SÓ esse termo por `side*(depth/2+.045+.025*f)` (rente: passa à frente das cantoneiras de latão, que saem ~3.9 cm, e afasta só
um pouco ao descer). Atualize o comentário do bloco para dizer que os pendentes ficam rentes à frente da caixa. Mais nada.

Depois: gere em `Fonte~/_det_build`, RANDSTATE igual nos 27 modelos, copie os 6 FBX das casas e `SM_Floreira.fbx`. Não apague
`_det_build` (o Claude apaga). Relatório: RANDSTATE e tris dos 7 FBX.

## Também nesta execução (o det-04b ficou pela metade)
A edição do batente (det-04b, bloco `reveals` com `.11` e 12 segmentos no arco) JÁ está no gerador, mas a geração falhou: o Blender
estourou o tempo do comando do shell (~2 min) e a cópia do HEAD foi rodada com OUT fora de `Assets/` (a Synty não foi achada).
Então, nesta execução, gere e copie também `SM_Moinho_Vento.fbx` (total: 6 casas + `SM_Floreira.fbx` + `SM_Moinho_Vento.fbx`).

Como rodar sem estourar o tempo:
- OUT SEMPRE dentro de `Assets/Art/Models/Vilarejo/Fonte~/` (ex.: `_det_build/` para o atual e `_det_head/` para a cópia do HEAD);
- dispare o Blender com `Start-Process ... -PassThru` (sem `-Wait`) e acompanhe com comandos curtos (`Get-Process -Id`, tamanho do log)
  até terminar; um Blender por vez;
- grave os RANDSTATE do HEAD em `.boss/det/head-randstate.txt` para reaproveitar nas próximas vezes (o HEAD não muda).
Apague `_det_head` no fim se conseguir.
