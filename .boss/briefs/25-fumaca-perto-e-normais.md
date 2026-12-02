Contexto: branch feat/renascimento-na-caldeira. Há alterações não commitadas de outras tarefas e do usuário: NÃO toque nelas. NÃO use unityMCP. A Unity pode estar em Play: só edite arquivos de texto (YAML), não peça refresh.

Goal: (A) fumaça volumétrica visível de perto, só some quando a câmera está colada; (B) normal maps do vilarejo sem cintilar.

Files (só estes):
- Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Vapor_Volume.mat
- Assets/Art/Models/Vilarejo/Materiais/Fumaca_Incendio_Volume.mat
- Os .meta de TODAS as texturas Assets/Art/Models/Vilarejo/Materiais/*_Normal.png (43 arquivos; liste-os com Get-ChildItem)

A) Nos dois .mat (bloco m_Floats), valores atuais -> novos:
   _NearFadeStart: 1.45 (caldeira) / 1.5 (incêndio) -> 0.15
   _NearFadeEnd:   2.8 (caldeira) / 4 (incêndio)    -> 0.5
   _MinSteps:      10 -> 16
   Não mexer em Fumaca_Cidadela_Volume.mat nem em nenhum outro float.
B) Em cada *_Normal.png.meta, dentro de TextureImporter > textureSettings (ou o bloco equivalente do arquivo): `filterMode` -> 2 (Trilinear) e `aniso` -> 4. Se o arquivo tiver overrides por plataforma com filtro, não existem nesse formato; só esses dois campos. Não mude textureType, mipmaps, maxTextureSize, sRGB ou qualquer outro campo. NÃO toque nos .meta das texturas de cor (sem _Normal).

Rules: edição textual mínima, preservar formatação YAML e fim de linha; não commitar.

Done when: relatório lista os valores antigos -> novos dos .mat e quantos .meta mudaram (esperado 43), e `git diff --stat` só mostra esses arquivos como novos alterados desta tarefa. Confirme por grep que todos os 43 têm `filterMode: 2` e `aniso: 4`.
