def ivy(face, hw, hd, u, z0, z1, cx=0, cy=0):
    """Ramos e folhas facetadas, com sorteio local e UVs compativeis com a Synty."""
    # Preserve exatamente o consumo do gerador antigo, inclusive os dois choices.
    z = z0
    while z < z1:
        random.random(); random.random(); random.random(); random.random()
        random.choice("abcd"); random.choice("abc")
        z += 0.3
    rng = random.Random("hera|%s|%.2f|%.2f|%.2f|%.2f|%.2f" % (face, u, z0, z1, cx, cy))

    base = Vector(face_pt(face, hw, hd, 0, 0, 0, cx, cy))
    normal = Vector({"F": (0, -1, 0), "B": (0, 1, 0),
                     "R": (1, 0, 0), "L": (-1, 0, 0)}[face])
    tangent = Vector({"F": (1, 0, 0), "B": (-1, 0, 0),
                      "R": (0, 1, 0), "L": (0, -1, 0)}[face])
    up = Vector((0, 0, 1))
    span = hw if face in "FB" else hd
    lo, hi = max(u - 0.38, -span + 0.15), min(u + 0.38, span - 0.15)
    bh = next((fp[4] for fp in HOUSE_FP
               if all(abs(a - b) < 1e-6 for a, b in zip(fp[:4], (cx, cy, hw, hd)))), 0)
    vertices, faces, face_mats, uvs = [], [], [], []

    def clamp(a):
        return max(lo, min(hi, a))

    def point(a, height, e):
        return base + tangent * a + up * height + normal * (e + (0.06 if height < bh + 0.05 else 0))

    def triangle(indices, material):
        a, b, c = (vertices[i] for i in indices)
        if (b - a).cross(c - a).dot(normal) < 0:
            indices = tuple(reversed(indices))
        faces.append(indices)
        face_mats.append(material)

    def ribbon(nodes, width0, width1):
        start = len(vertices)
        for i, (a, height) in enumerate(nodes):
            p = nodes[max(0, i - 1)]
            q = nodes[min(len(nodes) - 1, i + 1)]
            da, dz = q[0] - p[0], q[1] - p[1]
            length = max(math.hypot(da, dz), 1e-6)
            half = (width0 + (width1 - width0) * i / max(1, len(nodes) - 1)) / 2
            for sign in (-1, 1):
                aa = clamp(a + sign * dz / length * half)
                zz = max(z0 - 0.05, min(z1 + 0.1, height - sign * da / length * half))
                vertices.append(point(aa, zz, 0.06))
                uvs.append(((sign + 1) / 2, i / max(1, len(nodes) - 1)))
        for i in range(len(nodes) - 1):
            k = start + i * 2
            triangle((k, k + 1, k + 3), 0)
            triangle((k, k + 3, k + 2), 0)

    def leaves(nodes, hanging=False):
        for i, (a, height) in enumerate(nodes):
            progress = i / max(1, len(nodes) - 1)
            # No terco superior, apenas metade dos nos recebe folhas.
            top = max(0, min(1, (height - z0) / max(0.01, z1 - z0)))
            density = 0.5 if top >= 2 / 3 else 1.0
            if rng.random() > density:
                continue
            count = 1 if hanging else (2 if rng.random() < 0.6 else 1)
            for j in range(count):
                side = 1 if (i + j) % 2 else -1
                aa = clamp(a + side * rng.uniform(0.03, 0.10))
                e = rng.uniform(0.07, 0.17)
                size = (rng.uniform(0.07, 0.11) if hanging else
                        rng.uniform(0.13 - 0.04 * progress, 0.20 - 0.07 * progress))
                theta = side * math.radians(rng.uniform(100, 160) if hanging else rng.uniform(25, 80))
                tilt = math.radians(rng.uniform(15, 40))
                axis = tangent * math.sin(theta) + up * math.cos(theta)
                across = tangent * math.cos(theta) - up * math.sin(theta)
                leaf_axis = axis * math.cos(tilt) + normal * math.sin(tilt)
                leaf_normal = normal * math.cos(tilt) - axis * math.sin(tilt)
                outline = [(0, 0), (-0.45, 0.30), (-0.22, 0.62),
                           (0, 1), (0.22, 0.62), (0.45, 0.30)]
                offsets = [across * x + leaf_axis * y for x, y in outline]
                offsets.append(leaf_axis * 0.42 + leaf_normal * 0.12)
                # Mantenha inclusive as pontas dentro da faixa vertical especificada.
                for offset in offsets:
                    if offset.z > 0:
                        size = min(size, (z1 + 0.1 - height) / offset.z)
                    elif offset.z < 0:
                        size = min(size, (z0 - 0.05 - height) / offset.z)
                if size < 0.015:
                    continue
                anchor = point(aa, height, e)
                start = len(vertices)
                vertices.extend(anchor + offset * size for offset in offsets)
                uvs.extend(outline + [(0, 0.42)])
                if progress > 0.75 or e > 0.15:
                    material = 3 if rng.random() < 0.7 else 2
                elif e < 0.10:
                    material = 1
                else:
                    material = 2 if rng.random() < 0.75 else 1
                for k in range(6):
                    triangle((start + k, start + (k + 1) % 6, start + 6), material)

    mains = []
    for side in (-1, 1):
        a, height = clamp(u + side * rng.uniform(0, 0.08)), z0 - 0.05
        end = z1 if side == -1 else max(height + 0.1, z1 - rng.uniform(0.2, 0.6))
        nodes, theta = [(a, height)], 0.0
        while height < end - 1e-6:
            theta = max(-0.7, min(0.7, theta + rng.gauss(0, 0.35)))
            if a < lo + 0.10:
                theta = max(theta, 0.35)
            elif a > hi - 0.10:
                theta = min(theta, -0.35)
            step = min(0.10, (end - height) / math.cos(theta))
            a = clamp(a + math.sin(theta) * step)
            height += math.cos(theta) * step
            nodes.append((a, height))
        mains.append(nodes)
        ribbon(nodes, 0.035, 0.015)
        leaves(nodes)

    candidates = [node for nodes in mains for node in nodes[1:-2]]
    branch_roots = [node for node in candidates if rng.random() < 0.12]
    if len(branch_roots) < 2:
        remaining = [node for node in candidates if node not in branch_roots]
        branch_roots.extend(rng.sample(remaining, min(2 - len(branch_roots), len(remaining))))
    for a, height in branch_roots:
        side = rng.choice((-1, 1))
        if a < lo + 0.15: side = 1
        elif a > hi - 0.15: side = -1
        theta, length = side * rng.uniform(0.6, 1.1), rng.uniform(0.3, 0.8)
        nodes, travelled = [(a, height)], 0.0
        while travelled < length:
            step = min(0.08, length - travelled)
            aa, zz = a + math.sin(theta) * step, height + math.cos(theta) * step
            if aa < lo or aa > hi or zz > z1:
                break
            a, height = aa, zz
            nodes.append((a, height))
            travelled += step
            theta *= 0.9
        if len(nodes) > 1:
            ribbon(nodes, 0.02, 0.01)
            leaves(nodes)

    for _ in range(rng.randint(1, 2)):
        nodes = rng.choice(mains)
        a, height = rng.choice(nodes[max(1, int(len(nodes) * 0.75)):-1])
        length, phase = rng.uniform(0.25, 0.6), rng.uniform(0, 2 * math.pi)
        count = max(2, math.ceil(length / 0.08))
        hanging = [(clamp(a + 0.035 * (math.sin(phase + i * 0.65) - math.sin(phase))),
                    max(z0 - 0.05, height - length * i / count)) for i in range(count + 1)]
        ribbon(hanging, 0.02, 0.01)
        leaves(hanging, hanging=True)

    me = bpy.data.meshes.new("hera_" + face)
    me.from_pydata(vertices, [], faces)
    for name in ("Tronco", "Hera", "Folha", "Folha2"):
        me.materials.append(MATS[name])
    me.polygons.foreach_set("material_index", face_mats)
    # Importar uma fonte Synty nao consome random e revela o nome UV exato.
    source, _ = veg_src("Shrub_01", "center")
    uv = me.uv_layers.new(name=source.uv_layers.active.name)
    for loop in me.loops:
        uv.data[loop.index].uv = uvs[loop.vertex_index]
    me.update()
    obj = bpy.data.objects.new("hera_" + face, me)
    bpy.context.collection.objects.link(obj)
    VEG.append(obj)
