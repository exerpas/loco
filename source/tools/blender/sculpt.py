"""Digital clay: signed distance fields with smooth joins, carving, cloth shells and
painted markings, turned into meshes. Also grows real hair for the still renders."""
from lib import *
from skimage.measure import marching_cubes


QUALITY = 1.
def set_quality(q):
    global QUALITY; QUALITY = q


def V3(x): return np.array(x, 'f')
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def smin(a, b, k): h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return a * (1 - h) + b * h - k * h * (1 - h)
def rgb(h): return np.array(srgb(h), 'f')


def E(c, r, k=.05, rot=None): return ('e', V3(c), V3(r if hasattr(r, '__len__') else [r] * 3), k, rot and np.array(Euler(rot).to_matrix(), 'f'))
def C(a, b, ra, rb=None, k=.05): return ('c', V3(a), V3(b), ra, ra if rb is None else rb, k)
def cut(q): return ('-',) + q
def both(f):
    """Mirror a list builder over the y axis."""
    return [q for s in (1, -1) for q in f(s)]


def field(q, P):
    if q[0] == 'e':
        d = P - q[1]
        if q[4] is not None: d = d @ q[4]
        a = d / q[2]; k0 = np.linalg.norm(a, axis=-1); k1 = np.linalg.norm(a / q[2], axis=-1) + 1e-6
        return k0 * (k0 - 1) / k1
    ab = q[2] - q[1]; t = np.clip(((P - q[1]) @ ab) / (ab @ ab + 1e-9), 0, 1)
    return np.linalg.norm(P - (q[1] + t[..., None] * ab), axis=-1) - (q[3] + (q[4] - q[3]) * t)


def solid(prims, P):
    F = np.full(P.shape[:-1], 1e3, 'f')
    for q in prims:
        if q[0] == '-':
            q = q[1:]; k = q[3] if q[0] == 'e' else q[5]
            F = -smin(-F, field(q, P), k)
        else:
            k = q[3] if q[0] == 'e' else q[5]
            F = smin(F, field(q, P), k)
    return F


_lat = np.random.RandomState(9).rand(32, 32, 32).astype('f')
def noise3(P, f):
    p = P * f; i = np.floor(p).astype(int); t = p - i; t = t * t * (3 - 2 * t)
    g = lambda a, b, c: _lat[(i[..., 0] + a) % 32, (i[..., 1] + b) % 32, (i[..., 2] + c) % 32]
    x, y, z = t[..., 0], t[..., 1], t[..., 2]; r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                r = r + g(a, b, c) * (x if a else 1 - x) * (y if b else 1 - y) * (z if c else 1 - z)
    return r


def carve(prims, res=.014, tris=9000, paint=None, fur=None, clip=None, offset=0, disp=None, smooth=1, box=None):
    """Returns verts, faces, rgba. Alpha carries the hair length, 0 to 1."""
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for q in prims:
        if q[0] == '-': continue
        if q[0] == 'e': r = np.full(3, q[2].max()); lo = np.minimum(lo, q[1] - r); hi = np.maximum(hi, q[1] + r)
        else: m = max(q[3], q[4]); lo = np.minimum(lo, np.minimum(q[1], q[2]) - m); hi = np.maximum(hi, np.maximum(q[1], q[2]) + m)
    lo, hi = lo - .06 - offset, hi + .06 + offset
    if box: lo, hi = np.maximum(lo, box[0]), np.minimum(hi, box[1])
    n = np.ceil((hi - lo) / res).astype(int) + 1
    P = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * res for i in range(3)], indexing='ij'), -1).astype('f')

    def F(P):
        f = solid(prims, P) - offset
        if disp is not None: f = f - disp(P)
        if clip is not None: f = -smin(-f, -clip(P), .008)
        return f
    V, T, _, _ = marching_cubes(F(P), 0, spacing=(res,) * 3); V = V + lo; T = T[:, ::-1]
    me = bpy.data.meshes.new('o'); me.from_pydata(V.tolist(), [], T.tolist())
    ob = bpy.data.objects.new('o', me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob
    if smooth: s = ob.modifiers.new('s', 'SMOOTH'); s.iterations = smooth; s.factor = .5
    tris = int(tris * QUALITY)
    if len(T) > tris: d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = tris / len(T)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m2 = ev.to_mesh()
    V = np.array([v.co[:] for v in m2.vertices], 'f'); T = np.array([p.vertices[:] for p in m2.polygons]); ev.to_mesh_clear(); bpy.data.objects.remove(ob)
    N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); e = .01
    c = V[T].mean(1); nn = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    if (F(c + nn * e) - F(c - nn * e)).mean() < 0: T = T[:, ::-1]
    col = np.tile(rgb('#cccccc'), (len(V), 1)) if paint is None else (np.tile(rgb(paint), (len(V), 1)) if isinstance(paint, str) else paint(V))
    a = np.zeros(len(V)) if fur is None else np.clip(fur(V) if callable(fur) else np.full(len(V), fur), 0, 1)
    return V, T, np.concatenate([np.clip(col, 0, 1), a[:, None]], 1)


def put(m, mesh, cls, M=Matrix()):
    """Add a carved mesh to a Model, keeping alpha."""
    V, T, C = mesh
    dst = m.bm(cls); lay = dst.loops.layers.float_color['Col']; vs = [dst.verts.new(M @ Vector(v)) for v in V.tolist()]; C = C.tolist()
    for f in T.tolist():
        try: nf = dst.faces.new([vs[i] for i in f])
        except ValueError: continue
        nf.smooth = True
        for l, i in zip(nf.loops, f): l[lay] = C[i]


def lerp(a, b, t): return a + (b - a) * t[..., None]


def grow_hair(obj, density=9000, length=.05, comb=(-.7, 0, -.35), radius=.0011, seed=1, mat=None, clump=.35, curl=.25, comb_axis=None):
    """Cycles hair on a 'fur' mesh. Colour and length come from its vertex colours."""
    me = obj.data; me.calc_loop_triangles(); rs = np.random.RandomState(seed)
    M = np.array(obj.matrix_world, 'f'); co = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    nt = len(me.loop_triangles); tv = np.empty(nt * 3, 'i'); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3); tl = np.empty(nt * 3, 'i'); me.loop_triangles.foreach_get('loops', tl); tl = tl.reshape(-1, 3)
    cl = np.empty(len(me.loops) * 4, 'f'); me.attributes['Col'].data.foreach_get('color', cl); cl = cl.reshape(-1, 4)
    A, B, Cc = co[tv[:, 0]], co[tv[:, 1]], co[tv[:, 2]]; Nn = np.cross(B - A, Cc - A); area = np.linalg.norm(Nn, axis=1) / 2; Nn /= (area * 2 + 1e-12)[:, None]
    n = int(area.sum() * density); t = rs.choice(nt, n, p=area / area.sum()); u = rs.rand(n, 2); u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]; w = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1).astype('f')
    p = (np.stack([A[t], B[t], Cc[t]], 1) * w[..., None]).sum(1); c = (cl[tl[t]] * w[..., None]).sum(1); L = c[:, 3] * length * rs.uniform(.6, 1.15, n); k = L > .004; p, c, L, nm = p[k], c[k], L[k], Nn[t][k]; n = len(p)
    d = np.array(comb, 'f') @ M[:3, :3].T / (np.linalg.norm(M[:3, 0]) + 1e-9); d = np.tile(d, (n, 1)) if comb_axis is None else comb_axis(p)
    d = d - nm * (d * nm).sum(1, keepdims=True); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-6
    d += (np.stack([noise3(p + o, 14) for o in (0, 7, 13)], -1) - .5) * 2 * clump + rs.randn(n, 3) * .10
    S = 5; pts = np.empty((n, S, 3), 'f')
    for i in range(S):
        q = i / (S - 1); pts[:, i] = p + nm * (L * (q * .62 - q * q * .22))[:, None] + d * (L * (q * q * .75 + q * .25))[:, None] + np.sin(q * 5 + rs.rand(n, 1) * 6) * rs.randn(n, 3) * (L * .05 * q * curl)[:, None]
    hc = bpy.data.hair_curves.new('hair'); hc.add_curves([S] * n)
    hc.attributes['position'].data.foreach_set('vector', pts.reshape(-1)) if 'position' in hc.attributes else hc.points.foreach_set('position', pts.reshape(-1))
    ra = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', np.tile(np.linspace(1, .12, S) * radius, n).astype('f'))
    v = rs.uniform(.82, 1.16, n)[:, None]; cc = np.concatenate([np.clip(c[:, :3] * v, 0, 1), np.ones((n, 1))], 1); ca = hc.attributes.new('Col', 'FLOAT_COLOR', 'CURVE'); ca.data.foreach_set('color', cc.astype('f').reshape(-1))
    ob = bpy.data.objects.new(obj.name + '_hair', hc); bpy.context.scene.collection.objects.link(ob)
    mt = bpy.data.materials.get('hairmat')
    if not mt:
        mt = bpy.data.materials.new('hairmat'); mt.use_nodes = True; nt_ = mt.node_tree; nt_.nodes.clear(); o = nt_.nodes.new('ShaderNodeOutputMaterial'); h = nt_.nodes.new('ShaderNodeBsdfPrincipled'); a = nt_.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'Col'
        h.inputs['Roughness'].default_value = .62; h.inputs['Specular IOR Level'].default_value = .25; h.inputs['Sheen Weight'].default_value = .25; nt_.links.new(a.outputs['Color'], h.inputs['Base Color']); nt_.links.new(h.outputs[0], o.inputs[0])
    hc.materials.append(mt)
    return ob
