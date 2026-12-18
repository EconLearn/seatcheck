"""Border-bug survey: for each public tifxyz mesh, how much does the naive distance_transform_edt overstate the distance
to the surface's edge? Usage: python3 survey/border_survey.py survey/meshes.txt out.csv
meshes.txt: one line per mesh, 'scroll<TAB>voxel_um<TAB>bucket path of the .tifxyz/ folder'. Meshes are read into memory
only (nothing written to disk). Largest meshes need up to ~8 GB RAM."""
import csv, io, sys, urllib.request, numpy as np
from PIL import Image
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import seatcheck as sc

B = "https://vesuvius-challenge-open-data.s3.amazonaws.com/"

def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "seatcheck-survey"})
    return np.array(Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=300).read()))).astype(np.float64)

def main(listfile, out):
    keys = ['scroll', 'mesh', 'um', 'nodes', 'border_valid_nodes', 'max_overstatement_mm', 'pct_overstated_gt_1mm']
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, keys); w.writeheader()
        for line in open(listfile):
            scroll, um, mesh = line.rstrip('\n').split('\t'); um = float(um)
            G = np.stack([get(B + mesh + f'{c}.tif') for c in 'xyz'], -1)
            V = (G[..., 2] > 0) & np.isfinite(G).all(-1)
            if V.sum() < 50: continue
            cx, ry = sc.node_spacing(G, V)
            E = sc.edge_distance_nodes(V, (ry, cx), True) * um * 1e-3
            E0 = sc.edge_distance_nodes(V, (ry, cx), False) * um * 1e-3
            over = (E0 - E)[V]
            border = int(np.concatenate([V[0], V[-1], V[:, 0], V[:, -1]]).sum())
            fin = np.isfinite(over).all()
            w.writerow(dict(scroll=scroll, mesh=mesh, um=um, nodes=int(V.sum()), border_valid_nodes=border,
                            max_overstatement_mm=round(float(over.max()), 2) if fin else 'inf',
                            pct_overstated_gt_1mm=round(float(np.mean(over > 1.0) * 100), 2) if fin else 100.0))
            f.flush(); print(scroll, mesh.split('/')[-2], border, flush=True)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
