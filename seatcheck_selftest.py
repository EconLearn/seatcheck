"""Known-answer self-test for seatcheck on synthetic surfaces (no data, no network, ~1 s).

  seatcheck-selftest        (or, from a clone: python3 seatcheck_selftest.py)

Each line prints the known answer, what seatcheck measured, and PASS / FAIL."""
import math, os, sys, tempfile
import numpy as np
from PIL import Image
import seatcheck as sc

STEP, UM = 20.0, 10.0                                   # 20 vx node step, 10 um voxels: 0.2 mm per node step

def _sheet(rows=60, cols=80):
    r, c = np.mgrid[0:rows, 0:cols].astype(np.float64)
    G = np.stack([1000 + c * STEP, 1000 + r * STEP, np.full_like(r, 1000.0)], -1)
    G[..., 2] += 30 * np.sin(G[..., 0] / 300.0)          # gently curved
    return G

def _write(d, G):
    os.makedirs(d)
    for i, ch in enumerate('xyz'): Image.fromarray(G[..., i].astype(np.float32)).save(os.path.join(d, f'{ch}.tif'))
    open(os.path.join(d, 'meta.json'), 'w').write('{"scale": [0.05, 0.05], "format": "tifxyz"}')

def main():
    ok = True
    def check(name, want, got, tol):
        nonlocal ok
        good = (got == want) if isinstance(want, str) else abs(got - want) <= tol
        ok &= good
        print(f"{name:<52} known {want!s:<8} measured {got!s:<8} {'PASS' if good else 'FAIL'}")
    # 1. array border counts as edge
    V = np.ones((50, 60), bool)
    check('edge, 100 %-valid grid, node 3 from border (vx)', 4 * STEP, float(sc.edge_distance_nodes(V, (STEP, STEP))[25, 3]), 1e-6)
    print(f"{'   (naive distance_transform_edt gives)':<52} {sc.edge_distance_nodes(V, (STEP, STEP), pad=False)[25, 3]}")
    # 2. disc seat v circular segment
    V = np.zeros((120, 200), bool); V[:, :100] = True
    for d in (0.5, 10.0):
        reg, ntot, _ = sc.disc_region(V.shape, (60.0, 99.5 - d), (20.0, 20.0)); h = d / 20
        check(f'disc seat, centre {d:g} nodes inside the edge', round(1 - (math.acos(h) - h * math.sqrt(1 - h * h)) / math.pi, 3), round((reg & V).sum() / ntot, 3), 0.02)
    # 3. neighbour shifted along the normal by a known amount -> signed offset and verdict; 4. echo of a shared blob
    with tempfile.TemporaryDirectory() as t:
        G = _sheet(); N = sc.normals(G); _write(f'{t}/t', G)
        for shift, verdict in ((2.0, 'CONTACT'), (6.0, 'SHARED'), (-6.0, 'SHARED'), (14.0, 'SEATED')):
            _write(f'{t}/n{shift:g}', G + shift * N)
            r = sc.run(f'{t}/t', [f'{t}/n{shift:g}'], f'{t}/o', px=[(800, 600)], voxel_um=UM, figure=False)[0]
            check(f'neighbour at {shift:+g} vx: signed offset (vx)', shift, r[f'n{shift:g}:median_offset_vx'], 0.5)
            check(f'neighbour at {shift:+g} vx: verdict', verdict, r['verdict'], 0)
        own = np.zeros((60, 80), np.uint8); own[10:16, 10:16] = 255; own[40:46, 50:56] = 255
        nb = np.zeros((60, 80), np.uint8); nb[10:16, 10:16] = 255
        Image.fromarray(own).save(f'{t}/own.png'); Image.fromarray(nb).save(f'{t}/nb.png')
        rows = sorted(sc.run(f'{t}/t', [f'{t}/n2'], f'{t}/o2', voxel_um=UM, render_scale=1.0, figure=False, render=f'{t}/own.png',
                             neighbour_renders=[f'{t}/nb.png'], mask_threshold=0.5, mask_components=True), key=lambda r: r['centre_row'])
        check('echo: blob on both wraps', 1.0, rows[0]['n2:echo'], 0.1)
        check('echo: blob on this wrap only', 0.0, rows[1]['n2:echo'], 0.1)
    print('SELFTEST PASS' if ok else 'SELFTEST FAIL')
    return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main())
