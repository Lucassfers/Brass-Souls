Contexto: branch feat/renascimento-na-caldeira. Há alterações não commitadas de outras tarefas e do usuário: NÃO toque nelas. NÃO use unityMCP (bloqueado para você); o Claude roda o menu e ajusta.

Goal: trocar a fumaça cartoon do CFXR nas fogueiras pela fumaça volumétrica do projeto (shader "BrassSouls/Environment/Vapor Volumetrico").

Files (só este):
- NOVO: Assets/Scripts/Editor/FumacaNasFogueiras.cs

Interface:
- `[MenuItem("Tools/Brass Souls/VFX/Fumaça volumétrica nas fogueiras")] static void Menu()` chama `Aplicar(Padrao)`.
- `public sealed class Ajuste { public Vector3 tamanhoBraseiro = new(1.3f, 3.6f, 1.3f); public Vector3 tamanhoFogueira = new(2f, 5.5f, 2f); public Vector3 tamanhoResidual = new(1.4f, 4f, 1.4f); public float alturaBase = 0.35f; public Dictionary<string,float> floats; public Dictionary<string,Color> cores; }` e `public static Ajuste Padrao` com floats/cores iniciais abaixo.
- `public static void Aplicar(Ajuste a)`:
  1. Material: cria (se não existir) `Assets/Art/Models/Vilarejo/Materiais/Fumaca_Fogueira_Volume.mat` como cópia de `Assets/Art/Models/Vilarejo/Materiais/Fumaca_Incendio_Volume.mat` (new Material(origem) + AssetDatabase.CreateAsset). Em toda chamada aplica a.floats e a.cores (SetFloat/SetColor) e SetDirty + SaveAssetIfDirty. Mantém _PuffTex da origem.
  2. Cena ativa tem de ser Assets/Scenes/Scene_World_02.unity, senão LogError e sai. Não abre nem salva cena; MarkSceneDirty no fim. Tudo com Undo (grupo "Fumaça volumétrica nas fogueiras").
  3. Para cada GameObject chamado "Fogo CFXR" na cena (inclusive inativos não; só ativos na hierarquia):
     - Filho "Smoke" do CFXR (ParticleSystem): SetActive(false) na instância (override de prefab; Undo.RecordObject + PrefabUtility.RecordPrefabInstancePropertyModifications). Chama e "Ember" ficam.
     - Tipo pelo caminho: pai começa com "Socket_Fogo" -> braseiro; pai "Fogueira" -> fogueira; senão -> residual.
     - Cubo de fumaça: IRMÃO do "Fogo CFXR" (mesmo parent), nome "Fumaça volumétrica" (idempotente: se já existir irmão com esse nome perto (<1 m) do fogo, reaproveita). Criado como GameObject novo com MeshFilter (mesh = Resources.GetBuiltinResource<Mesh>("Cube.fbx")) + MeshRenderer (material acima, shadowCastingMode Off, receiveShadows false, lightProbeUsage Off, reflectionProbeUsage Off). SEM collider.
     - Rotação mundo identidade. Escala MUNDO = tamanho do tipo (compense lossyScale do parent). Posição mundo = posição do fogo + Vector3.up * (alturaBase + tamanho.y * 0.5f) — a base do cubo fica a alturaBase acima da base da chama.
  4. Log final com quantos fogos, por tipo.
- Valores iniciais de Padrao (sobrescrevem a cópia do incêndio):
  floats: _MouthRadius 0.12, _RingRadius 0.18, _RingMergeStart 0.05, _RingMergeEnd 0.35, _CapBrimHeight 0.01, _CapTipHeight 0.02, _CapRadius 0.01, _PuffScale 2.4, _RiseSpeed 0.9, _Density 45, _RadiusBottom 0.1, _RadiusTop 0.42, _TopFade 0.35, _TopThin 0.5, _Sway 0.25, _NearFadeStart 0.15, _NearFadeEnd 0.5, _FullQualityDistance 12, _MinSteps 16, _StepCount 28, _GlowFalloff 10.
  cores: _LitColor (0.68,0.66,0.64,1), _MidColor (0.48,0.46,0.45,1), _ShadowColor (0.26,0.25,0.26,1), _GlowColor (0.75,0.32,0.08,1).
  (Todas essas propriedades existem no shader; não invente outras.)

Rules: C# 9, Unity 6; comentários em português; nada além do arquivo listado; não commitar.

Done when: o arquivo existe e está sintaticamente correto (revisão cuidadosa, sem compilador disponível). Não precisa rodar.
