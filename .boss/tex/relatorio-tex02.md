# tex-02: UV do vilarejo

RANDSTATE: iguais nos 29 modelos (gerador local antes da edição e versão nova; caminhos incluídos).

Comparação adicional com Git HEAD: iguais (27 checkpoints; HEAD não registrava RANDSTATE, então o wrapper injeta apenas o log).

Gerador alterado: `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`.
UV manual preservada; RNG local; projeção antes de modificadores; veio V pelo comprimento; telhados com fase das ripas.

| FBX | Resultado | Motivo |
|---|---|---|
| `SM_Barril.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `SM_Casa_Grande.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `SM_Casa_Grande_Destruida.fbx` | Não copiado | SM_Casa_Grande_Destruida: bbox [[-7.416594505310059, -5.7901153564453125, -0.1902185082435608], [3.66314435005188, 3.9100005626678467, 9.359999656677246]] → [[-7.416594505310059, -6.250551223754883, -0.1902185082435608], [3.66314435005188, 3.9100005626678467, 9.359999656677246]]; SM_Casa_Grande_Destruida: points  →  |
| `SM_Casa_Pequena.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `SM_Casa_Pequena_Destruida.fbx` | Não copiado | SM_Casa_Pequena_Destruida: bbox [[-4.507254600524902, -4.49252462387085, -0.15371721982955933], [4.149078369140625, 3.4100003242492676, 6.074999809265137]] → [[-4.678068161010742, -4.49252462387085, -0.15371721982955933], [4.149078369140625, 3.4100003242492676, 6.074999809265137]]; SM_Casa_Pequena_Destruida: points  →  |
| `SM_Casa_Roda_Dagua.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `SM_Casa_Roda_Dagua_Destruida.fbx` | Não copiado | SM_Casa_Roda_Dagua_Destruida: bbox [[-6.230000019073486, -4.525654315948486, -0.21827395260334015], [5.007254600524902, 5.900000095367432, 7.0799994468688965]] → [[-6.230000019073486, -4.525654315948486, -0.21827395260334015], [5.178068161010742, 5.900000095367432, 7.0799994468688965]]; SM_Casa_Roda_Dagua_Destruida: points  →  |
| `SM_Cerca_Madeira.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `SM_Floreira.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `SM_Lampiao_Cristal.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `SM_Moinho_Vento.fbx` | Não copiado | SM_Moinho_Vento: topology  →  |
| `SM_Pedras.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `SM_Poco.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `SM_Ponte_Pedra.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `SM_Tanque_Cristal.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Caminho_Pedras.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Caminho_Pedras_Destruido.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Estrada_Curva45.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Estrada_Curva45_Cobre.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Estrada_Curva45_Cobre_Destruida.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Estrada_Curva45_Destruida.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Estrada_Fim.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Estrada_Fim_Destruida.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Estrada_Praca.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Estrada_Praca_Destruida.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Estrada_Reta.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Estrada_Reta_Cobre.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Estrada_Reta_Cobre_Destruida.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |
| `Estrada/SM_Estrada_Reta_Destruida.fbx` | Copiado | Contagens, bbox (1e-4), transformações e slots de material iguais. |

Renders:
- `.boss/renders/tex02-casa-grande.png`
- `.boss/renders/tex02-casa-pequena-destruida.png`
- `.boss/renders/tex02-casa-roda-dagua.png`
- `.boss/renders/tex02-estrada-reta-cobre.png`
- `.boss/renders/tex02-moinho-vento.png`
- `.boss/renders/tex02-poco.png`

Checagens: `.boss/tex/uv-checks.json`, `fbx-comparison.json`, `publish-manifest.json` e logs antes/depois.
Backup do gerador com alterações locais preexistentes: `.boss/tex/gerar_vilarejo_antes.py`.
O arquivo de backup é o estado local anterior à tarefa; não é o conteúdo do commit Git HEAD, que não contém as alterações autorizadas.

Não foram alterados `.meta`, `Fonte~/Vilarejo_Steampunk.blend`, `Marcos/`, arquivos da tex-01 ou materiais Unity.
Sem Unity Editor, commit ou push. A aplicação das texturas finais/tiling na Unity pertence à tex-03.
