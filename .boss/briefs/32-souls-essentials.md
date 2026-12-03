Goal: Trocar as animações de parry/riposte pelas do pacote "Souls-like Essential Animations" (feitas para Synty, Humanoid), guardando as antigas renomeadas com sufixo _antiga.

Pacote já extraído (formato unitypackage descompactado: cada pasta GUID tem `pathname`, `asset`, `asset.meta`):
C:/Users/Rick/AppData/Local/Temp/claude/s/459586599328/scratchpad/soulspkg
Use SÓ estes FBX (copie `asset` -> FBX, e `asset.meta` -> .meta, mantendo as configurações de import do pacote; animationType Humanoid):
- Parry_Parry.FBX (0–30)    -> Assets/Art/Animations/Player/Combat/Parry_Land_01.fbx   (parry do jogador; é o que toca: PlayerCombatManager.OnParrySuccess, camada Upperbody Override)
- Parry_Stab.FBX (0–115)    -> Assets/Art/Animations/Player/Combat/Riposte_01.fbx
- Parry_Parried.FBX (0–80)  -> Assets/Art/Animations/Humanoid/Enemy/Parried_01.fbx
- Parry_Stabbed.FBX (0–205) -> Assets/Art/Animations/Humanoid/Enemy/Riposted_01.fbx
NÃO importe Demo.unity, ADC.controller, ADC.fbx nem os outros clipes.

Passos (Unity aberta, use unityMCP; sem Play Mode; só um agente no Editor):
1. ANTES, renomeie pelo AssetDatabase.MoveAsset (mantém GUID) os atuais: Parry_Land_01.fbx -> Parry_Land_01_antiga.fbx, Riposte_01.fbx -> Riposte_01_antiga.fbx, Parried_01.fbx -> Parried_01_antiga.fbx, Parried_01.anim -> Parried_01_antiga.anim, Riposted_01.fbx -> Riposted_01_antiga.fbx. Não apague nada.
2. Copie os 4 FBX novos para os nomes acima. Ao copiar o .meta do pacote, GERE GUID NOVO (troque a linha guid) para não colidir. Importe.
3. Renderize folhas de contato (frente/perfil, ~12 quadros) de cada clipe novo no Player.prefab / Enemy.prefab (PreviewRenderUtility + HumanPoseHandler, aplicando RootQ/RootT; ver memória do projeto se precisar) e, para Stab x Stabbed, o PAR lado a lado no mesmo espaço, em ArtSource/ParryRiposte/renders/souls_essentials/. Use as folhas para descobrir: quadro em que a lâmina entra no inimigo (Stab/Stabbed), quadro em que o Parried já está aberto/atordoado, distância/offset entre atacante e vítima no par Stab/Stabbed (raiz de um em relação ao outro no início), se o Stabbed termina caído/levantando (relação com Get_Up_01) e se algum clipe tem root motion grande.
4. Atualize Assets/Scripts/Combat/Editor/ParryRiposteAnimationSetup.cs: paths .fbx novos (Parried volta a ser .fbx), lastFrame reais (30/115/80/205), ImpactFrame = quadro medido do Stab/Stabbed, RipostableFrame = quadro medido do Parried, ParriedExitTime coerente, bakeXZ conforme o root motion. Rode o setup (menu existente / Run()) para Humanoid.controller e Enemy.controller apontarem para os clipes novos. Remova ou desative Assets/Scripts/Combat/Editor/ParriedLibraryBuilder.cs do fluxo (pode apagar este arquivo e seu .meta: foi rejeitado) e o caminho .anim só se não for mais usado.
5. Ajuste Assets/Scripts/World Managers/WorldUtilityManager.cs GetRipostingPositionBasedOnWeaponClass para o offset medido do par (atualize o comentário). Se o Stabbed terminar com o inimigo já em pé, verifique se a transição Riposted_01 -> Get_Up_01 no Enemy.controller faz sentido e relate (não mude lógica de rede).
6. Confira console (zero erros).

Files: os 4 FBX novos + .meta, os renomeados (_antiga), Assets/Scripts/Combat/Editor/ParryRiposteAnimationSetup.cs, Assets/Scripts/Combat/Editor/ParriedLibraryBuilder.cs(.meta) (apagar), Assets/Scripts/World Managers/WorldUtilityManager.cs, Assets/Data/Animator Controllers/Humanoid.controller e Enemy.controller (só via setup), ArtSource/ParryRiposte/renders/souls_essentials/**. Mais nada.
Rules: branch atual feat/parry-animacao-blender, preservar alterações locais, sem commit, sem pacotes, comentários em português. Algo estranho (clipe quebrado, rig incompatível, par que não encaixa) -> pare e relate.

Done when: imprima tabela clipe -> arquivo -> quadros -> estado do controller que usa; ImpactFrame, RipostableFrame, exitTime, offset de riposte novo; o que acontece no fim do Stabbed; caminhos das folhas; erros do console.
