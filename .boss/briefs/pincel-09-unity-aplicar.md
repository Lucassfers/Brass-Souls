Autorização: a árvore de trabalho tem alterações locais de outras tarefas. Não mexa nelas. Não faça commit.

Goal: aplicar na Unity os normal maps, as texturas pintadas dos Marcos (cidadela, portão grande, guardião, relicário) e a
casca do tronco das árvores.

Files (criar/alterar SÓ estes):
- .meta dos PNG novos em Assets/Art/Models/Vilarejo/Materiais/ e Assets/Art/Environment/Trees/ (gerados no import)
- Assets/Art/Models/Vilarejo/Materiais/M_Vil_*.mat, M_Vil_PedraTanque.mat e os materiais de vaso/cortina que usam
  Vaso_*.png/Cortina_Tecido.png (só _BumpMap/_BumpScale/keyword _NORMALMAP)
- Assets/Art/Models/Vilarejo/Materiais/Marcos/M_Marco_<Nome>.mat (criar pasta e materiais)
- .meta dos 4 FBX: Assets/Art/Models/Vilarejo/Marcos/SM_Cidadela_Ordem.fbx, SM_Arena_Portao_Grande.fbx,
  SM_Arena_Guardiao.fbx, SM_Relicario_Macabro.fbx (só remaps novos; mantenha os existentes)
- Assets/Art/Environment/Trees/Arvore Genshin Tronco.mat
- .boss/pincel/aplicar.json (relatório)

Unity: use SÓ unityMCP `execute_code`. NUNCA entre em Play (prende a porta 7777). ready_for_tools:false com stale_status
não bloqueia (confira EditorApplication.isCompiling/isPlaying).

1. AssetDatabase.Refresh(). Importação:
   - todo *_Normal.png novo (Vil_*_Normal, Vaso_*_Normal, Pedra_Tanque_Normal, Cortina_Tecido_Normal, Arvore_Casca_Normal):
     textureType NormalMap, filterMode Point, mipmaps on, maxTextureSize = o do albedo correspondente;
   - albedos novos (Vil_Basalto, Vil_BasaltoMedio, Vil_BasaltoClaro, Vil_PedraEntalhe, Vil_BronzeVelho, Vil_FerroPortao,
     Vil_Ferrugem, Vil_Patina, Vil_Estandarte, Vil_Domo, Vil_Cera, Arvore_Casca): copie as configurações do Vil_Pedra.png.
2. Normais nos materiais URP Lit: para cada .mat em Assets/Art/Models/Vilarejo/Materiais/ com shader URP Lit cujo _BaseMap
   seja <X>.png e exista <X>_Normal.png: _BumpMap = normal, _BumpScale = 0.6, EnableKeyword("_NORMALMAP").
   Não mexa em materiais cujo _BaseMap não tem normal correspondente.
3. Marcos (shader BrassSouls/Environment/World Triplanar Lit, já com o toggle _OBJECT_SPACE): para cada material EMBUTIDO dos
   4 FBX cujo nome esteja na tabela, crie UMA vez M_Marco_<Nome>.mat:
   _TopMap = _SideMap = Vil_<Nome>.png, _TopNormal = _SideNormal = Vil_<Nome>_Normal.png,
   _TopTiling = _SideTiling = metros do tile (SPECS em gerar_texturas_vila.py: 2º campo),
   _ObjectSpace = 1 + EnableKeyword("_OBJECT_SPACE"), _UseAntiTile = 0, _MacroVariation = 0.04, _NormalStrength = 0.6,
   _Smoothness e _Metallic copiados do material embutido, _BaseColor branco.
   Tabela (nome embutido M_Vil_<Nome>): Pedra, PedraEscura, Reboco, Madeira, Telhado, Latao, Ferro, Cobre, Lona, Folha,
   Folha2, Musgo, MadeiraQueimada, Tronco, Basalto, BasaltoMedio, BasaltoClaro, PedraEntalhe, BronzeVelho, FerroPortao,
   Ferrugem, Patina, Estandarte, Domo, Cera.
   FORA da tabela (não remapear): Janela, JanelaApagada, Cristal*, RunaEter, Chama*, Escuro, Vidro, Agua, Feixe_Cidadela,
   Sangue, M_Arena_*.
   Em cada FBX: ModelImporter.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "<nome embutido>"), mat);
   SaveAndReimport. Os remaps que já existiam continuam.
   Depois abra a Scene_World_02 (já deve estar aberta) e confira se as instâncias desses FBX têm override de material ou de
   mesh nos MeshRenderers/MeshFilters; se tiverem, NÃO mexa, só registre em aplicar.json.
4. Tronco: Arvore Genshin Tronco.mat: _BaseMap = Arvore_Casca.png com tiling de .boss/pincel/casca_tiling.json,
   _BumpMap = Arvore_Casca_Normal.png, _BumpScale 0.8, _BarkMap = 1 + EnableKeyword("_BARK_MAP"), _BaseColor = branco.
   Não mude _LEAF_CARDS nem outras propriedades.
5. AssetDatabase.SaveAssets(). Leia o console: erros/avisos novos.

Done when: aplicar.json lista materiais com normal aplicado, M_Marco_* criados, remaps por FBX, overrides encontrados e o
console; nenhum erro novo no console; `git status --short` (filtrando o que outros Codex fizeram) só mostra arquivos de Files.
