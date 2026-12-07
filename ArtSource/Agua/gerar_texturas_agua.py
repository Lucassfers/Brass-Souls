"""Texturas procedurais da água. Execute com numpy, scipy e Pillow instalados.

Campos internos amostram [0, 1); a exportação amostra o domínio fechado
[0, 1], incluindo o mesmo ponto periódico nas duas bordas.
Flipbooks seguem leitura por linhas; sobras de divisão ficam transparentes.
"""

from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree


SEED = 731905
SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parents[1]
OUTPUT = ROOT / "Assets/Art/Environment/Water/Texturas"
SIZE = 1024


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(seed, frequency, stretch=1):
    """Ruído FFT com frequências inteiras e filtragem elíptica periódica."""
    rng = np.random.default_rng(SEED + seed)
    spectrum = np.fft.rfft2(rng.standard_normal((SIZE, SIZE)))
    fy = np.fft.fftfreq(SIZE)[:, None] * SIZE
    fx = np.fft.rfftfreq(SIZE)[None, :] * SIZE
    radius = np.sqrt(fx * fx + (fy * stretch) ** 2)
    band = np.exp(-0.5 * ((radius - frequency) / (frequency * .32)) ** 2)
    band[(radius < max(1, frequency * .45)) | (radius > frequency * 1.8)] = 0
    band[0, 0] = 0
    field = np.fft.irfft2(spectrum * band, s=(SIZE, SIZE))
    return field / field.std()


def broad_wave_height(stretch=1):
    """Lobos arredondados largos; correnteza alongada em V no toro."""
    rng = np.random.default_rng(SEED + 1)
    spectrum = np.fft.rfft2(rng.standard_normal((SIZE, SIZE)))
    fy = np.fft.fftfreq(SIZE)[:, None] * SIZE
    fx = np.fft.rfftfreq(SIZE)[None, :] * SIZE
    radius = np.sqrt(fx * fx + (fy * stretch) ** 2)
    # Mesmas fases e perfil nas duas normais. A metrica eliptica alonga
    # as formas em V sem reamostragem que quebraria a periodicidade.
    # Somente 2 a 6 ciclos/tile: comprimentos de onda de 1/2 a 1/6.
    band = np.exp(-.5 * ((radius - 3.5) / 1.15) ** 2)
    band[(radius < 2) | (radius > 6)] = 0
    height = np.fft.irfft2(spectrum * band, s=(SIZE, SIZE))
    return height / height.std()


def normal(height, strength):
    # U cresce para a direita; V cresce para cima, oposto às linhas do PNG.
    du = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * SIZE / 2
    dv = (np.roll(height, 1, 0) - np.roll(height, -1, 0)) * SIZE / 2
    scale = strength / np.sqrt(np.mean(du * du + dv * dv))
    vectors = np.stack((-du * scale, -dv * scale, np.ones_like(du)), axis=-1)
    vectors /= np.linalg.norm(vectors, axis=-1, keepdims=True)
    return vectors * .5 + .5


def cellular(seed, count, stretch=1, warp=.018):
    """F2-F1 de Voronoi no toro, com distorção também periódica."""
    rng = np.random.default_rng(SEED + seed)
    points = rng.random((count, 2)) * (1, 1 / stretch)
    tree = cKDTree(points, boxsize=(1, 1 / stretch))
    y, x = np.mgrid[:SIZE, :SIZE] / SIZE
    x = (x + noise(seed + 1, 4, stretch) * warp) % 1
    y = ((y + noise(seed + 2, 5, stretch) * warp) / stretch) % (1 / stretch)
    distances, _ = tree.query(np.stack((x.ravel(), y.ravel()), axis=-1), k=2)
    return (distances[:, 1] - distances[:, 0]).reshape(SIZE, SIZE)


def byte(values):
    return np.rint(np.clip(values, 0, 1) * 255).astype(np.uint8)


def save(name, values, surface=False):
    if surface:
        # Reamostra o toro inteiro, incluindo os extremos coincidentes.
        # Não há mistura de bordas nem correção localizada da imagem.
        axis = np.linspace(0, SIZE, SIZE)
        coords = np.meshgrid(axis, axis, indexing="ij")
        if values.ndim == 3:
            values = np.stack([map_coordinates(values[:, :, c], coords, order=1,
                                               mode="grid-wrap") for c in range(3)], axis=-1)
        else:
            values = map_coordinates(values, coords, order=1, mode="grid-wrap")
    im = Image.fromarray(byte(values))
    path = OUTPUT / (name + ".png")
    im.save(path)
    print(f"Gravado: {path.relative_to(ROOT)} ({im.width}x{im.height}, {im.mode})", flush=True)
    if surface:
        decoded = np.asarray(im, dtype=np.float64) / 255
        lr = np.abs(decoded[:, 0] - decoded[:, -1]).mean()
        tb = np.abs(decoded[0] - decoded[-1]).mean()
        print(f"  Bordas: esquerda/direita={lr:.6f}; topo/base={tb:.6f}", flush=True)
        if max(lr, tb) >= .02:
            raise ValueError(f"Descontinuidade de borda: {name}")
    return im


def surfaces():
    result = []
    for name, stretch in (("T_Agua_Normal_Ondas", 1),
                          ("T_Agua_Normal_Correnteza", 2.5)):
        height = broad_wave_height(stretch)
        image = save(name, normal(height, .28), True)
        # Verifica o PNG quantizado, incluindo a reamostragem das bordas.
        z = np.asarray(image, dtype=np.float64)[:, :, 2] / 255 * 2 - 1
        p5 = np.percentile(z, 5)
        print(f"  Normal Z: percentil 5={p5:.6f}; Z >= 0.85: {(z >= .85).mean():.2%}",
              flush=True)
        if p5 < .85:
            raise ValueError(f"Inclinacao excessiva: {name}")
        result.append(image)
    edges = cellular(20, 75)
    irregular = np.clip(1 + .20 * noise(23, 18), .45, 1.5)
    distance = edges / irregular
    threshold = np.quantile(distance, .25)
    foam = 1 - smooth(threshold * .25, threshold * 1.75, distance)
    result.append(save("T_Agua_Espuma", foam, True))
    print(f"  Espuma acima de 0.5: {(byte(foam) > 127).mean():.2%}", flush=True)
    edges = cellular(30, 100, stretch=5, warp=.012)
    threshold = np.quantile(edges, .23)
    flow = (1 - smooth(.15 * threshold, 1.85 * threshold, edges))
    flow *= np.clip(.85 + .16 * noise(33, 13, 4), .35, 1)
    result.append(save("T_Agua_Espuma_Fluxo", flow, True))
    edges = cellular(40, 62, warp=.026)
    caustics = np.exp(-edges / .010) ** 2.2
    result.append(save("T_Agua_Causticas", caustics, True))
    y, x = np.mgrid[:SIZE, :SIZE] / SIZE
    phase = y * 7 + .30 * noise(50, 4) + .12 * np.sin(2 * np.pi * x * 3)
    shore = .5 + .26 * np.sin(2 * np.pi * phase) + .12 * np.tanh(noise(51, 13))
    shore += .045 * np.tanh(noise(52, 65))
    result.append(save("T_Agua_Intersecao", shore, True))
    print(f"  Media da intersecao: {shore.mean():.4f}", flush=True)
    return result


def grid(w, h):
    y, x = np.mgrid[:h, :w]
    return (x + .5) / w, (y + .5) / h


def ellipse(x, y, cx, cy, rx, ry, softness):
    distance = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
    return 1 - smooth(1 - softness, 1 + softness, distance)


def rgba(alpha):
    data = np.full((*alpha.shape, 4), 255, dtype=np.uint8)
    data[:, :, 3] = byte(alpha)
    return data.astype(np.float64) / 255


def margin(alpha):
    h, w = alpha.shape
    x, y = grid(w, h)
    # A margem externa de 4% é exatamente transparente em cada célula.
    fade = smooth(.04, .075, np.minimum(x, 1 - x))
    fade *= smooth(.04, .075, np.minimum(y, 1 - y))
    return np.clip(alpha, 0, 1) * fade


def crown(w, h):
    x, y = grid(w, h)
    angle = np.arctan2((y - .61) / .67, x - .5)
    radius = np.sqrt((x - .5) ** 2 + ((y - .61) / .67) ** 2)
    lobes = .29 + .045 * np.sin(angle * 7 + .4) + .023 * np.sin(angle * 11)
    alpha = 1 - smooth(.002, .006, np.abs(radius - lobes) - .035)
    alpha *= 1 - smooth(.63, .72, y)
    rng = np.random.default_rng(SEED + 70)
    for i in range(17):
        theta = np.pi + (i + .5) * np.pi / 17
        r = rng.uniform(.32, .44)
        cx, cy = .5 + np.cos(theta) * r, .61 + np.sin(theta) * r
        rx = rng.uniform(.009, .019)
        drop = ellipse(x, y, cx, cy, rx, rx * 1.6, 1.25 / (w * rx))
        alpha = np.maximum(alpha, drop)
    return margin(alpha)


def mist(w, h, t):
    x, y = grid(w, h)
    rng = np.random.default_rng(SEED + 80)
    density = np.zeros((h, w))
    expansion = .30 + .70 * t
    for _ in range(16):
        dx, dy = rng.normal(0, .12, 2)
        radius = rng.uniform(.11, .20) * expansion
        cx, cy = .5 + dx * expansion, .57 + dy * expansion - .13 * t
        density += np.exp(-(((x - cx) / radius) ** 2 + ((y - cy) / radius) ** 2) * 1.8)
    alpha = (1 - np.exp(-density * 1.7)) * .8 * (1 - smooth(.25, 1, t))
    return margin(alpha)


def splash_ring(w, h, t):
    x, y = grid(w, h)
    radius = .065 + .35 * t
    theta = np.arctan2((y - .57) / .42, x - .5)
    r = np.sqrt((x - .5) ** 2 + ((y - .57) / .42) ** 2)
    waviness = .008 * np.sin(9 * theta + 2 * t) + .005 * np.sin(15 * theta)
    width = .018 * (1 - .65 * t)
    alpha = np.exp(-((r - radius - waviness) / width) ** 2 * 2)
    alpha *= .85 + .15 * np.sin(theta)
    rng = np.random.default_rng(SEED + 90)
    for _ in range(22):
        angle = rng.uniform(0, 2 * np.pi)
        travel = radius + .10 * np.sin(np.pi * t) * rng.uniform(.5, 1)
        cx = .5 + np.cos(angle) * travel
        cy = .57 + np.sin(angle) * travel * .42 - .16 * np.sin(np.pi * t)
        drop = ellipse(x, y, cx, cy, .009 * (1 - .5 * t), .02 * (1 - .5 * t), .28)
        alpha = np.maximum(alpha, drop)
    return margin(alpha * (1 - smooth(.45, 1, t)))


def jet(w, h, t):
    x, y = grid(w, h)
    rng = np.random.default_rng(SEED + 100)
    alpha = np.zeros((h, w))
    for i in range(38):
        vx = rng.uniform(-.40, .40)
        speed = rng.uniform(.72, 1.35)
        delay = rng.uniform(0, .12)
        life = max(0, t - delay)
        cx = .5 + vx * life
        cy = .84 - speed * life + .62 * life * life
        rx = rng.uniform(.009, .026) * (1 - .35 * t)
        ry = rx * (1.25 + .65 * (1 - t))
        drop = ellipse(x, y, cx, cy, rx, ry, 1.2 / (w * rx))
        drop *= smooth(0, .04, t - delay) * (1 - smooth(.55, 1, t))
        alpha = np.maximum(alpha, drop)
    return margin(alpha)


def flipbook(name, w, h, columns, rows, renderer):
    cw, ch = w // columns, h // rows
    alpha = np.zeros((h, w))
    for frame in range(columns * rows):
        col, row = frame % columns, frame // columns
        alpha[row * ch:(row + 1) * ch, col * cw:(col + 1) * cw] = renderer(
            cw, ch, frame / (columns * rows - 1))
    return save(name, rgba(alpha))


def particles():
    result = [save("T_Respingo", rgba(crown(1024, 1024)))]
    result.append(flipbook("T_Nevoa_Agua_5x5", 1024, 1024, 5, 5, mist))
    result.append(flipbook("T_Respingo_Circulo_5x5", 2048, 1024, 5, 5, splash_ring))
    result.append(flipbook("T_Respingo_6x6", 1536, 1536, 6, 6, jet))
    x, y = grid(512, 512)
    r = np.sqrt((x - .5) ** 2 + (y - .5) ** 2)
    alpha = np.exp(-((r - .34) / .0065) ** 2 / 2)
    alpha[alpha < 1 / 510] = 0
    result.append(save("T_Onda_Anel", rgba(margin(alpha))))
    return result


def preview(images):
    sheet = Image.new("RGB", (1200, 1320), (24, 35, 49))
    draw = ImageDraw.Draw(sheet)
    names = ["Ondas / normal", "Correnteza / normal", "Espuma", "Espuma fluxo",
             "Causticas", "Intersecao", "Respingo", "Nevoa / 5x5",
             "Respingo circulo / 5x5", "Respingo / 6x6", "Onda anel"]
    for i, (im, label) in enumerate(zip(images, names)):
        left, top = (i % 3) * 400 + 12, (i // 3) * 330 + 12
        draw.text((left, top), f"{i + 1:02d}  {label}   {im.width}x{im.height} {im.mode}", fill="white")
        thumb = im.copy()
        thumb.thumbnail((376, 288), Image.Resampling.LANCZOS)
        ox, oy = left + (376 - thumb.width) // 2, top + 26 + (288 - thumb.height) // 2
        if thumb.mode == "RGBA":
            yy, xx = np.mgrid[:thumb.height, :thumb.width]
            check = np.where((xx // 12 + yy // 12) % 2, 53, 68).astype(np.uint8)
            back = Image.fromarray(np.repeat(check[:, :, None], 3, axis=2)).convert("RGBA")
            thumb = Image.alpha_composite(back, thumb).convert("RGB")
        sheet.paste(thumb, (ox, oy))
    path = SOURCE / "previa_texturas.png"
    sheet.save(path)
    print(f"Gravado: {path.relative_to(ROOT)}", flush=True)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(OUTPUT).free < 256 * 1024 * 1024:
        raise OSError("Reserve pelo menos 256 MiB livres para gerar as texturas.")
    preview(surfaces() + particles())


if __name__ == "__main__":
    main()
