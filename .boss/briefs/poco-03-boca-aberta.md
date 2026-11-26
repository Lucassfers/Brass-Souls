# poco-03 — poço com a boca aberta no gerador; cena volta a usar o mesh do FBX

Leia `.boss/briefs/det-00-contexto.md` e `.boss/briefs/poco-01-balde-corda.md` (mesmo fluxo rápido: cópia temporária do gerador
cortada após `finish_model("Poco")`, OUT temporário `Fonte~/_poco_build/`, RANDSTATE dos modelos até `SM_Poco` =
`.boss/det/head-randstate.txt`, copiar SÓ `SM_Poco.fbx`). NÃO mexa no ramo RUIN de `door_at` (tarefa interrompida de outra pessoa).
Seu relatório anterior: fim de `.boss/logs/poco-01.log`.

## Problema
A instância `Mapa Novo/Vila Steampunk/Vila (spawn)/SM_Poco` na `Scene_World_02` NÃO usa o mesh do FBX: o MeshFilter tem override
para `Assets/Art/Models/Vilarejo/SM_Poco_SemTampa.asset` (cópia antiga feita à mão para tirar a tampa que cobria a água). Por isso
o balde/corda novos não aparecem no jogo. Causa no gerador (seção `# 5) Poço`): `cyl(1.1, 0.9, (0,0,0.45), "Pedra")` e
`cyl(0.85, 0.92, (0,0,0.47), "PedraEscura")` são cilindros FECHADOS; as tampas de cima (z≈0.9) escondem a água (`Agua`, z=0.6).

## Fazer
1. Gerador: troque esses 2 cilindros por um tubo de pedra aberto em cima: parede externa r=1.1 (`Pedra`, normais para fora), parede
   interna r=0.85 (`PedraEscura`, normais para DENTRO), anel do topo entre r=0.85 e 1.1 em z=0.9 (`Pedra`), fundo interno
   `PedraEscura` em z≈0.05; 16 lados, mesmas alturas de hoje. Sem `random` (as 25 pedras e o resto ficam como estão). Gere e copie
   `SM_Poco.fbx` como no poco-01 (nomes de objetos/filhos e materiais iguais; só materiais que já existem).
2. Unity (só `execute_code`, C# 6; se estiver em Play, saia e espere): `AssetDatabase.ImportAsset` do FBX; na instância `SM_Poco` da
   cena, reverta o override do mesh (`PrefabUtility.RevertObjectOverride` no MeshFilter, ou `RevertPropertyOverride` de `m_Mesh`) para
   voltar ao mesh do FBX; se houver MeshCollider ou outro componente na cena apontando para `SM_Poco_SemTampa.asset`, aponte para o
   mesh do FBX. NÃO apague `SM_Poco_SemTampa.asset` (fica sem uso; o Claude avisa o usuário). Não mexa em mais nada da cena.
   Salve a cena.

## Files
`Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py` (só a seção do poço), `Assets/Art/Models/Vilarejo/SM_Poco.fbx`,
`Assets/Scenes/Scene_World_02.unity`, `.boss/poco/*`.

## Done when
1. RANDSTATE até `SM_Poco` = referência; tris do FBX antes -> depois.
2. Prova geométrica: nenhum triângulo do mesh `SM_Poco` cobre o disco da água (r < 0.84) acima de z=0.6, exceto balde, corda, alça,
   sarilho, telhado e postes.
3. Na cena: o MeshFilter da instância usa o mesh do FBX (caminho do asset impresso), nenhuma referência restante a
   `SM_Poco_SemTampa.asset` na cena (grep do GUID no .unity = 0).
4. Capturas (câmera temporária, `renderPostProcessing = true`, FOV 50, near 0.05, RenderTexture 1280x720, PNG; `cam.targetTexture =
   null` e `rt.Release()` ANTES de destruir) em `UIReview/Visual/poco/depois_0.png` de `(-2.2,2.6,21.8)` -> `(-5.0,1.2,24.0)` e
   `depois_1.png` de `(-4.0,2.4,22.6)` -> `(-5.0,1.3,24.0)`: água visível dentro do poço, balde aberto, corda.
5. Console sem erros novos; editor fora do Play.
