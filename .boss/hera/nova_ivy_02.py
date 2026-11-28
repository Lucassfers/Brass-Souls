def ivy(face, hw, hd, u, z0, z1, cx=0, cy=0):
    """Hera em tufos de folhagem (cartões com a textura das árvores Genshin): monte no pé, sobe em leque e desvia das aberturas."""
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

    def blocked(a, height, r, extra=0.0):
        if abs(a) > span - 0.12 - 0.4 * r:
            return True
        m = 0.85 * r + extra
        return any(a0 - m < a < a1 + m and b0 - m < height < b1 + m for a0, a1, b0, b1 in opens)

    def on_opening(a, height, m):
        return any(a0 - m < a < a1 + m and b0 - m < height < b1 + m for a0, a1, b0, b1 in opens)

    # Pé: o ponto livre mais próximo de u (a porta da Casa Grande, por exemplo, fica colada à hera).
    starts = sorted((u + k * 0.05 for k in range(-16, 17)), key=lambda a: abs(a - u))
    a_start = next((a for a in starts if not blocked(a, z0 + 0.25, 0.3)), None)
    if a_start is None:
        return
    # ---- tufos: monte no pé + "dedos" que sobem em leque e se ramificam, deixando a parede aparecer entre eles
    lumps = []
    for _ in range(rng.randint(4, 6)):
        a, zz, r = a_start + rng.uniform(-0.4, 0.4), z0 + rng.uniform(0.0, 0.35), rng.uniform(0.18, 0.24)
        if not blocked(a, zz, r):
            lumps.append((a, zz, r))

    def strand(a, zz, theta, top, r0, r1, branch):
        length = max(0.2, top - zz)
        while zz < top:
            progress = 1 - (top - zz) / length
            r = (r0 + (r1 - r0) * progress) * rng.uniform(0.85, 1.15)
            found = False
            for rr in (r, r * 0.7, r * 0.5):  # em vão estreito (quina, entre janelas) o dedo afina em vez de parar
                for turn in (0.0, 0.5, -0.5):  # desvia um pouco de janelas e porta; sem saída, o dedo termina
                    th = theta + turn
                    a2, z2 = a + math.sin(th) * 0.14, zz + max(0.04, math.cos(th)) * 0.14
                    if not blocked(a2, z2, rr, rng.uniform(-0.08, 0.3)):  # margem irregular: borda recortada, não reta
                        found = True
                        break
                if found:
                    r = rr
                    break
            if not found:
                return
            a, zz, theta = a2, z2, max(-0.9, min(0.9, th * 0.85 + rng.gauss(0, 0.35)))
            lumps.append((a, zz, r))
            if rng.random() < 0.3:  # engrossa irregularmente
                side = rng.choice((-1, 1))
                if not blocked(a + side * 0.14, zz, r * 0.8):
                    lumps.append((a + side * 0.14, zz + rng.uniform(-0.05, 0.05), r * 0.8))
            if branch and rng.random() < 0.22:
                strand(a, zz, rng.choice((-1, 1)) * rng.uniform(0.7, 1.1),
                       min(top, zz + rng.uniform(0.3, 0.8)), r * 0.85, 0.09, False)

    count = rng.randint(4, 6)
    for i in range(count):
        spread = (i - (count - 1) / 2) / max(1, count - 1)  # -0.5..0.5: o leque abre para os lados
        top = z1 if i == count // 2 else z1 - rng.uniform(0.3, 1.2)
        strand(a_start + spread * 0.7 + rng.uniform(-0.1, 0.1), z0 + 0.3, spread * 1.4 + rng.gauss(0, 0.2),
               top, rng.uniform(0.16, 0.20), rng.uniform(0.10, 0.13), True)
    if not lumps:
        return

    frames = []
    for a, zz, r in lumps:
        ec = 0.2 * r + 0.04 + (0.06 if zz < bh + 0.05 else 0)
        frames.append((P(a, zz, ec), (r + 0.04, r + 0.04, 0.3 * r + 0.03)))  # raios em (t, up, n): rente à parede

    def inside(p, j):
        C, R = frames[j]
        d = p - C
        return (d.dot(t) / R[0]) ** 2 + (d.dot(up) / R[1]) ** 2 + (d.dot(n) / R[2]) ** 2

    verts, vnorms, occ, quads = [], [], [], []

    def card(pos, nrm, size, center):
        uu = nrm.cross(up)
        if uu.length < 0.01:
            uu = nrm.cross(t)
        uu.normalize()
        vv = nrm.cross(uu).normalized()
        ang = rng.uniform(0, math.tau)
        tg = uu * math.cos(ang) + vv * math.sin(ang)
        bt = nrm.cross(tg)
        corners = [pos + (tg * x + bt * y) * size / 2 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        need = max(clearance(p.z) - (p - base).dot(n) for p in corners)
        if need > 0:
            corners = [p + n * need for p in corners]
        start = len(verts)
        for p in corners:
            local = (p - center).normalized()
            verts.append(p)
            vnorms.append((local * 0.65 + n * 0.35).normalized())
            ao = 0.6 + 0.4 * max(0.0, min(1.0, (local.dot(up) + 1) / 2 * 0.5 + max(0.0, local.dot(n)) * 0.5))
            occ.append(ao ** 2.2)  # o export grava em sRGB; assim o arquivo leva 0,6..1 como nas árvores
        quads.append(tuple(range(start, start + 4)))

    # ---- cartões por tufo (como sample_cards das árvores), só na metade de fora
    alloc = [max(8, round(28 * (r / 0.35) ** 2)) for *_, r in lumps]
    if sum(alloc) > 600:
        k = 600 / sum(alloc)
        alloc = [max(6, int(x * k)) for x in alloc]
    for j, (C, R) in enumerate(frames):
        accepted = tries = 0
        while accepted < alloc[j] and tries < alloc[j] * 30:
            tries += 1
            dz, ph = rng.uniform(-1, 1), rng.uniform(0, math.tau)
            rad = math.sqrt(1 - dz * dz)
            dt, dn = rad * math.cos(ph), rad * math.sin(ph)
            if dn < -0.1:
                continue
            direction = t * dt + up * dz + n * dn
            pos = C + t * (dt * R[0]) + up * (dz * R[1]) + n * (dn * R[2])
            if any(inside(pos, i) < 0.83 for i in range(len(frames)) if i != j) and rng.random() > 0.07:
                continue
            pos += direction * rng.uniform(-0.075, 0.035)
            pa = (pos - base).dot(t)
            if abs(pa) > span - 0.05 or on_opening(pa, pos.z, rng.uniform(-0.05, 0.25)):
                continue
            outward = (t * (dt / R[0]) + up * (dz / R[1]) + n * (dn / R[2])).normalized()
            nrm = (outward + Vector([rng.uniform(-0.13, 0.13) for _ in range(3)])).normalized()
            card(pos, nrm, (0.12 + 0.45 * lumps[j][2]) * rng.uniform(0.85, 1.05), C)
            accepted += 1

    # ---- gavinhas: poucos ramos escapando das bordas, com folhinhas
    stems = []
    edges = sorted(range(len(lumps)), key=lambda i: -abs(lumps[i][0] - a_start))[:max(2, len(lumps) // 6)]
    for i in rng.sample(edges, min(len(edges), rng.randint(2, 4))):
        a, zz, r = lumps[i]
        side = 1 if a >= a_start else -1
        theta = side * rng.uniform(0.5, 1.2)
        nodes = [(a + side * r * 0.6, zz)]
        for _ in range(rng.randint(3, 6)):
            a2 = nodes[-1][0] + math.sin(theta) * 0.08
            z2 = nodes[-1][1] + math.cos(theta) * 0.08
            if blocked(a2, z2, 0.05) or z2 > z1 + 0.2:
                break
            nodes.append((a2, z2))
            theta += rng.gauss(0, 0.25)
        if len(nodes) < 3:
            continue
        stems.append(nodes)
        for a2, z2 in nodes[1:]:
            e = clearance(z2) + 0.05
            card(P(a2, z2, e), (n + up * 0.35 + t * rng.uniform(-0.2, 0.2)).normalized(),
                 rng.uniform(0.16, 0.22), P(a2, z2, 0.0))

    # Cartões: objeto próprio (normais customizadas + oclusão), vai para SM_<modelo>_Hera.
    me = bpy.data.meshes.new("hera_cartoes_" + face)
    me.from_pydata([tuple(v) for v in verts], [], quads)
    me.materials.append(MATS["HeraFolhas"])
    for p in me.polygons:
        p.use_smooth = True
    uv = me.uv_layers.new(name="UVMap")
    col = me.color_attributes.new(name="LumpOcclusion", type="FLOAT_COLOR", domain="CORNER")
    me.color_attributes.active_color = col
    for p in me.polygons:
        for li, coord in zip(p.loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[li].uv = coord
            v = occ[me.loops[li].vertex_index]
            col.data[li].color = (v, v, v, 1)
    me.normals_split_custom_set([tuple(vnorms[l.vertex_index]) for l in me.loops])
    me.update()
    obj = bpy.data.objects.new("hera_cartoes_" + face, me)
    bpy.context.collection.objects.link(obj)
    HERA.append(obj)

    # Ramos das gavinhas: fitas de Tronco no SM_<modelo>_Vegetacao, como antes.
    if stems:
        sv, sf = [], []
        for nodes in stems:
            for i, (a, zz) in enumerate(nodes):
                pa, pz = nodes[max(0, i - 1)], nodes[min(len(nodes) - 1, i + 1)]
                d = Vector((pz[0] - pa[0], pz[1] - pa[1])).normalized()
                half = (0.022 - 0.012 * i / (len(nodes) - 1)) / 2
                for sg in (-1, 1):
                    sv.append(P(a + sg * d.y * half, zz - sg * d.x * half, clearance(zz) + 0.03))
            k0 = len(sv) - 2 * len(nodes)
            for i in range(len(nodes) - 1):
                k = k0 + 2 * i
                for tri in ((k, k + 1, k + 3), (k, k + 3, k + 2)):
                    a_, b_, c_ = (sv[q] for q in tri)
                    sf.append(tri if (b_ - a_).cross(c_ - a_).dot(n) > 0 else tri[::-1])
        sm = bpy.data.meshes.new("hera_ramos_" + face)
        sm.from_pydata([tuple(v) for v in sv], [], sf)
        sm.materials.append(MATS["Tronco"])
        source, _ = veg_src("Shrub_01", "center")
        sm.uv_layers.new(name=source.uv_layers.active.name)
        sm.update()
        so = bpy.data.objects.new("hera_ramos_" + face, sm)
        bpy.context.collection.objects.link(so)
        VEG.append(so)
