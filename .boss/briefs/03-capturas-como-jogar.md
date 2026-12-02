Goal: gerar 15 imagens reais do jogo (capturas encenadas no Editor) para os cards da tela "Como jogar", uma por mecânica, com o personagem do jogador posado na animação certa no mundo da Scene_World_02.

AUTORIZADO pelo usuário: trabalhe na branch atual. As demais alterações locais (inclusive em Scene_World_02.unity) são do usuário: NÃO salve nenhuma cena, NÃO faça git add/commit/stash/restore. Você é o único agente usando o Editor da Unity agora (use o unityMCP). Nunca entre em Play Mode.

Files (só estes):
- Assets/Scripts/UI/Editor/CapturasComoJogar.cs (NOVO, ferramenta de editor, menu "Tools/Brass Souls/Capturar Como Jogar")
- Assets/Resources/UI/ComoJogar/<id>.png (+ .meta) — 15 PNGs
- UIReview/ComoJogar/ (pasta de rascunho, ignorada pelo git) para provas/contatos se quiser

Saída: PNG 1000x624 (os cards exibem a 500x312). Import: Texture Type Sprite (Single), sem mipmaps, Compression None ou High Quality, filtro Bilinear, maxSize 1024.

Como encenar (sugestão; decida os detalhes lendo o projeto):
- Abra Assets/Scenes/Scene_World_02.unity (se a cena ativa tiver alterações não salvas, pare e me avise). Crie objetos temporários sob um root "__CapturasComoJogar" e destrua-o ao final; a cena não pode ficar suja (se ficar, reabra sem salvar).
- Personagem: instancie o modelo visual do Assets/Prefabs/Characters/Player.prefab SEM componentes de rede (ex.: instanciar o prefab e destruir/desativar NetworkObject e scripts, ou copiar só a hierarquia com Animator/SkinnedMeshRenderer). Equipe espada na mão direita e escudo na esquerda usando os modelos reais das armas iniciais (procure WeaponItem/weaponModel e os slots de mão do player, ex. WeaponModelInstantiationSlot). Sem arma, a imagem não serve.
- Pose: AnimationClip.SampleAnimation(modelo, tempo) com o clip certo do AnimatorController do player, no frame mais legível (meio do golpe, meio do rolamento, escudo erguido etc.). Nomes de estados/clips usados pelo código: Roll_Forward_01, Back_Step_01, Main_Light_Attack_01, Main_Heavy_Attack_01, Main_Roll_Attack_01, Main_Backstep_Attack_01, Parry, Block (layer de escudo/ShieldPoseBuilder: pose Guard), Riposte_01, Pass_Through_Fog_01, Activate_Caldeira, locomotion de andar/correr do blend tree.
- Inimigos quando a cena pedir: Assets/Prefabs/Characters/Enemy.prefab (desalmado) e Orc_Warrior_Boss.prefab (Gorvak), também sem rede e posados por SampleAnimation (ataque, atordoado/Riposted_01 etc.).
- Lugares: use pontos reais da Scene_World_02 (vila, estrada de pedra, a Caldeira da Ordem, o portão/névoa da arena do chefe, a arena). Personagem com o pé no chão (raycast no chão antes de posar).
- Câmera: câmera temporária estilo terceira pessoa do jogo (sobre o ombro / 3/4), FOV ~40-50, com renderPostProcessing ligado, render em RenderTexture e grava PNG (ReadPixels). Para a grama aparecer, siga a nota: atribuir por reflexão m_MainCamera do GrassComputeScript à câmera temporária e invocar Update antes do Render (se não existir, ignore). Luz de dia da cena, nada de filtro laranja.

Cenas (id | o que mostrar):
- mov_andar | jogador andando pela estrada da vila, visto de trás em 3/4, pose de caminhada
- mov_camera | plano aberto sobre o ombro mostrando a vila/paisagem ao longe (mais paisagem que personagem)
- mov_correr | jogador em corrida (sprint) na estrada, câmera lateral baixa, sensação de velocidade
- com_leve | meio do Main_Light_Attack_01 contra um desalmado
- com_pesado | Main_Heavy_Attack_01 no ápice, golpe de cima para baixo, contra um desalmado
- com_travar | jogador de costas encarando o Gorvak na arena, câmera atrás do jogador centrada no boss
- def_guarda | escudo erguido (pose Guard/Block) recebendo o ataque de um desalmado
- def_aparar | Parry no frame do desvio, inimigo com a arma rebatida
- def_critico | Riposte_01 com o inimigo em Riposted_01
- esq_rolar | meio do Roll_Forward_01 escapando de um golpe
- esq_backstep | meio do Back_Step_01 se afastando de um inimigo
- esq_contra | Main_Roll_Attack_01 (ou backstep attack) acertando o inimigo
- mun_interagir | jogador diante do portão da arena (ou de uma anotação/StoryNote) pronto para interagir
- mun_caldeira | jogador na Caldeira da Ordem acesa (Activate_Caldeira ou parado diante dela)
- mun_nevoa | jogador atravessando a parede de névoa (Pass_Through_Fog_01)

Qualidade: cada imagem precisa ler a mecânica num relance a 500x312: personagem inteiro, ação clara, sem objeto na frente da câmera, sem personagem cortado, sem flutuar ou atravessar chão/parede. Faça a ferramenta ter dados por cena (posição, rotação, clip, tempo, câmera) num array no topo, para eu ajustar depois. Depois de gerar, monte um contato UIReview/ComoJogar/contato.png (grade 3x5) e confira você mesmo; refaça as ruins.

Done when: os 15 PNGs existem em Assets/Resources/UI/ComoJogar/ importados como Sprite; o console da Unity sem erros de compilação; a Scene_World_02 não foi salva (git diff --stat do .unity igual ao de antes); UIReview/ComoJogar/contato.png existe. Informe no final o caminho do contato e quais cenas ficaram fracas.


Extra: a cena ativa agora no Editor é Assets/Scenes/Scene_Main_Menu_01.unity; ao terminar, reabra-a para deixar o Editor como estava. Lembre: rode o codex/ferramentas sem esperar stdin.
