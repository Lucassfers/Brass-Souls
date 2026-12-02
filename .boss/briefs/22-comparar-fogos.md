Contexto: branch feat/renascimento-na-caldeira. Há alterações não commitadas de outras tarefas e do usuário: NÃO toque nelas. NÃO abra, carregue nem salve cenas no Editor, NÃO entre em Play; o usuário vai rodar a ferramenta ele mesmo.

Goal: ferramenta de Editor que monta uma cena de teste com todos os efeitos de fogo candidatos lado a lado, com o nome de cada um em cima, para o usuário escolher o fogo das fogueiras.

Files (só estes):
- NOVO: Assets/Scripts/Editor/Ferramentas/ComparadorDeFogos.cs (se a pasta Editor existir em outro lugar no padrão do projeto, use Assets/Scripts/Editor/; precisa estar numa pasta Editor)
- A cena gerada (Assets/Scenes/Testes/Comparar_Fogos.unity) só é criada quando o usuário rodar o menu; não a crie agora.

Interface:
- `[MenuItem("Tools/Brass Souls/VFX/Montar comparação de fogos")] static void Montar()`
  1. `EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()`; se false, aborta.
  2. Cria cena nova (NewSceneSetup.DefaultGameObjects), pisa um chão Plane escuro 60x30, céu padrão, Directional Light de fim de tarde suave (intensidade ~0.6) para o fogo aparecer.
  3. Instancia cada candidato (PrefabUtility.InstantiatePrefab) em grade: 2 fileiras, 3 m entre colunas, 5 m entre fileiras. Embaixo de cada um, um "monte de lenha" simples (3 cubos finos marrons cruzados, 0.6 m) para dar escala de fogueira. Acima de cada um (y = 2.2), TextMeshPro 3D (TextMeshPro, não UGUI) com o rótulo, tamanho legível a 15 m, cor clara, sempre virado para -Z (câmera).
  4. Em cada instância (só na instância, nunca no prefab do addon), para todo ParticleSystem: main.loop = true, playOnAwake = true, e remover/desligar componentes que destroem o objeto sozinho (ex.: CFXR_Effect com clearBehavior/autodestruct: desative o campo ou o componente se ele destruir; checar por reflexão um campo/prop "clearBehavior" e setar para None se existir).
  5. Main Camera posicionada para enquadrar tudo (de frente, levemente de cima).
  6. Salva em Assets/Scenes/Testes/Comparar_Fogos.unity (cria a pasta) e deixa aberta. NÃO adicionar ao Build Settings.
- Candidatos (rótulo => caminho). Se algum caminho não existir, pula e loga warning; não falha.
  Fileira 1 (referência + CFXR):
   "ATUAL Fogo 1" => prefab de GUID cc46b771562eb3e4793292607fc3f72b (AssetDatabase.GUIDToAssetPath)
   "ATUAL Fogo 2" => prefab de GUID 10c4920ca2e71004db91ab714d902b66
   CFXR (base Assets/Addons/JMO Assets/Cartoon FX Remaster/CFXR Prefabs/Fire/): "CFXR Fire.prefab", "CFXR Fire Plain.prefab", "CFXR Fire Crisp.prefab", "Variants/CFXR Fire (circle).prefab", "CFXR Flame.prefab", "CFXR Flame Plain.prefab", "CFXR Flame Crisp.prefab", "Variants/CFXR Flame (calm).prefab", "Variants/CFXR Flame Crisp (calm).prefab", "Variants/CFXR Flame (unstable).prefab"
  Fileira 2:
   Assets/Addons/Polygonal Particles/Assets/Prefabs/Fire/: Fire01, Fire02, Fire03, Flame
   Assets/Addons/Low Poly Fire Particles/Prefabs/: Yellow-FireWood, Blue-FireWood
   Assets/Addons/SimpleFX/Prefabs/FX_Fire
   Assets/Addons/48 Particle Effect Pack/Effect/: Flame, Flame2, FlameEmission
   Assets/Addons/Sherbbs Particle Collection/Particles/Atmosphere/Ground Embers
  Rótulo = "NN  Pack: Nome" com número sequencial (01, 02...) para o usuário responder pelo número.

Rules: comentários em português; nada de alterar prefabs de addons, cenas existentes ou settings; não commitar.

Done when: Unity compila sem erros (refresh pelo unityMCP só se o editor estiver fora de Play; read_console Error vazio) e o item de menu existe. NÃO execute o menu.
