# Abertura de Brass Souls

Uma abertura ilustrada de aproximadamente 61 segundos, como um livro de lendas em tinta e aquarela: seis cenas e um título, em 1920 × 1080, 30 fps e H.264, sem áudio. A narração aparece como legenda queimada em Cinzel. Para o roteiro e as decisões de lore, consulte [BRIEFING.md](BRIEFING.md).

## Estrutura

- `illustrations/sceneNN/`: camadas L0 a L3 e `prompts.md` de cada cena.
- `blender/`: `intro_builder.py`, `sceneNN.py`, `title.py`, `render_all.py` e `test_builder.py`.
- `narration/`: roteiro e arquivos de legenda.
- `renders/final/`: `BrassSouls_Intro.mp4` e `BrassSouls_Intro_textless.mp4` (sem legendas).
- `renders/checks/`: imagens de verificação em resolução completa.

## Requisitos

- Blender 5.3 em `D:\Steam\steamapps\common\Blender\blender.exe`. Não está no PATH; use `--blender` para indicar outro executável.
- Python 3 com Pillow.
- FFmpeg no PATH com libx264 e filtro de legendas libass.

## Renderização e montagem

No PowerShell, dentro de `Cinematics/Intro`:

```powershell
python blender/render_all.py                         # todas as cenas e título
python blender/render_all.py --only scene03          # somente uma cena
python blender/render_all.py --only scene03 --preview # prévia a 50%
python blender/render_all.py --only scene03 --frames 262-262 # intervalo inclusivo
python blender/render_all.py --checks                # imagens de verificação
python assemble.py                                   # montagem final
```

`--only` aceita `scene01` a `scene06` ou `title`. `--checks` pode ser combinado com `--only`, mas não com `--preview` ou `--frames`. As prévias ficam em `renders/preview/`; elas não substituem os quadros de produção.

A montagem exige os 1.830 PNGs de produção em resolução completa e gera os dois vídeos em `renders/final/`. Para substituir vídeos finais existentes, execute `python assemble.py --overwrite`. Tempo de render: <preencher>.

## Ilustrações e tempos

Para trocar uma ilustração, substitua as camadas correspondentes em `illustrations/sceneNN/` e ajuste a configuração da cena em `blender/sceneNN.py`. O dicionário `CONFIG` também controla tempos e movimentos: `ink_start`/`ink_end`, `color_start`/`color_end`, `out_start`/`out_end`, `direction`/`radial`, `move`, `bob`, `rotate`, `glow_pulse`, `ether`, `parallax` e `pos`/`width`/`fit`. Renderize uma prévia e imagens de verificação antes da montagem completa.

Cada uma das seis cenas começa e termina no papel puro. O título é a exceção: termina em preto.

## Narração

As legendas estão em `narration/intro.ass` e `narration/intro.srt`. Para gravar voz, siga [ROTEIRO_NARRACAO.md](narration/ROTEIRO_NARRACAO.md). Use música e voz somente com licença para distribuição.

## Unity

Copie o vídeo final com legendas para `Assets/StreamingAssets/Cinematics/BrassSouls_Intro.mp4`. `IntroCinematicPlayer` o reproduz em **Novo Jogo**, não em **Carregar**. Após 0,75 s do primeiro quadro, é possível pular com qualquer tecla, botão esquerdo ou direito do mouse, ou South, East, Start ou Select do controle. Se o arquivo não existir, o jogo segue diretamente.

Para testar no Editor, abra `Scene_Main_Menu_01`, entre em Play e escolha **Novo Jogo** com um slot livre.

## Whiteboard Video Engine

Foi testado e descartado: o resultado parecia um quadro branco e levou cerca de 11 minutos para 8 segundos. A instalação ficou isolada em `D:\Tools\whiteboard-video-engine`.
