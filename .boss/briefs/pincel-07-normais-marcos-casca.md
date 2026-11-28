Autorização: a árvore de trabalho tem alterações locais de outras tarefas. Não mexa nelas. Não faça commit.

Goal: gerar normal maps de todas as texturas pintadas do vilarejo/vasos, as texturas pintadas novas dos Marcos e a textura
de casca do tronco das árvores. Só Python (numpy + Pillow); nada de Unity.

Files:
- ArtSource/Pincel/pincel.py: acrescentar `normal_map(height, strength) -> PIL.Image RGB` (tangent space, OpenGL/Unity
  +Y, seamless com wrap) — copie a lógica de normal_from_height de Assets/Art/Environment/Textures/generate_environment_textures.py
- Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vila.py e gerar_texturas_vaso.py
- ArtSource/Trees/generate_bark_texture.py (criar)
- Saídas: Assets/Art/Models/Vilarejo/Materiais/Vil_<Nome>_Normal.png (todos os 28 + os 11 novos),
  Vil_<NovoNome>.png (11 novos), Vaso_Madeira_Normal.png, Vaso_Terra_Normal.png, Pedra_Tanque_Normal.png,
  Cortina_Tecido_Normal.png, Assets/Art/Environment/Trees/Arvore_Casca.png e Arvore_Casca_Normal.png,
  .boss/pincel/casca_tiling.json, .boss/tex/* e .boss/pincel/normais.png (folha de revisão)
NÃO crie .meta. Os albedos JÁ EXISTENTES não podem mudar (confira hash antes/depois de todos os Vil_*.png e Vaso/Pedra/Cortina).

1. Normais: altura = Canvas.height() (espessura da tinta) MAIS a estrutura: frestas de tábua, juntas de pedra/tijolo,
   base das fileiras do telhado e nós ficam 1 nível abaixo. Força moderada (relevo de pintura, não de pedra 3D):
   escolha a força para que a média de |nx|,|ny| fique entre 0.06 e 0.15 nos rebocos/folhas/lona/metais e entre 0.10 e 0.25
   nas madeiras/pedras/telhado/terra. Se o recolor não guarda a altura, mantenha um Canvas de altura em paralelo
   pintando as mesmas pinceladas. Normal map também para as variantes B/C.
2. Texturas novas dos Marcos (entram em SPECS, no CLI, na validação e nas folhas; sem esboço, só receita):
   Basalto #69656C, BasaltoMedio #79767C, BasaltoClaro #898489 (256 px / 2 m): pedra rústica sem juntas, pinceladas em
   aglomerados com ângulo próprio por aglomerado (raio 0.3 m), length (0.08,0.25), width (0.03,0.07), cov 2.2, desvio Y' 8-14;
   PedraEntalhe #A29BA0 (256 / 1 m): pedra lisa entalhada, pinceladas finas angle 0 jitter 8, desvio 6-11;
   BronzeVelho #AD8E61, FerroPortao #595961, Ferrugem #A67C61, Patina #7CADA2 (128 / 0.5 m): receita de metal já usada no
   Latao/Ferro (BronzeVelho com 2-4 manchas de pátina feitas de pinceladas curtas na cor #7CADA2), desvio 6-12;
   Estandarte #95383F (256 / 1 m): tecido, receita da Lona, desvio 5-9;
   Domo #59B3AD (256 / 1 m): metal esmaltado liso, receita de metal com value_step 0.015, desvio 4-8;
   Cera #E5DFCE (128 / 0.5 m): pinceladas curtas e suaves verticais (escorrido de vela), desvio 4-8.
3. Casca (ArtSource/Trees/generate_bark_texture.py, mesmo estilo de generate_leaf_texture.py): base #6B472E; 256x256
   cobrindo 0.8 m x 0.8 m; pinceladas verticais (angle 90, jitter 3) length (0.15,0.4), width (0.02,0.05), cov 2.4;
   fendas verticais finas índice -3 com lavender amount 0.2, cov 0.4; desvio Y' 9-16; normal com fendas fundas.
   A UV do tronco em ArtSource/Trees/build_genshin_tree.py é u = volta inteira (k/sides) e v = j/3 por anel.
   Calcule o espaçamento médio dos anéis em metros (levels em build_trunk, para as 3 variantes) e grave
   .boss/pincel/casca_tiling.json = {"x": <repetições na volta, para o tronco de 0.5 m ficar ~0.8 m por tile>, "y": <idem em v>}.

Done when: os 3 geradores + o de casca rodam sem erro, com validações passando (inclusive faixas novas);
`python ArtSource/Pincel/pincel.py --selftest` passa (acrescente: normal_map de altura constante = (128,128,255));
hashes dos albedos existentes inalterados; .boss/pincel/normais.png mostra cada albedo ao lado do seu normal map.
