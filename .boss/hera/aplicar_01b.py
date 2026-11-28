"""Only replace ivy() and the Hera color; preserve all other source bytes."""
import ast, pathlib
root = pathlib.Path(__file__).resolve().parents[2]
path = root / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'
original = path.read_bytes()
text = original.decode('utf-8')
tree = ast.parse(text)
fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'ivy')
newline = '\r\n' if b'\r\n' in original else '\n'
lines = text.splitlines(keepends=True)
new_fn = (root / '.boss/hera/nova_ivy_01b.py').read_text(encoding='utf-8').rstrip()
lines[fn.lineno-1:fn.end_lineno] = [new_fn.replace('\n', newline) + newline]
updated = ''.join(lines)
assert updated.count('mat("Hera", (0.13, 0.36, 0.20))') == 1
updated = updated.replace('mat("Hera", (0.13, 0.36, 0.20))', 'mat("Hera", (0.22, 0.48, 0.25))')
def unrelated(tree):
    return [ast.dump(n) for n in tree.body
            if not (isinstance(n, ast.FunctionDef) and n.name == 'ivy')
            and not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                     and isinstance(n.value.func, ast.Name) and n.value.func.id == 'mat'
                     and n.value.args and isinstance(n.value.args[0], ast.Constant)
                     and n.value.args[0].value == 'Hera')]
head = ast.parse((root / '.boss/hera/gerar_vilarejo-original.py').read_text(encoding='utf-8'))
assert unrelated(head) == unrelated(tree) == unrelated(ast.parse(updated))
path.write_bytes(updated.encode('utf-8'))
print('PASS: only ivy() and the Hera declaration differ from HEAD')
