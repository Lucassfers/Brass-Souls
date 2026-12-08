"""Paleta compartilhada de 16 x 16 amostras; UVs no centro, origem inferior.

Pode ser executado por Python comum ou pelo Blender. Nao gera arquivos .meta.
As entradas sao estaveis: acrescente novas cores ao final para preservar UVs.
"""
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parents[2]
DESTINO = ROOT / "Assets/Art/Personagens/Texturas/T_Paleta_Personagens.png"
CORES = {
    "pele_clara": "DDA982", "pele_media": "AE7654", "pele_escura": "704632",
    "cabelo_preto": "252325", "cabelo_castanho": "51372A",
    "cabelo_loiro": "BD9556", "cabelo_ruivo": "944D32",
    "couro_claro": "A87748", "couro_marrom": "785037",
    "couro_escuro": "483126", "couro_sombra": "2F2521",
    "tecido_cinza_azulado": "526477", "tecido_cinza": "82858A",
    "tecido_areia": "B8A889", "tecido_vinho": "66383D",
    "tecido_ocre": "A38341", "tecido_antracito": "353D48",
    "metal_claro": "C4CCD2", "metal_medio": "929FA9", "metal_escuro": "626F7B",
    "latao": "BE9954", "bronze": "8D633B", "ferro_escuro": "333A43",
    "osso": "DCD3B6", "tecido_verde": "4D6653", "tecido_azul": "344F72",
    "tecido_vermelho": "903F3B", "branco": "EEEDE5", "preto": "13181E",
    "vermelho_carmim": "A3283F",
}


def uv_da_cor(nome):
    indice = list(CORES).index(nome)
    return ((indice % 16 + .5) / 16, (indice // 16 + .5) / 16)


def gerar(destino=DESTINO):
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    cores = [bytes.fromhex(cor) for cor in CORES.values()]
    cores += [bytes.fromhex(CORES["tecido_antracito"])] * (256 - len(cores))
    linhas = []
    for y in reversed(range(256)):
        linhas.append(b"\x00" + b"".join(cores[(y // 16) * 16 + x // 16] for x in range(256)))

    def chunk(tipo, dados):
        return struct.pack(">I", len(dados)) + tipo + dados + struct.pack(">I", zlib.crc32(tipo + dados))

    destino.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", 256, 256, 8, 2, 0, 0, 0))
                       + chunk(b"IDAT", zlib.compress(b"".join(linhas), 9)) + chunk(b"IEND", b""))
    return destino


def material():
    import bpy
    imagem = bpy.data.images.load(str(gerar()), check_existing=True)
    imagem.colorspace_settings.name = "sRGB"
    mat = bpy.data.materials.get("M_Personagens") or bpy.data.materials.new("M_Personagens")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    saida = nodes.new("ShaderNodeOutputMaterial")
    shader = nodes.new("ShaderNodeBsdfPrincipled")
    textura = nodes.new("ShaderNodeTexImage")
    textura.image = imagem
    textura.interpolation = "Closest"
    textura.extension = "EXTEND"
    nodes.active = textura
    shader.inputs["Roughness"].default_value = .85
    mat.node_tree.links.new(textura.outputs["Color"], shader.inputs["Base Color"])
    mat.node_tree.links.new(shader.outputs["BSDF"], saida.inputs["Surface"])
    return mat


if __name__ == "__main__":
    print(gerar())
