def ivy(face, hw, hd, u, z0, z1, cx=0, cy=0):
    """Hera cheia, com folhas voltadas para a luz e contidas na faixa da parede."""
    # O resto do vilarejo deve receber exatamente o sorteio do gerador original.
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
    bottom, top = z0 - 0.05, z1 + 0.1
    bh = next((fp[4] for fp in HOUSE_FP
               if all(abs(a - b) < 1e-6 for a, b in zip(fp[:4], (cx, cy, hw, hd)))), 0)
    vertices, faces, face_mats, uvs, leaf_records = [], [], [], [], []
    # Interpolacao suave: a borda muda com a altura, sem serrilhar as folhas.
    noise_step = 0.45
    widths = [rng.uniform(0.18, 0.30) for _ in range(math.ceil((top - bottom) / noise_step) + 2)]

    def band(height):
        k = max(0, min(len(widths) - 1.000001, (height - bottom) / noise_step))
        i, f = int(k), k % 1
        f = f * f * (3 - 2 * f)
        width = widths[i] * (1 - f) + widths[i + 1] * f
        return max(u - width, -span + 0.15), min(u + width, span - 0.15)

    def clamp(a, height):
        lo, hi = band(height)
        return max(lo + 0.002, min(hi - 0.002, a))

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
            p, q = nodes[max(0, i - 1)], nodes[min(len(nodes) - 1, i + 1)]
            da, dz = q[0] - p[0], q[1] - p[1]
            length = max(math.hypot(da, dz), 1e-6)
            half = (width0 + (width1 - width0) * i / max(1, len(nodes) - 1)) / 2
            for sign in (-1, 1):
                zz = max(bottom, min(top, height - sign * da / length * half))
                vertices.append(point(clamp(a + sign * dz / length * half, zz), zz, 0.06))
                uvs.append(((sign + 1) / 2, i / max(1, len(nodes) - 1)))
        for i in range(len(nodes) - 1):
            k = start + i * 2
            triangle((k, k + 1, k + 3), 0)
            triangle((k, k + 3, k + 2), 0)

    def leaf(a, height, side, progress, hanging, lane):
        growth = max(progress, max(0, min(1, (height - z0) / max(0.01, z1 - z0))))
        minimum, maximum = ((0.10, 0.14) if hanging else
                            (0.17 - 0.04 * growth, 0.26 - 0.08 * growth))
        size = rng.uniform(minimum, maximum)
        theta = side * math.radians(rng.uniform(100, 160) if hanging else rng.uniform(25, 80))
        # N aponta para fora E para cima; o eixo e projetado no plano de N.
        leaf_normal = (normal + up * rng.uniform(0.35, 0.7) + tangent * rng.uniform(-0.15, 0.15)).normalized()
        axis = tangent * math.sin(theta) + up * math.cos(theta)
        axis = (axis - leaf_normal * axis.dot(leaf_normal)).normalized()
        across = axis.cross(leaf_normal).normalized()
        outline = [(0, 0), (-0.45, 0.30), (-0.22, 0.62),
                   (0, 1), (0.22, 0.62), (0.45, 0.30)]
        offsets = [across * x + axis * y for x, y in outline]
        offsets.append(axis * 0.42 + leaf_normal * 0.04)
        # Ajuste a ancora pela extensao INTEIRA, em cada altura da borda irregular.
        # Nas faixas cortadas pelo canto, limite o tamanho sem sair da faixa pedida.
        while True:
            dh = [v.z * size for v in offsets]
            zz = max(bottom - min(dh), min(top - max(dh), height))
            left = max(band(zz + v.z * size)[0] - v.dot(tangent) * size for v in offsets) + 0.001
            right = min(band(zz + v.z * size)[1] - v.dot(tangent) * size for v in offsets) - 0.001
            if left <= right:
                break
            size *= 0.96
            if size < minimum:
                # Uma folha mais vertical cabe mesmo nas heras junto aos cantos.
                size = minimum
                axis = (up - leaf_normal * up.dot(leaf_normal)).normalized()
                across = axis.cross(leaf_normal).normalized()
                offsets = [across * x + axis * y for x, y in outline]
                offsets.append(axis * 0.42 + leaf_normal * 0.04)
        lo, hi = band(zz)
        # Tres faixas alternadas cobrem a largura em vez de sobrepor todas no ramo.
        desired = lo + (hi - lo) * lane - sum(v.dot(tangent) for v in offsets[:6]) * size / 6
        desired = desired * 0.8 + (a + side * rng.uniform(0.03, 0.10)) * 0.2
        aa = max(left, min(right, desired))
        e = rng.uniform(0.08, 0.18)
        anchor = point(aa, zz, e)
        points = [anchor + v * size for v in offsets]
        # Uma translacao rigida preserva N e a dobra; inclui as pedras salientes.
        clearance = max((0.09 if v.z < bh + 0.05 else 0) + 0.0305 - (v - base).dot(normal) for v in points)
        if clearance > 0:
            points = [v + normal * clearance for v in points]
        start, first_face = len(vertices), len(faces)
        vertices.extend(points)
        uvs.extend(outline + [(0, 0.42)])
        for k in range(6):
            triangle((start + k, start + (k + 1) % 6, start + 6), 2)
        # Atribuir as cotas depois permite 55/25/20 sem perder a regra de posicao.
        depth = sum((v - base).dot(normal) for v in points) / 7
        leaf_records.append((first_face, growth, depth, size, rng.random()))

    def leaves(nodes, hanging=False):
        for i, (a, height) in enumerate(nodes):
            progress = i / max(1, len(nodes) - 1)
            # Nunca saltar nos: o topo mantem a mesma densidade dos ramos baixos.
            count = 2 if hanging else 3
            # Todas as pontas terminam em cacho de tres folhas.
            if i == len(nodes) - 1:
                count = 3
            for j in range(count):
                lane = (j + 0.5) / count
                if i % 2:
                    lane = 1 - lane
                lane = max(0.05, min(0.95, lane + rng.uniform(-0.10, 0.10)))
                leaf(a, height + rng.uniform(-0.025, 0.025),
                     1 if (i + j) % 2 else -1, progress, hanging, lane)

    mains = []
    for side in (-1, 1):
        a, height = clamp(u + side * rng.uniform(0, 0.08), bottom), bottom
        end = z1 if side == -1 else max(height + 0.1, z1 - rng.uniform(0.2, 0.6))
        nodes, theta = [(a, height)], 0.0
        while height < end - 1e-6:
            theta = max(-0.7, min(0.7, theta + rng.gauss(0, 0.35)))
            lo, hi = band(height)
            if a < lo + 0.10:
                theta = max(theta, 0.35)
            elif a > hi - 0.10:
                theta = min(theta, -0.35)
            step = min(0.10, (end - height) / math.cos(theta))
            height += math.cos(theta) * step
            a = clamp(a + math.sin(theta) * step, height)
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
        lo, hi = band(height)
        side = rng.choice((-1, 1))
        if a < lo + 0.15: side = 1
        elif a > hi - 0.15: side = -1
        theta, length = side * rng.uniform(0.6, 1.1), rng.uniform(0.3, 0.8)
        nodes, travelled = [(a, height)], 0.0
        while travelled < length:
            step = min(0.08, length - travelled)
            aa, zz = a + math.sin(theta) * step, height + math.cos(theta) * step
            lo, hi = band(zz)
            if aa < lo + 0.002 or aa > hi - 0.002 or zz > z1:
                break
            a, height = aa, zz
            nodes.append((a, height))
            travelled += step
            theta *= 0.9
        if len(nodes) > 1:
            ribbon(nodes, 0.02, 0.01)
            leaves(nodes)

    # No maximo uma gavinha por hera, tambem com folhas em todos os nos e na ponta.
    nodes = rng.choice(mains)
    a, height = rng.choice(nodes[max(1, int(len(nodes) * 0.75)):-1])
    length, phase = rng.uniform(0.25, 0.6), rng.uniform(0, 2 * math.pi)
    count = max(2, math.ceil(length / 0.08))
    hanging = []
    for i in range(count + 1):
        zz = max(bottom, height - length * i / count)
        hanging.append((clamp(a + 0.035 * (math.sin(phase + i * 0.65) - math.sin(phase)), zz), zz))
    ribbon(hanging, 0.02, 0.01)
    leaves(hanging, hanging=True)

    # Hera: folhas internas/baixas. Folha2: maiores, externas e no topo/pontas.
    n_dark, n_light = round(len(leaf_records) * 0.20), round(len(leaf_records) * 0.25)
    dark = sorted(leaf_records, key=lambda r: r[2] + r[1] * 0.13 + r[4] * 0.025)[:n_dark]
    dark_ids = {r[0] for r in dark}
    light = sorted((r for r in leaf_records if r[0] not in dark_ids),
                   key=lambda r: r[1] * 0.15 + r[2] + r[3] * 0.7 + r[4] * 0.04,
                   reverse=True)[:n_light]
    light_ids = {r[0] for r in light}
    for first, *_ in leaf_records:
        material = 1 if first in dark_ids else (3 if first in light_ids else 2)
        face_mats[first:first + 6] = [material] * 6

    me = bpy.data.meshes.new("hera_" + face)
    me.from_pydata(vertices, [], faces)
    for name in ("Tronco", "Hera", "Folha", "Folha2"):
        me.materials.append(MATS[name])
    me.polygons.foreach_set("material_index", face_mats)
    source, _ = veg_src("Shrub_01", "center")
    uv = me.uv_layers.new(name=source.uv_layers.active.name)
    for loop in me.loops:
        uv.data[loop.index].uv = uvs[loop.vertex_index]
    me.update()
    obj = bpy.data.objects.new("hera_" + face, me)
    bpy.context.collection.objects.link(obj)
    VEG.append(obj)
