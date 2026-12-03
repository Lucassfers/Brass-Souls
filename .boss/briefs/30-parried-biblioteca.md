Goal: Refazer o clipe Parried_01 do inimigo (reação de ser aparado, estilo Souls) a partir de animação PROFISSIONAL de biblioteca já no projeto, retargetada por Humanoid na Unity — nada de mocap de vídeo nem keyframe procedural (as duas versões anteriores foram rejeitadas: "dura" e "uma bosta").

Contexto:
- A Unity está aberta; use o unityMCP (execute_code / scripts de editor). Só você usa o Editor agora. NÃO entre em Play Mode (recompilar em Play prende a porta 7777).
- Fonte (Humanoid, 30 fps, 0..56): `Assets/Addons/Nephilite Studios/Straight Sword Animation Set/Animations/` -> `dw/straight_sword_dw_guard_break_01.fbx`, `th/straight_sword_th_guard_break_01.fbx`, `off/straight_sword_off_guard_break_01.fbx`, `dw/straight_sword_dw_guard_stun_01.fbx`, `off/straight_sword_off_guard_block_stun_01.fbx`. Alternativa de laço atordoado: `Assets/Addons/Blink/Art/Animations/Animations_Starter_Pack/Combat/StunnedLoop.fbx`.
- O inimigo: `Assets/Prefabs/Characters/Enemy.prefab` (controller `Assets/Data/Animator Controllers/Enemy.controller`, estado "Parried_01"), espada só na mão DIREITA, sem escudo.
- Contrato do clipe (`Assets/Scripts/Combat/Editor/ParryRiposteAnimationSetup.cs`, spec `Parried`): 84 quadros a 30 fps (2,8 s), evento `EnableIsRipostable` no RipostableFrame, saída com exitTime 0.97. O ÚLTIMO quadro tem de ser a pose do QUADRO 0 de `Assets/Art/Animations/Humanoid/Enemy/Riposted_01.fbx` (o riposte começa dali), incluindo RootQ/altura do corpo.
- Leia `ArtSource/ParryRiposte/tools/build_parried_mocap.py` só para entender o timing antigo (contato 0, braços no alto ~8, cambaleia ~20, atordoado ~28 em diante).

O que fazer:
1. Renderize folhas de contato (6–8 quadros cada) dos candidatos de guard_break/stun aplicados ao Enemy.prefab (PreviewRenderUtility.InstantiatePrefabInScene + HumanPoseHandler com músculos amostrados; aplicar RootQ/RootT do clipe em bodyRotation/bodyPosition; não reimportar no mesmo execute_code) em `ArtSource/ParryRiposte/renders/candidatos_parried/`. Escolha o melhor para "arma arremessada para cima/trás pelo parry, corpo jogado para trás, cambaleia e fica atordoado e aberto". Prefira o que tem a mão direita (espada) arremessada de forma clara e legível.
2. Crie `Assets/Scripts/Combat/Editor/ParriedLibraryBuilder.cs` (menu `Tools/Brass Souls/Gerar Parried_01 (biblioteca)`) que amostra o(s) clipe(s) fonte em espaço de músculos e grava `Assets/Art/Animations/Humanoid/Enemy/Parried_01.anim` (curvas de músculo Humanoid + RootT/RootQ, 0..84):
   - trecho de impacto/arremesso/cambaleio tirado da fonte escolhida (pode reamostrar o tempo: impacto mais rápido, ~0,25 s até os braços no alto, como nos Souls);
   - corte ANTES da fonte começar a se recompor para a guarda; daí emenda (suavizada, sem salto de velocidade — ease in/out em músculos) para o atordoado, podendo misturar um laço de stun por cima para ele "respirar"/oscilar, e termina EXATAMENTE na pose do quadro 0 do Riposted_01 (últimos ~6 quadros iguais).
   - root motion: recuo total no plano XZ entre 0,3 e 0,7 m para trás, sem giro de yaw líquido.
   - Sem salto entre quadros: nenhum músculo muda mais que 0,15 por quadro; |músculo| ≤ 1.
3. Aponte o spec `Parried` em ParryRiposteAnimationSetup.cs para o novo `.anim` (ajuste o código que trata FBX/ModelImporter para aceitar .anim, mantendo o evento EnableIsRipostable no quadro ~15 e o exitTime) e rode o setup para o estado "Parried_01" do Enemy.controller usar o novo clipe. NÃO apague `Parried_01.fbx`.
4. Renderize a folha de contato final (12 quadros, de frente e de perfil) com o Enemy.prefab e a espada no slot em `ArtSource/ParryRiposte/renders/parried_biblioteca.png`, e uma folha comparando o quadro 84 do novo clipe com o quadro 0 do Riposted_01.

Files: Assets/Scripts/Combat/Editor/ParriedLibraryBuilder.cs (novo), Assets/Art/Animations/Humanoid/Enemy/Parried_01.anim (novo), Assets/Scripts/Combat/Editor/ParryRiposteAnimationSetup.cs, Assets/Data/Animator Controllers/Enemy.controller (só via setup), ArtSource/ParryRiposte/renders/** . Mais nada (não mexa em prefabs, cenas, ProjectSettings, nos FBX da Nephilite nem em seus .meta).

Rules: Unity atual do projeto; sem pacotes novos; comentários em português; não fazer commit.

Done when: no fim, imprima (a) qual clipe fonte e quais faixas de quadros usou, (b) o maior delta de músculo por quadro e o maior |músculo|, (c) a diferença máxima de músculo entre Parried_01.anim q84 e Riposted_01 q0, (d) o recuo XZ total, (e) os caminhos das folhas renderizadas, (f) erros do console (deve ser zero).

Autorização (do usuário): o unityMCP foi iniciado agora na Unity. Trabalhe na branch atual `feat/parry-animacao-blender`; as alterações locais existentes são do próprio trabalho de parry/riposte — preserve-as (não reverta, não troque de branch, não faça stash) e altere só os Files acima.
