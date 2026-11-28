from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent
dest=D.parent/'renders'
for shot in ('a-face','b-conjunto','c-boca','d-bomba','e-ruina'):
    images=[Image.open(D/f'roda01-{shot}-{v}.png').convert('RGB') for v in ('antes','depois')]
    w,h=images[0].size
    sheet=Image.new('RGB',(2*w+30,h+60),(18,25,33)); draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
    for i,(label,im) in enumerate(zip(('ANTES','DEPOIS'),images)):
        sheet.paste(im,(10+i*(w+10),50)); draw.text((20+i*(w+10),13),label,font=font,fill=(235,242,250))
    sheet.save(dest/f'roda01-{shot}.png')
    print('COMPARACAO',dest/f'roda01-{shot}.png')
