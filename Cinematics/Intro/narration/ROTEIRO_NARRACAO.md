# Narração — Brass Souls

Montagem: 1920 × 1080, 30 fps, 61 segundos (1830 quadros).
Tempos absolutos; o quadro 1 de cada cena corresponde ao tempo local zero.
O título ocupa 55–61 s e termina em preto (fade local 4,6–6 s).

| Cena | Intervalo da cena | Janela da voz | Texto |
|---|---|---|---|
| 01 — Cidade | 0–9 s | 1,0–8,0 s | Dizem que o Éter mudou para sempre o destino deste mundo. |
| 02 — Florescer | 9–18 s | 10,0–17,2 s | Com ele, cidades floresceram, máquinas ganharam vida, e o impossível deixou de ser sonho. |
| 03 — O preço | 18–28 s | 19,2–27,2 s | Mas o Éter Negro cobrava um preço que ninguém ousava dizer em voz alta: ele devorava almas. |
| 04 — O Mestre | 28–37 s | 29,0–36,2 s | E alguém aprendeu a dominá-lo... e a colher almas com mãos de goblins. |
| 05 — Pedraluz | 37–47 s | 38,2–46,2 s | Longe das grandes cidades, a pequena Pedraluz dormia sem saber o que descia das montanhas. |
| 06 — Sobrevivente | 47–55 s | 48,0–54,4 s | Quando o dia nasceu, restava alguém para ir atrás do que foi levado. |

## Gravação posterior

Português brasileiro, narrador sereno contando uma lenda. Dicção clara,
calor e curiosidade nas cidades; gravidade contida no preço do Éter;
ameaça discreta no Mestre; intimidade em Pedraluz e determinação no final.
Evitar tom de trailer ou horror. Preservar exatamente as palavras acima.
Pronunciar Éter como “É-ter” e Pedraluz como “Pedra-luz”.

Gravar WAV mono, PCM 24 bits, 48 kHz, sem música, reverberação ou
processamento destrutivo; picos próximos de −6 dBFS, sem saturação.
Gravar cada fala separadamente, incluindo um segundo de silêncio antes e
depois para edição. Nomear intro_01.wav até intro_06.wav.
Entregar também uma tomada contínua e alguns segundos do ruído ambiente.
As pausas devem caber nas janelas: respirar após “vida”, após “voz alta”,
e fazer uma pausa curta nas reticências de “dominá-lo...”.
Regravar se exceder a janela; evitar acelerar digitalmente a voz.

Na edição futura, alinhar o início de cada fala à janela absoluta
correspondente. Os silêncios entre as falas e os seis segundos do título
fazem parte do ritmo. A montagem atual é deliberadamente sem áudio.
Usar voz e música com autorização de distribuição.

## Operação

Na raiz do projeto:

```powershell
python Cinematics/Intro/blender/render_all.py --help
python Cinematics/Intro/blender/render_all.py --checks
# Render longo, a executar pelo responsável:
python Cinematics/Intro/blender/render_all.py
# Alternativas: --only scene03 ; --preview (50%, pasta renders/preview)
python Cinematics/Intro/assemble.py
```

O render completo grava renders/<cena>/frames/0001.png em diante.
A montagem exige as 1830 imagens a 1920 × 1080 e FFmpeg no PATH
com libx264 e libass. Executa a partir de Cinematics/Intro, usando caminhos
relativos para legendas e fontes; não depende do diretório de chamada.
Gera renders/final/BrassSouls_Intro_textless.mp4 e BrassSouls_Intro.mp4.
H.264, yuv420p, CRF 18, faststart, 30 fps, sem áudio.
Use assemble.py --overwrite apenas para substituir vídeos existentes.
intro.srt e intro.ass contêm as mesmas falas e janelas, com até duas linhas;
o ASS inclui fade de 400 ms, Cinzel 46 e halo de papel sem caixa.
O título é a exceção ao retorno final ao papel: termina em preto.
