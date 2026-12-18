"""Per-winding CONTACT table for one scroll: every winding trace (folder name with wNNN) on one volume that has traces at
w-1 and w+1, each with its public downsampled ink prediction. Lists the public bucket itself; downloads ~5 MB per winding
into --cache (delete it afterwards).

  python3 examples/contact_by_winding.py --scroll PHerc0172 --volume 20241024131838 --voxel-um 7.91 \
      --model november19 --cache cache_0172 --out contact_0172.csv

Columns: winding, ink blobs (prediction >= --threshold, >= --min-nodes grid nodes), CONTACT / SHARED counts and shares, and
the share of CONTACT / SEATED blobs where the adjacent winding's own prediction is also >= --threshold at its nearest point."""
import argparse, csv, os, re, sys, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import seatcheck as sc

B = "https://vesuvius-challenge-open-data.s3.amazonaws.com/"

def ls(prefix, delimiter=None):
    keys, prefixes, token = [], [], None
    while True:
        q = f"?list-type=2&prefix={prefix}" + (f"&delimiter={delimiter}" if delimiter else "") + (f"&continuation-token={urllib.request.quote(token)}" if token else "")
        x = urllib.request.urlopen(urllib.request.Request(B + q, headers={"User-Agent": "seatcheck-example"}), timeout=120).read().decode()
        keys += re.findall(r"<Key>([^<]+)</Key>", x); prefixes += re.findall(r"<Prefix>([^<]+)</Prefix>", x)[1:] if delimiter else []
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", x)
        if not m: return keys, prefixes
        token = m.group(1)

def get(url, path):
    if not os.path.exists(path):
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "seatcheck-example"}), timeout=300) as r, open(path, "wb") as f: f.write(r.read())

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--scroll", required=True); ap.add_argument("--volume", required=True); ap.add_argument("--voxel-um", type=float, required=True)
    ap.add_argument("--model", default="november19", help="substring of the prediction file name")
    ap.add_argument("--threshold", type=float, default=0.5); ap.add_argument("--min-nodes", type=int, default=20)
    ap.add_argument("--slab-um", type=float, help="slab half-thickness in um (default 8 vx)"); ap.add_argument("--contact-um", type=float, help="contact distance in um (default 4 vx)")
    ap.add_argument("--densify", type=int, default=4, help="neighbour points per node step (default 4; 2 only when node step / 2 <= 1.25 x the contact distance, e.g. with --contact-um 32 on 2.4 um volumes)")
    ap.add_argument("--only", help="comma-separated windings to run (default: all)")
    ap.add_argument("--cache", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    _, segs = ls(f"{a.scroll}/segments/", "/")
    W = {}
    for p in segs:
        m = re.search(r"-w(\d{2,4})_", p)
        if not m: continue
        keys = ls(p + "mesh/", "/")[1] + ls(p + "ink-detection/downsampled/")[0]   # only the folders we need (segments also hold large zarrs)
        keys = [k + "z.tif" if k.endswith(".tifxyz/") else k for k in keys]
        mesh = [k for k in keys if re.search(rf"/mesh/[^/]+-on-{a.volume}-[\d.]+um\.tifxyz/z\.tif$", k)]
        ink = [k for k in keys if "/ink-detection/downsampled/" in k and f"volume-{a.volume}" in k and a.model in k]
        if mesh and ink: W.setdefault(int(m.group(1)), (p.rstrip("/").split("/")[-1], mesh[0][:-len("z.tif")], ink[0]))
    def fetch(w):
        d = os.path.join(a.cache, f"{a.scroll}_w{w:03d}"); os.makedirs(d, exist_ok=True)
        for f in ("x.tif", "y.tif", "z.tif", "meta.json"):
            try: get(B + W[w][1] + f, os.path.join(d, f))
            except Exception:
                if f != "meta.json": raise
        get(B + W[w][2], os.path.join(d, "ink.jpg")); return d
    keys = ["winding", "segment", "blobs", "contact", "contact_pct", "shared", "shared_pct", "echo_at_contact_pct", "echo_at_seated_pct"]
    with open(a.out, "w", newline="") as f:
        wr = csv.DictWriter(f, keys); wr.writeheader()
        for w in sorted(W):
            if w - 1 not in W or w + 1 not in W: continue
            if a.only and w not in {int(x) for x in a.only.split(",")}: continue
            lo, me, hi = fetch(w - 1), fetch(w), fetch(w + 1)
            R = sc.run(me, [lo, hi], os.path.join(a.cache, "_out"), voxel_um=a.voxel_um, render_scale=0.4, figure=False, render=me + "/ink.jpg",
                       neighbour_renders=[lo + "/ink.jpg", hi + "/ink.jpg"], mask_threshold=a.threshold, mask_components=True, min_nodes=a.min_nodes,
                       slab_um=a.slab_um, contact_um=a.contact_um, densify=a.densify)
            nl, nh = os.path.basename(lo), os.path.basename(hi)
            def share(rs, ks):
                v = [float(r[k]) >= a.threshold for r in rs for k in ks(r) if r.get(k) not in (None, "")]
                return round(100 * sum(v) / len(v), 1) if v else ""
            con = [r for r in R if r["verdict"] == "CONTACT"]; sh = [r for r in R if r["verdict"] == "SHARED"]; se = [r for r in R if r["verdict"] == "SEATED"]
            n = max(len(R), 1)
            row = dict(winding=w, segment=W[w][0], blobs=len(R), contact=len(con), contact_pct=round(100 * len(con) / n, 1), shared=len(sh), shared_pct=round(100 * len(sh) / n, 1),
                       echo_at_contact_pct=share(con, lambda r: [r["with"] + ":echo_nearest"]), echo_at_seated_pct=share(se, lambda r: [nl + ":echo_nearest", nh + ":echo_nearest"]))
            wr.writerow(row); f.flush(); print(row, flush=True)

if __name__ == "__main__":
    main()
