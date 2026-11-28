from pathlib import Path
import json, shutil, hashlib
ROOT=Path(__file__).resolve().parents[2]
D=ROOT/'.boss/poco'
proof=json.loads((D/'poco03-validado.json').read_text())
src=ROOT/'Assets/Art/Models/Vilarejo/Fonte~/_poco_build/SM_Poco.fbx'
dst=ROOT/'Assets/Art/Models/Vilarejo/SM_Poco.fbx'
assert hashlib.sha256(src.read_bytes()).hexdigest()==proof['fbx_sha256']
meta=dst.with_suffix('.fbx.meta').read_bytes()
shutil.copy2(src,dst)
assert hashlib.sha256(dst.read_bytes()).hexdigest()==proof['fbx_sha256']
assert dst.with_suffix('.fbx.meta').read_bytes()==meta
print('COPIADO SOMENTE',dst,'SHA256',proof['fbx_sha256'])
