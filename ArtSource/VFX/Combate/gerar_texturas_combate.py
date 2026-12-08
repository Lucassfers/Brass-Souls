"""Gera máscaras originais de combate, sem ler imagens ou assets de terceiros."""

from pathlib import Path
from io import BytesIO
import importlib.util
import shutil
import site
import sys

# -I omite os pacotes já instalados com --user neste Windows. Acrescenta somente
# esse diretório conhecido, sem processar .pth nem importar código do projeto.
sys.dont_write_bytecode = True
if any(importlib.util.find_spec(nome) is None for nome in ("numpy", "PIL", "scipy")):
    pacotes_usuario = Path(site.getusersitepackages())
    if pacotes_usuario.is_dir():
        sys.path.append(str(pacotes_usuario))

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter


SEMENTE = 20261207
SUPERSAMPLE = 2
DESTINO = Path(__file__).resolve().parents[3] / "Assets/Art/VFX/Texturas/Combate"


def suave(inicio, fim, valor):
    t = np.clip((valor - inicio) / (fim - inicio), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def grade(largura, altura):
    u = (np.arange(largura * SUPERSAMPLE) + 0.5) / (largura * SUPERSAMPLE)
    v = (np.arange(altura * SUPERSAMPLE) + 0.5) / (altura * SUPERSAMPLE)
    return np.meshgrid(u, v)


def ruido(formato, rng, sigma):
    campo = gaussian_filter(rng.standard_normal(formato), sigma=sigma, mode="reflect")
    return campo / max(float(campo.std()), 1e-6)


def faisca(u, v, rng):
    y = 2.0 * v - 1.0
    ponta = np.clip(1.0 - y * y, 0.0, 1.0) ** 0.85
    x = np.abs(2.0 * u - 1.0)
    largura = 0.065 * ponta + 0.002
    nucleo = 1.0 - suave(largura * 0.65, largura, x)
    halo = 0.38 * np.exp(-((x / (largura * 3.0)) ** 2))
    return np.maximum(nucleo, halo) * suave(0.0, 0.15, ponta)


def brilho(u, v, rng):
    r = np.hypot(2.0 * u - 1.0, 2.0 * v - 1.0)
    return np.clip(1.0 - r / 0.96, 0.0, 1.0) ** 2.5


def explosao(u, v, rng, quantidade, oca):
    x, y = 2.0 * u - 1.0, 2.0 * v - 1.0
    r = np.hypot(x, y)
    alfa = np.zeros_like(r) if oca else 1.0 - suave(0.16, 0.25, r)
    passo = 2.0 * np.pi / quantidade
    for i in range(quantidade):
        angulo = passo * (i + rng.uniform(-0.28, 0.28))
        comprimento = rng.uniform(0.48, 0.93)
        largura = rng.uniform(0.018, 0.047) if oca else rng.uniform(0.065, 0.14)
        eixo = x * np.cos(angulo) + y * np.sin(angulo)
        lateral = np.abs(-x * np.sin(angulo) + y * np.cos(angulo))
        afunilamento = largura * np.clip(1.0 - eixo / comprimento, 0.0, 1.0)
        espinho = 1.0 - suave(afunilamento, afunilamento + 0.003, lateral)
        espinho *= suave(0.0, 0.025, eixo) * (1.0 - suave(comprimento - 0.012, comprimento, eixo))
        alfa = np.maximum(alfa, espinho * rng.uniform(0.65, 1.0))
    if oca:
        alfa *= suave(0.12, 0.17, r)
    return alfa


def estrela(u, v, rng):
    return explosao(u, v, rng, 12, False)


def estrela_vazada(u, v, rng):
    # Repete exatamente a estrela cheia, recortando somente o centro.
    cheia = estrela(u, v, np.random.default_rng(SEMENTE + 2))
    r = np.hypot(2.0 * u - 1.0, 2.0 * v - 1.0)
    return cheia * suave(0.35, 0.40, r)


def espinhos(u, v, rng):
    return explosao(u, v, rng, 28, True)


def anel(u, v, rng):
    x, y = 2.0 * u - 1.0, 2.0 * v - 1.0
    r, angulo = np.hypot(x, y), np.arctan2(y, x)
    # Harmônicos inteiros fecham o contorno sem emenda angular.
    irregularidade = np.zeros_like(r)
    for frequencia in (7, 13, 23, 37):
        irregularidade += np.sin(angulo * frequencia + rng.uniform(0, 2 * np.pi))
    raio = 0.80 + 0.004 * irregularidade
    perfil = suave(raio - 0.10, raio - 0.018, r) * (1.0 - suave(raio, raio + 0.012, r))
    quebra = 0.55 + 0.45 * suave(-2.0, 0.6, irregularidade)
    return perfil * quebra


def espirito(u, v, rng):
    # Cabeça arredondada na base e cauda contínua, sem rosto ou estrias.
    altura = 1.0 - v
    centro = 0.49 + 0.065 * suave(0.2, 0.95, altura)
    cabeca = np.sqrt(np.clip(1.0 - ((altura - 0.26) / 0.22) ** 2, 0.0, 1.0))
    cauda = np.clip((0.96 - altura) / 0.70, 0.0, 1.0) ** 1.35
    largura = 0.28 * np.where(altura < 0.26, cabeca, cauda)
    distancia = np.abs(u - centro)
    perfil = distancia / np.maximum(largura, 0.002)
    corpo = 1.0 - suave(0.35, 1.15, perfil)
    nucleo = np.exp(-((perfil / 0.43) ** 2))
    pontas = suave(0.035, 0.10, altura) * (1.0 - suave(0.86, 0.97, altura))
    return (0.55 * corpo + 0.45 * nucleo) * pontas


def raio_luz(u, v, rng):
    # Feixe ancorado embaixo, abrindo e perdendo densidade na subida.
    altura = 1.0 - v
    largura = 0.035 + 0.34 * altura
    perfil = np.abs(u - 0.5) / largura
    feixe = (1.0 - suave(0.25, 1.0, perfil)) * np.exp(-0.7 * perfil * perfil)
    pontas = suave(0.0, 0.018, altura) * (1.0 - suave(0.65, 0.99, altura))
    return feixe * (1.0 - 0.65 * altura) * pontas


def nevoa(u, v, rng):
    # fBm de quatro escalas; a máscara radial dissolve o contorno irregular.
    campo = sum(peso * ruido(u.shape, rng, sigma * SUPERSAMPLE)
                for peso, sigma in ((0.55, 32), (0.27, 16), (0.13, 8), (0.05, 4)))
    r = np.hypot(2.0 * u - 1.0, 2.0 * v - 1.0)
    mascara = (1.0 - suave(0.15, 0.96, r)) ** 1.3
    densidade = suave(-1.4, 1.3, campo)
    return mascara * densidade


def arma(u, v, rng):
    idade = (1.0 - suave(0.02, 1.0, u)) ** 1.3
    largura = np.clip(1.0 - (2.0 * v - 1.0) ** 2, 0.0, 1.0) ** 1.7
    # Ruído alongado em U produz estrias horizontais discretas.
    estrias = np.clip(0.96 + 0.035 * ruido(u.shape, rng, (1.7, 38)), 0.84, 1.0)
    return idade * largura * estrias


def gota_sangue(u, v, rng):
    x, y = 2.0 * u - 1.0, 2.0 * v - 1.0
    r, angulo = np.hypot(x, y), np.arctan2(y, x)
    irregularidade = sum(np.sin(frequencia * angulo + rng.uniform(0, 2 * np.pi))
                         for frequencia in (5, 9, 13))
    raio = 0.83 + 0.008 * irregularidade
    return 1.0 - suave(raio - 2.0 / 128, raio + 2.0 / 128, r)


def salvar(nome, largura, altura, funcao, indice):
    u, v = grade(largura, altura)
    alfa = funcao(u, v, np.random.default_rng(SEMENTE + indice))
    alfa = np.clip(alfa, 0.0, 1.0).reshape(altura, SUPERSAMPLE, largura, SUPERSAMPLE).mean(axis=(1, 3))
    alfa = np.rint(alfa * 255).astype(np.uint8)
    # Inclusive na lâmina, reserva apenas um texel transparente de proteção.
    alfa[[0, -1], :] = 0
    alfa[:, [0, -1]] = 0
    rgba = np.full((altura, largura, 4), 255, dtype=np.uint8)
    rgba[:, :, 3] = alfa
    dados = BytesIO()
    Image.fromarray(rgba).save(dados, format="PNG")
    caminho = DESTINO / nome
    # Evita reimportar as texturas preexistentes quando seus bytes são iguais.
    if not caminho.exists() or caminho.read_bytes() != dados.getvalue():
        caminho.write_bytes(dados.getvalue())
    cobertura = float(np.mean(alfa / 255.0 > 0.05) * 100.0)
    if cobertura <= 0.0:
        raise RuntimeError("Máscara vazia: " + nome)
    print(f"{nome}: {largura}x{altura}, cobertura (alfa > 0.05): {cobertura:.2f}%")


def main():
    DESTINO.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(DESTINO).free < 64 * 1024 * 1024:
        raise OSError("Espaço insuficiente para gerar as texturas em " + str(DESTINO))
    texturas = (
        ("T_Faisca.png", 64, 256, faisca),
        ("T_Brilho.png", 256, 256, brilho),
        ("T_Estrela_Golpe.png", 512, 512, estrela),
        ("T_Espinhos.png", 512, 512, espinhos),
        ("T_Anel.png", 512, 512, anel),
        ("T_Espirito.png", 256, 512, espirito),
        ("T_Rastro_Arma.png", 512, 128, arma),
        ("T_Estrela_Golpe_Vazada.png", 512, 512, estrela_vazada),
        ("T_Raio_Luz.png", 64, 512, raio_luz),
        ("T_Nevoa.png", 256, 256, nevoa),
        ("T_Gota_Sangue.png", 128, 128, gota_sangue),
    )
    for indice, (nome, largura, altura, funcao) in enumerate(texturas):
        salvar(nome, largura, altura, funcao, indice)


if __name__ == "__main__":
    main()
