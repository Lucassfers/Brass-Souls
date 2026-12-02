Goal: corrigir 3 capturas da ferramenta Assets/Scripts/UI/Editor/CapturasComoJogar.cs (que você mesmo criou) e regerar só elas.

Mesmas regras do brief 03 (.boss/briefs/03-capturas-como-jogar.md): branch atual autorizada, não salvar cena nenhuma, não entrar em Play, sem git add/commit, só mexer em CapturasComoJogar.cs e nos PNGs/meta de Assets/Resources/UI/ComoJogar/. Ao final reabrir Assets/Scenes/Scene_Main_Menu_01.unity. Hash de Scene_World_02.unity tem de continuar 238c5a5ea759f0905db3f6ad04b536d0b391babe.

1. mun_nevoa e mun_interagir: aparece um CUBO VERMELHO grande flutuando perto do portão/névoa e um CÍRCULO BRANCO no chão sob o jogador. Descubra o que são (nome/componente na Scene_World_02). Se não aparecem para o jogador no jogo rodando (gatilho, gizmo, greybox, marcador de editor, objeto desativado em runtime, renderer só de debug), esconda-os durante a captura (desative o Renderer temporariamente e restaure). Se fazem parte do visual do jogo, reenquadre a câmera para eles não aparecerem.
2. mun_nevoa: recue a câmera para mostrar o arco/portão inteiro com a parede de névoa preenchendo o vão e o jogador entrando nela (de costas, 3/4), mais legível e menos apertado.
3. mun_interagir: plano mais aberto do portão da arena (portão inteiro visível) com o jogador diante dele, a ~2 m, de costas em 3/4.
4. esq_backstep: hoje parece que o jogador está caindo de costas. Escolha um tempo do Back_Step_01 em que ele está no ar/deslizando para trás mas equilibrado, e um ângulo lateral que deixe claro o afastamento do inimigo.

Done when: os 4 PNGs regerados; monte UIReview/ComoJogar/correcao.png (2x2 com as 4) e confira você mesmo que não há cubo vermelho nem círculo branco; console sem erros; hash da cena igual.
