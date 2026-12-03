# Tarefa: alma única azul-éter na morte do inimigo

Contexto: `Assets/Prefabs/World Managers/World Character Effects Manager.prefab` tem `deathVFX` apontando para o prefab de terceiros
`Assets/Addons/JMO Assets/Cartoon FX Remaster/CFXR Prefabs/Eerie/CFXR2 Souls Escape.prefab` (guid b5c8ca7ed10b61e499cce8ec3b6e2e4c, fileID raiz 5642766282230003982).
Hoje solta várias almas (rateOverTime 10, maxNumParticles 15) e o gradiente vai de ciano a roxo; a Point Light é roxa.

Faça:
1. NÃO altere nada em Assets/Addons. Copie o prefab para `Assets/Prefabs/Visual FX/FX_Alma_Morte.prefab` com um .meta NOVO (guid novo, 32 hex aleatório; copie o resto do .meta original). Os fileIDs internos podem ser mantidos.
2. Na cópia, cor do éter = (0.18039216, 0.9019608, 0.9411765) (46,230,240 /255). Troque toda cor roxa/azul-arroxeada/laranja de tom por esse azul, mantendo os alphas e tempos dos gradientes:
   - Sistema raiz "CFXR2 Souls Escape": ColorModule maxGradient (keys 0..4) -> todas RGB = cor do éter (pode clarear a key0/key1 para (0.6,0.97,1) se quiser o núcleo mais claro, mas nada roxo). startColor também, se tiver tom.
   - Filhos "Smoke" e "Rays": startColor e ColorModule com tom -> cor do éter (branco puro pode ficar branco; laranja/roxo/cinza tingido vira éter).
   - Point Light m_Color -> cor do éter.
3. Uma alma só: no sistema raiz, EmissionModule rateOverTime scalar/minScalar = 0 e adicione um burst em t=0 com count 1 (m_Bursts com uma entrada, cycleCount 1, probability 1, siga o formato YAML de bursts da Unity: time, countCurve scalar 1 minMaxState 0, cycleCount, repeatInterval 0.01, probability 1). maxNumParticles = 1. Smoke/Rays: se acompanham a alma (sub-emitter/trilha), deixe como estão; se emitem várias próprias por taxa, reduza proporcionalmente para não parecer várias almas.
4. Em `World Character Effects Manager.prefab`, troque só o `deathVFX` para o guid novo (mesmo fileID raiz). Nada mais.

Critérios: YAML válido, só esses 3 arquivos novos/alterados (prefab, .meta, manager). Não rode git add/commit. Ao final liste exatamente o que mudou.
