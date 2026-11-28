def ivy(face, hw, hd, u, z0, z1, cx=0, cy=0):
    """Hera trepadeira: ramos sobem pela parede e cada folha (cartão com o atlas Hera_Folha) nasce presa a eles; desvia das aberturas."""
    # O resto do vilarejo deve receber exatamente o sorteio do gerador original.
    z = z0
    while z < z1:
        random.random(); random.random(); random.random(); random.random()
        random.choice("abcd"); random.choice("abc")
        z += 0.3
    rng = random.Random("hera|%s|%.2f|%.2f|%.2f|%.2f|%.2f" % (face, u, z0, z1, cx, cy))

    base = Vector(face_pt(face, hw, hd, 0, 0, 0, cx, cy))
    n = Vector({"F": (0, -1, 0), "B": (0, 1, 0), "R": (1, 0, 0), "L": (-1, 0, 0)}[face])
    t = Vector({"F": (1, 0, 0), "B": (-1, 0, 0), "R": (0, 1, 0), "L": (0, -1, 0)}[face])
    up = Vector((0, 0, 1))
    span = hw if face in "FB" else hd
    bh = next((fp[4] for fp in HOUSE_FP
               if all(abs(a - b) < 1e-6 for a, b in zip(fp[:4], (cx, cy, hw, hd)))), 0)
    # Aberturas deste plano de parede, em coordenadas (a ao longo da parede, z).
    plane, opens = base.dot(n), []
    for mn, mx in OPEN:
        lo, hi = sorted((mn.dot(n), mx.dot(n)))
        if lo <= plane + 0.05 <= hi:
            a0, a1 = sorted(((mn - base).dot(t), (mx - base).dot(t)))
            opens.append((a0, a1, mn.z, mx.z))

    def P(a, height, e):
        return base + t * a + up * height + n * e

    def clearance(height):  # o embasamento de pedra sai até ~0,09 m da parede
        return 0.11 if height < bh + 0.05 else 0.02

    def blocked(a, height, m):
        if abs(a) > span - 0.1:
            return True
        return any(a0 - m < a < a1 + m and b0 - m < height < b1 + m for a0, a1, b0, b1 in opens)

    starts = sorted((u + k * 0.05 for k in range(-16, 17)), key=lambda a: abs(a - u))
    a_start = next((a for a in starts if not blocked(a, z0 + 0.25, 0.15)), None)
    if a_start is None:
        return
    reach = 0.55  # meia-largura máxima da hera em torno do pé

    def grow(a, zz, theta, top, step, wander, max_len):
        """Ramo subindo: vagueia, desvia de aberturas e da borda; sem saída, termina."""
        nodes, length = [(a, zz)], 0.0
        while zz < top and length < max_len:
            for turn in (0.0, 0.45, -0.45, 0.9, -0.9):
                th = max(-1.2, min(1.2, theta + turn))
                a2, z2 = a + math.sin(th) * step, zz + math.cos(th) * step
                if abs(a2 - a_start) < reach and not blocked(a2, z2, rng.uniform(0.05, 0.16)):
                    break
            else:
                break
            a, zz, theta = a2, z2, th * 0.85 + rng.gauss(0, wander)
            nodes.append((a, zz))
            length += step
        return nodes

    mains = []
    count = rng.randint(2, 3)
    for i in range(count):
        spread = (i - (count - 1) / 2) * 0.16
        top = z1 if i == 0 else z1 - rng.uniform(0.2, 0.8)
        nodes = grow(a_start + spread, z0 - 0.05, spread * 2.5 + rng.gauss(0, 0.15), top, 0.09, 0.3, 99)
        if len(nodes) > 2:
            mains.append(nodes)
    if not mains:
        return
    branches = []
    for nodes in mains:
        for a, zz in nodes[2:-2]:
            if rng.random() < 0.13:
                side = rng.choice((-1, 1))
                b = grow(a, zz, side * rng.uniform(0.6, 1.1), min(z1, zz + 0.8), 0.07, 0.2, rng.uniform(0.25, 0.6))
                if len(b) > 2:
                    branches.append(b)
    tendrils = []
    nodes = rng.choice(mains)
    if len(nodes) > 6:
        a, zz = nodes[rng.randrange(int(len(nodes) * 0.7), len(nodes) - 1)]
        phase, hang = rng.uniform(0, math.tau), [(a, zz)]
        for i in range(rng.randint(4, 8)):
            a2, z2 = a + 0.04 * math.sin(phase + i * 0.7), hang[-1][1] - 0.07
            if z2 < z0 or blocked(a2, z2, 0.06):
                break
            hang.append((a2, z2))
        if len(hang) > 2:
            tendrils.append(hang)

    # ---- folhas: um cartão por folha, preso ao ramo pelo pecíolo
    verts, vnorms, occ, quads, uvs = [], [], [], [], []

    def leaf(a, zz, side, progress, kind):
        if kind == "main":
            size = (0.17 - 0.06 * progress) * rng.uniform(0.9, 1.1)
        elif kind == "branch":
            size = (0.14 - 0.04 * progress) * rng.uniform(0.9, 1.1)
        else:
            size = rng.uniform(0.09, 0.12)
        phi = math.radians(rng.uniform(110, 160) if kind == "tendril" else rng.uniform(15, 75)) * side
        N = (n + up * rng.uniform(0.25, 0.55) + t * rng.uniform(-0.2, 0.2)).normalized()
        axis = t * math.sin(phi) + up * math.cos(phi)
        axis = (axis - N * axis.dot(N)).normalized()
        across = axis.cross(N).normalized()
        e = clearance(zz) + rng.uniform(0.02, 0.10)
        root = P(a + side * rng.uniform(0.01, 0.04), zz, e)
        center = root + axis * (0.45 * size)
        ca, cz = (center - base).dot(t), center.z
        m = rng.uniform(-0.02, 0.08)  # margem irregular: a borda junto à porta/janela fica recortada
        if abs(ca) > span - 0.04 or any(a0 - m < ca < a1 + m and b0 - m < cz < b1 + m for a0, a1, b0, b1 in opens):
            return
        corners = [root + across * (x * size) + axis * (y * size) for x, y in ((-0.5, -0.05), (0.5, -0.05), (0.5, 0.95), (-0.5, 0.95))]
        need = max(clearance(p.z) - (p - base).dot(n) for p in corners)
        if need > 0:
            corners = [p + n * need for p in corners]
            e += need
        q = rng.randrange(4)
        ou, ov = (q % 2) * 0.5, (q // 2) * 0.5
        ao = 0.65 + 0.35 * max(0.0, min(1.0, (e - clearance(zz)) / 0.10))
        start = len(verts)
        for p, (uu, vv) in zip(corners, ((0, 0), (1, 0), (1, 1), (0, 1))):
            verts.append(p)
            vnorms.append((N + (p - center).normalized() * 0.3).normalized())  # leve domo: a faixa do toon corta a folha
            occ.append(ao ** 2.2)  # o export grava em sRGB; o arquivo leva 0,65..1
            uvs.append((ou + uu * 0.5, ov + vv * 0.5))
        quads.append(tuple(range(start, start + 4)))

    for kind, group in (("main", mains), ("branch", branches), ("tendril", tendrils)):
        for nodes in group:
            for i, (a, zz) in enumerate(nodes[1:], 1):
                progress = i / (len(nodes) - 1)
                per = {"main": 3, "branch": 2, "tendril": 1}[kind]
                if i == len(nodes) - 1:
                    per = 3  # ponta termina num cacho
                if kind == "main" and progress > 0.7 and rng.random() < 0.3:
                    per -= 1
                for j in range(per):
                    leaf(a, zz + rng.uniform(-0.03, 0.03), 1 if (i + j) % 2 else -1, progress, kind)

    if quads:
        me = bpy.data.meshes.new("hera_folhas_" + face)
        me.from_pydata([tuple(v) for v in verts], [], quads)
        me.materials.append(MATS["HeraFolhas"])
        for p in me.polygons:
            p.use_smooth = True
        uv = me.uv_layers.new(name="UVMap")
        col = me.color_attributes.new(name="LumpOcclusion", type="FLOAT_COLOR", domain="CORNER")
        me.color_attributes.active_color = col
        for lp in me.loops:
            uv.data[lp.index].uv = uvs[lp.vertex_index]
            v = occ[lp.vertex_index]
            col.data[lp.index].color = (v, v, v, 1)
        me.normals_split_custom_set([tuple(vnorms[lp.vertex_index]) for lp in me.loops])
        me.update()
        obj = bpy.data.objects.new("hera_folhas_" + face, me)
        bpy.context.collection.objects.link(obj)
        HERA.append(obj)

    # Ramos visíveis: fitas de Tronco no SM_<modelo>_Vegetacao.
    sv, sf = [], []
    for w0, w1, group in ((0.032, 0.014, mains), (0.018, 0.008, branches), (0.014, 0.007, tendrils)):
        for nodes in group:
            k0 = len(sv)
            for i, (a, zz) in enumerate(nodes):
                pa, pz = nodes[max(0, i - 1)], nodes[min(len(nodes) - 1, i + 1)]
                d = Vector((pz[0] - pa[0], pz[1] - pa[1])).normalized()
                half = (w0 + (w1 - w0) * i / (len(nodes) - 1)) / 2
                for sg in (-1, 1):
                    sv.append(P(a + sg * d.y * half, zz - sg * d.x * half, clearance(zz) + 0.015))
            for i in range(len(nodes) - 1):
                k = k0 + 2 * i
                for tri in ((k, k + 1, k + 3), (k, k + 3, k + 2)):
                    a_, b_, c_ = (sv[q] for q in tri)
                    sf.append(tri if (b_ - a_).cross(c_ - a_).dot(n) > 0 else tri[::-1])
    if sf:
        sm = bpy.data.meshes.new("hera_ramos_" + face)
        sm.from_pydata([tuple(v) for v in sv], [], sf)
        sm.materials.append(MATS["Tronco"])
        source, _ = veg_src("Shrub_01", "center")
        sm.uv_layers.new(name=source.uv_layers.active.name)
        sm.update()
        so = bpy.data.objects.new("hera_ramos_" + face, sm)
        bpy.context.collection.objects.link(so)
        VEG.append(so)
