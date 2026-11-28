import ast, pathlib

root = pathlib.Path(__file__).resolve().parents[2]
path = root / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'
original = path.read_bytes()
text = original.decode('utf-8')
tree = ast.parse(text)
old_ivy = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'ivy')
lines = text.splitlines(keepends=True)
newline = '\r\n' if b'\r\n' in original else '\n'
new_ivy = pathlib.Path(__file__).with_name('nova_ivy.py').read_text(encoding='utf-8')
lines[old_ivy.lineno-1:old_ivy.end_lineno] = [new_ivy.rstrip().replace('\n', newline) + newline]
updated = ''.join(lines)
material = 'mat("Folha2", (0.48, 0.70, 0.22))' + newline
assert updated.count(material) == 1
updated = updated.replace(material, material + 'mat("Hera", (0.13, 0.36, 0.20))' + newline)
ast.parse(updated)
# AST proof: only ivy and the one new material declaration may change.
def unrelated(tree):
    return [ast.dump(n) for n in tree.body
            if not (isinstance(n, ast.FunctionDef) and n.name == 'ivy')
            and not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                     and isinstance(n.value.func, ast.Name) and n.value.func.id == 'mat'
                     and n.value.args and isinstance(n.value.args[0], ast.Constant)
                     and n.value.args[0].value == 'Hera')]
assert unrelated(tree) == unrelated(ast.parse(updated))
path.write_bytes(updated.encode('utf-8'))
print('APPLIED: only ivy() and material Hera changed; original newline style preserved')
