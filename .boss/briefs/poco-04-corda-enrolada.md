# poco-04 — corda enrolada no sarilho com a MESMA cara da corda que desce

Mesmas regras e fluxo de `.boss/briefs/poco-01-balde-corda.md` e `poco-03-boca-aberta.md` (leia): cópia temporária do gerador
cortada após `finish_model("Poco")`, OUT `Fonte~/_poco_build/`, RANDSTATE até `SM_Poco` = `.boss/det/head-randstate.txt`, copiar
SÓ `SM_Poco.fbx`, nomes/filhos/materiais iguais. NÃO mexa no ramo RUIN de `door_at`. Relatórios anteriores: fim de
`.boss/logs/poco-01.log` e `poco-03.log`.

## Reclamação do usuário (captura de perto, no jogo)
"A corda que vai até o balde está bonita; a que fica na volta da madeira continua horrenda." Hoje são 12 TOROS lisos separados
(`gerar_vilarejo.py` ~linhas 1753-1761): parece mola/tubo sanfonado, com vão entre os anéis, nada de corda.

## Fazer
1. Troque os 12 toros por UMA corda contínua em hélice em volta do eixo (eixo `Madeira` r=0.08 em X, z=2.3): raio da linha central
   = 0.08 + raio da corda (encostada no eixo, sem vão e sem atravessar > 3 mm), passo = diâmetro da corda + 1 mm (voltas
   ENCOSTADAS umas nas outras), ~10 voltas centradas em x=0 (x de ~-0.23 a ~+0.23).
2. A corda da hélice é igual à que desce: 3 fios torcidos (mesmo diâmetro total 0.045, mesmo passo de torção 0.07, mesmo
   material `Corda`), com os fios girando em volta da linha central da HÉLICE (referencial transportado ao longo da curva; reuse
   `poco_tube`). Resolução menor é aceitável: 5 lados por fio, ~6 passos por torção. Orçamento: a corda enrolada ≤ 7.000 tris.
3. Continuidade: a última volta termina no ponto tangente da frente-baixo do rolo e CONTINUA na corda que desce (mesma posição,
   mesma direção, sem nó, sem vão, sem degrau visível; se der, mesma fase dos fios). Recalcule `bucket_x/bucket_y` a partir desse
   ponto (balde, alça e corda continuam no mesmo prumo). A ponta do começo da hélice fica escondida (termina encostada no eixo sob a
   primeira volta, ou com uma amarração fina de corda).
4. Remova o `poco_rng` se ficar sem uso. Nenhum `random` global novo. Nada mais do poço muda.

## Files
`Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py` (só a seção do poço), `Assets/Art/Models/Vilarejo/SM_Poco.fbx`, `.boss/poco/*`.
A cena já usa o mesh do FBX (não mexa na cena).

## Done when
1. RANDSTATE até `SM_Poco` = referência; tris do FBX antes -> depois e só da corda enrolada.
2. Prova geométrica: distância da linha central da hélice ao eixo X = raio do eixo + raio da corda (±3 mm); distância entre voltas
   vizinhas = diâmetro (±3 mm); junção hélice -> corda pendurada com desvio < 2 mm e ângulo < 10°.
3. Render EEVEE ANTES|DEPOIS em `.boss/poco/`: close do sarilho de frente-baixo a ~1 m (como o jogador vê da borda do poço).
   Olhe com olho de diretor de arte: tem de ler como corda enrolada, igual à que desce.
4. Unity (só `execute_code`, C# 6; se estiver em Play, saia e espere): `AssetDatabase.ImportAsset` do FBX com ForceUpdate; captura
   (câmera temporária, `renderPostProcessing = true`, FOV 50, near 0.05, RenderTexture 1280x720, PNG; `cam.targetTexture = null` e
   `rt.Release()` ANTES de destruir) em `UIReview/Visual/poco/sarilho_depois.png` de `(-4.0,1.7,23.1)` olhando `(-5.0,2.25,24.0)`.
   Console sem erros novos; editor fora do Play.
