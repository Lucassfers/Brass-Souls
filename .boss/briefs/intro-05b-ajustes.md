Goal: Ajustar 3 configs da abertura após revisão e re-renderizar os quadros de checagem delas.

Files (só estes): Cinematics/Intro/blender/scene02.py, scene03.py, title.py ; quadros em Cinematics/Intro/renders/checks/. Nenhum comando git que altere estado. Blender: "D:\Steam\steamapps\common\Blender\blender.exe" -b. Não mude intro_builder.py (se for indispensável, explique por quê).

1. scene02 — o dirigível (L2_airship) aparece no CHÃO da praça, pequeno, entre as pessoas. Ele tem de voar no CÉU, no terço superior do quadro, acima dos prédios: centro vertical ~22% a partir do TOPO do quadro durante toda a cena; largura ~0.34 do quadro; atravessa da esquerda (~25% da largura) para a direita (~60%) ao longo da cena. Confira a convenção de eixo Y do builder (o erro veio dela).
2. scene03 — as almas (L2_souls) estão enormes e cobrem a fenda de Éter Negro. Largura ~0.55 do quadro, centralizadas horizontalmente sobre a fenda, na metade inferior do quadro no fim da cena; opacidade máxima ~0.85; a fenda azul tem de continuar visível entre elas.
3. title — a mancha azul está deslocada para a esquerda em relação ao logo. Centralize a mancha no centro do logo (centro do quadro), mantendo o formato irregular.

Done when: re-renderize scene02_b, scene02_c, scene03_b, scene03_c, title_b (mesmos tempos de antes) a 100% e descreva em uma linha cada, confirmando: dirigível no céu acima dos prédios; almas menores com a fenda visível; mancha centrada sob o logo.
