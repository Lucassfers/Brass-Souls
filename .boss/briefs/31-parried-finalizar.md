Goal: Finalizar o brief 30 (.boss/briefs/30-parried-biblioteca.md) — gerador, setup e prévias já estão prontos (fonte off_guard_break_01 espelhado q0–18 + StunnedLoop; prévia ArtSource/ParryRiposte/renders/candidatos_parried/montagem_pose_exata.png aprovada).

Decisão do chefe: PREVALECE A POSE EXATA. O último quadro = Riposted_01 q0 sem alteração (diferença zero). O limite |músculo| ≤ 1 vale só para o trecho vindo da biblioteca; os músculos que no Riposted q0 passam de 1 podem passar, desde que cheguem lá por ease sem salto (delta ≤ 0,15/quadro mantido).

Faça: gravar Assets/Art/Animations/Humanoid/Enemy/Parried_01.anim, rodar o setup para o estado "Parried_01" do Enemy.controller usar o .anim (evento EnableIsRipostable e exitTime preservados), renderizar a folha final ArtSource/ParryRiposte/renders/parried_biblioteca.png (frente e perfil, 12 quadros) a partir do .anim GRAVADO (não do buffer em memória).

Files: os mesmos do brief 30. Mesmas regras (branch atual, preservar alterações locais, sem Play Mode, sem commit).

Done when: imprima (a) fonte e faixas, (b) maior delta/quadro e maior |músculo| no trecho da biblioteca e no clipe todo, (c) diferença máx. Parried q84 x Riposted q0 lida do .anim gravado, (d) recuo XZ, (e) qual clipe o estado Parried_01 do Enemy.controller referencia agora e o tempo do evento, (f) erros do console.
