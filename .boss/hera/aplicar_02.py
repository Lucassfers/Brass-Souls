import ast, pathlib
root = pathlib.Path(__file__).resolve().parents[2]
path = root / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'
raw = path.read_bytes(); text = raw.decode('utf-8')
nl = '\r\n' if b'\r\n' in raw else '\n'
fn = next(x for x in ast.parse(text).body if isinstance(x, ast.FunctionDef) and x.name == 'ivy')
lines = text.splitlines(keepends=True)
new = (root / '.boss/hera/nova_ivy_04.py').read_text(encoding='utf-8').rstrip().replace('\n', nl) + nl
lines[fn.lineno - 1:fn.end_lineno] = [new]
out = ''.join(lines); ast.parse(out)
path.write_bytes(out.encode('utf-8'))
print('ok', fn.lineno, fn.end_lineno)
