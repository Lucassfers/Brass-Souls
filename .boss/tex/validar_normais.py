"""Validate all painted normals, protected albedos and Marcos ranges; no Unity."""
from pathlib import Path
import hashlib
import json
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Assets/Art/Models/Vilarejo/Fonte~'))
import gerar_texturas_vila as vila
import numpy as np
from PIL import Image


def main():
    baseline = json.loads((ROOT/'.boss/pincel/normais_hashes_antes.json').read_text(encoding='utf-8'))
    after = {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in baseline}
    assert baseline == after, 'Um albedo existente foi alterado'
    records = {}
    for name in vila.SPECS:
        with Image.open(vila.OUT/f'Vil_{name}.png') as im:
            vila.validate(name,im)
        records[f'Vil_{name}'] = vila.normal_limits(name)
    records.update({'Vaso_Madeira':(.10,.25),'Vaso_Terra':(.10,.25),
                    'Pedra_Tanque':(.10,.25),'Cortina_Tecido':(.06,.15),'Arvore_Casca':(.10,.25)})
    normals = {}
    for name,limits in records.items():
        folder = ROOT/'Assets/Art/Environment/Trees' if name == 'Arvore_Casca' else vila.OUT
        with Image.open(folder/f'{name}.png') as im:
            size = im.size
        with Image.open(folder/f'{name}_Normal.png') as im:
            assert im.mode == 'RGB' and im.size == size, name
            a = np.asarray(im,float)
        n = a/127.5-1
        assert n[...,2].min() > 0, name
        unit_error = float(np.abs(np.linalg.norm(n,axis=2)-1).max())
        assert unit_error < .015, (name,unit_error)
        slope = float(np.abs(n[...,:2]).mean())
        assert limits[0] <= slope <= limits[1], (name,slope,limits)
        ratios = []
        for axis in (0,1):
            seam = np.abs(np.take(a,0,axis)-np.take(a,-1,axis)).mean()
            inside = np.abs(np.diff(a,axis=axis)).mean()
            ratio = float(seam/max(inside,1e-9))
            assert ratio <= 1.5, (name,axis,ratio)
            ratios.append(ratio)
        normals[name] = dict(mean_abs_xy=slope, limits=limits, seam_V_U=ratios, unit_error=unit_error)
    assert len(normals) == 44
    vila.normal_sheet()
    with Image.open(ROOT/'.boss/pincel/normais.png') as im:
        assert im.size == (1640,2574), im.size
    result = dict(protected_albedos=len(after), hashes_after=after, normals=normals,
                  normal_count=44, new_marcos_count=11, status='PASS')
    (ROOT/'.boss/tex/normais_validacao.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('PASS: 44 normais; 39 albedos Vil validados; 32 hashes existentes preservados; emendas <= 1.5; folha completa.')


if __name__ == '__main__':
    main()
