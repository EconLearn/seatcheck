# seatcheck

[![CI](https://github.com/EconLearn/seatcheck/actions/workflows/ci.yml/badge.svg)](https://github.com/EconLearn/seatcheck/actions/workflows/ci.yml) [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/EconLearn/seatcheck/blob/main/examples/quickstart.ipynb)

**Is a feature you see on a scroll-surface render really on that sheet, or is it the next wrap showing through?**

seatcheck takes a traced surface (tifxyz), optionally its render or ink prediction, and its neighbouring wraps. For each feature, given as a pixel, a box or a mask on the render, it reports:
- **seat:** whether the feature sits on valid surface, and what share of it does;
- **true edge:** how far it is from the surface's real edge, counting the end of the array as edge;
- **slab:** which other wraps lie inside the render slab at that spot (signed offset, share of the feature);
- **echo:** whether the other wrap's own render shows the same thing at the same 3D spot.

It needs only CPU: a 100 cm² surface with two neighbours and their predictions takes about 6 s on an idle laptop (without figures) and under 1 GB of memory.

**Correction (19 Dec 2026):** version 0.2 measures the distance to each neighbouring wrap exactly (point to triangle mesh, leaving out triangles that span mesh tears). Version 0.1 measured to a densified point cloud about 5 vx apart, which read small gaps about 0.5 vx too large, so it undercounted CONTACT (≤ 4 vx). Every number below is re-measured with 0.2; for example, CONTACT on w076 is 30 %, up from 28 %. The echo pattern is unchanged.

![seat map of a feature where the neighbouring wrap lies inside the render slab](figures/fig1_0172_w076_shared.png)

## Why it matters
- Renders, and ink predictions made from them, integrate a slab of CT around the surface; its thickness is set by the renderer, so check yours.
- Where another wrap lies inside that slab, or where two winding traces coincide, the same ink can be reported on two windings.
- A surface's edge is also not always where the code thinks it is. `scipy.ndimage.distance_transform_edt` measures distance to zeros *inside* the array, so on a grid that is valid up to its border it reports a node *on* the border as millimetres from any edge.

seatcheck answers these per feature and changes no mesh. Use it on any tracer's output, before attributing a feature to a winding.

## Install
Python 3.9 or newer, on Linux or macOS. The clone also holds the demo script used below:
```
git clone https://github.com/EconLearn/seatcheck
cd seatcheck
python3 -m venv .venv
. .venv/bin/activate
pip install .
seatcheck-selftest
```
This gives the `seatcheck` and `seatcheck-selftest` commands. The self-test is synthetic, needs no data and ends with `SELFTEST PASS`.

To install the commands only, without the demo:
```
pip install git+https://github.com/EconLearn/seatcheck
```

## Quick start (public data, ~17 MB)
One click, no install: [examples/quickstart.ipynb](examples/quickstart.ipynb) on Colab (free CPU). It runs everything below in about a minute.

Run these inside the clone. First, download the PHerc0172 w074-w078 meshes and their public ink predictions into `./data`:
```
python3 fetch_demo.py
```
Then check every ink blob (prediction ≥ 0.5, at least 20 grid nodes) on w076 against the adjacent windings and their own predictions. Add `--no-figure` for the numbers only; without it, one figure per blob is drawn (504 files):
```
seatcheck --seg data/PHerc0172_w076 --neighbours data/PHerc0172_w075 data/PHerc0172_w077 \
  --render data/PHerc0172_w076_ink_ds8.jpg --neighbour-renders data/PHerc0172_w075_ink_ds8.jpg data/PHerc0172_w077_ink_ds8.jpg \
  --render-scale 0.4 --voxel-um 7.91 --mask-threshold 0.5 --mask-components --min-nodes 20 --out out/w076_ink
```
The output, measured on a laptop CPU in 36 s including one figure per feature (6 s with `--no-figure`; peak memory 0.8 GB, resident):
```
504 features; verdicts: SEATED 281, CONTACT PHerc0172_w075 128, SHARED PHerc0172_w075 51, SHARED PHerc0172_w077 23, CONTACT PHerc0172_w077 21
PHerc0172_w075 render >= 0.5 at its point nearest the feature, by verdict: CONTACT 86 % of 128; SHARED 51 % of 51; SEATED 10 % of 281
PHerc0172_w077 render >= 0.5 at its point nearest the feature, by verdict: CONTACT 71 % of 21; SHARED 43 % of 23; SEATED 13 % of 281
```

## Result on public data: PHerc0172 w075-w077 (measured; one model, threshold 0.5)
- 504 predicted-ink blobs on w076.
- **149 (30 %) lie where an adjacent winding trace is within 4 voxels** (CONTACT): the two traces sample the same voxels there.
- **Another 74 (15 %) have an adjacent winding inside the ±8-voxel render slab** (SHARED).

At each blob, look at the *adjacent* winding's own prediction at the nearest point:

| verdict of the w076 blob | w075's prediction is ink (≥ 0.5) | w077's prediction is ink (≥ 0.5) |
|---|---|---|
| CONTACT (neighbour within 4 vx) | **86 %** of 128 | 71 % of 21 |
| SHARED (neighbour inside the slab) | 51 % of 51 | 43 % of 23 |
| SEATED (no neighbour in the slab) | 10 % of 281 | 13 % of 281 |
| base rate (that winding's prediction on its own valid mesh) | 12.3 % | 13.4 % |

Where the traces coincide, the same predicted ink appears on both windings. Where no neighbour is in the slab, the neighbour's prediction is at (or below) its base rate. So before reading a CONTACT or SHARED blob as text on w076, check which winding it belongs to. Fig. 1 is the seat map of a SHARED spot: blue is where another wrap lies inside the slab. Fig. 2 is the seat map of a SEATED spot, for contrast. (Figures 1 and 2 are drawn with version 0.2; the same features had the same verdicts with 0.1.)

![seat map of a seated feature](figures/fig2_0172_w076_seated.png)

Reproduce the table with the Quick-start command; the rows are in `out/w076_ink/seat.csv`.

**How much of a winding's ink is affected depends on the winding.** It is not a scroll-wide rate. The same command on the adjacent windings (swap `--seg` / `--neighbours` / renders):

| winding (neighbours) | ink blobs | CONTACT | SHARED | neighbour's prediction is ink at CONTACT blobs | … at SEATED blobs |
|---|---|---|---|---|---|
| w075 (w074, w076) | 616 | 157 (25 %) | 78 (13 %) | 96 % / 84 % | 11 % / 4 % |
| w076 (w075, w077) | 504 | 149 (30 %) | 74 (15 %) | 86 % / 71 % | 10 % / 13 % |
| w077 (w076, w078) | 518 | 44 (8 %) | 59 (11 %) | 66 % / 87 % | 12 % / 13 % |

The echo pattern (CONTACT ≫ SEATED ≈ base rate) holds on all three.

Sensitivity on w076 (measured):
- CONTACT is 26 / 30 / 33 % for a contact distance of 3 / 4 / 5 vx.
- SHARED depends strongly on the slab: 8 / 15 / 32 % for ±6 / ±8 / ±12 vx.
- The ink threshold matters little: CONTACT is 32 / 30 / 31 % at 0.4 / 0.5 / 0.6.

**Scroll-wide (PHerc0172, 42 windings, 20,997 ink blobs; measured):** 10.3 % of predicted-ink blobs are CONTACT with an adjacent winding trace (9.1 % with version 0.1). Per winding the share is 0.8-29.6 %, and the echo pattern holds on all 42. Table and method: [results/contact_PHerc0172.md](results/contact_PHerc0172.md); reproduce with `examples/contact_by_winding.py`.

**Second scroll (PHerc0139, 35 windings, 2.4 µm volume, another public model; measured):** 19.5 % CONTACT (19.1 % with version 0.1), 2.6-86.4 % per winding. The echo holds on all 35 (median 56 % at CONTACT v 10 % at SEATED). The four windings that ghostkit's geometry audit finds ≥ 50 % coincident with an adjacent winding (w041, w042, w045, w046) have 56-86 % of their ink in CONTACT: [results/contact_PHerc0139.md](results/contact_PHerc0139.md).

## The edge bug, on a public mesh
The public PHerc0172 auto-grown tile `20251115002747-auto_grown_20251115002740308_7_flatboi` (volume 20241024131838) is valid up to the first row of its array. At grid node (0, 151), on that border:

| | edge distance at the node | nearest edge over the 1 mm disc | disc seat | verdict |
|---|---|---|---|---|
| naive `distance_transform_edt` | 7.73 mm | 6.78 mm | n/a | (looks interior) |
| seatcheck (border counted as edge) | **0.16 mm** | **0.16 mm** | 55 % | **EDGE** |

![tile border](figures/fig3_0172_tile_border.png)

Survey of 302 public meshes (PHerc0009B, 0139, 0172, 0343P, 0500P2, 0814, 1447, 1667 and PHercParis4, one volume per scroll; measured; reproduce with `python3 survey/border_survey.py survey/meshes.txt out.csv`, about 30 min and up to 8 GB for the largest meshes; results in `survey/border_survey.csv`):
- **54 meshes have valid nodes on the array border.**
- **On 29 of them the naive distance is overstated by more than 1 mm somewhere (up to 7.6 mm).** These are the PHercParis4 winding-block meshes (19, e.g. `w118-119` 5.7 mm), the PHerc0172 auto-grown tiles (7), and PHerc1667 w018, w023 and the merged w011.
- The affected nodes are the ones near the border: at most 0.3 % of a mesh is overstated by more than 1 mm. So the error is local, but it is exactly where an "is this feature near the edge?" check matters.

It bites wherever a mesh's valid region reaches the end of its array: tiles, crops, sub-windows, and meshes saved without a margin.

## What it outputs (in `--out`)
- **`seat.csv` / `seat.md`:** one row per feature.
  - `on_mesh`, `seat_pct`, `centre_edge_mm` (at the feature's centre node) and `region_edge_mm` (the nearest edge over the whole feature), each with `*_unpadded`, the naive value, for comparison.
  - Per neighbour: `median_offset_vx` (signed, + = along this surface's normal), `in_slab_pct`, `contact_pct`, `echo` (the neighbour's render where it lies in the slab on the node's normal ray) and `echo_nearest` (the same at its nearest point, the control).
  - `verdict` and `with` (which neighbour).
- **`summary.txt`:** the verdict counts and the echo table above.
- **`seat_<i>.png`** (unless `--no-figure`): a ±3 mm same-spot figure in three panels: the seat map (blue = a wrap inside the slab), this surface's render, and the neighbour's own render at the same 3D spots.

Verdicts, in order of precedence:

| verdict | meaning |
|---|---|
| OFF_MESH | the feature's centre is not on a valid node |
| CONTACT | a neighbour lies within 4 vx over ≥ half the feature: the traces share voxels, so the render cannot tell the wraps apart |
| SHARED | a neighbour lies inside the slab (on the normal ray) over ≥ half the feature: the render mixes two wraps |
| EDGE | part of the feature runs off the surface (seat < 100 %) |
| SEATED | on the surface, fully seated, no neighbour inside the slab over half the feature |

A CONTACT or SHARED feature that also runs off the surface has `edge_too = True`.

Features:
- `--px u,v` (a disc of radius `--disc-mm`, default 1 mm);
- `--box u0,v0,u1,v1`;
- `--node r,c` (grid coordinates);
- `--mask PNG`, or `--mask-threshold T` on `--render`; add `--mask-components` to make each blob its own feature.

Render pixel → node: a tifxyz render has one pixel per voxel step, i.e. 1/scale pixels per node. `--render-scale` is the number of nodes per pixel: 0.05 for a full-resolution render, 0.4 for the public `ink-detection/downsampled/*-ds8.jpg` predictions.

## Known-answer self-test
`seatcheck-selftest` (and, after `pip install pytest`, `pytest tests` in the clone: 30 tests) builds synthetic surfaces with known answers:
- the edge distance on a 100 %-valid grid (the naive EDT gives `inf`);
- the disc seat against the circular-segment formula;
- a neighbour shifted along the normal by +2 / ±6 / +14 vx, which must give the right signed offset and CONTACT / SHARED / SEATED;
- a neighbour that covers half the feature, which must give about 50 % in the slab, not 100 %;
- a blob drawn on both wraps' renders (echo ≈ 1) and a blob on one wrap only (echo 0);
- neighbours exactly 1-8 vx away give exactly that offset, and CONTACT switches at exactly 4.0 vx;
- the exact distance equals a brute-force search over every triangle on a curved sheet with holes, and gives the same answer when the neighbour is cropped;
- a torn neighbour is not bridged across the tear.

An independent known-answer bench, written from the spec without reading this code, also passes 26/26.

## Limits
- **Traced neighbours only.** seatcheck only sees neighbours that have been traced; an untraced wrap inside the slab is invisible to it.
- **Echo shows co-occurrence, not cause.** It says the other wrap's prediction shows ink at that spot. Which wrap the ink physically belongs to still needs the CT.
- **Thresholds are judgement calls, in voxels by default.** The 4 vx contact, the ±8 vx slab, the ≥ 50 % rules and the 1 mm disc are reasonable defaults, not calibrated values. Set `--slab` (or `--slab-um`) to the half-thickness your render actually used. On a finer volume (e.g. 2.4 µm), 8 vx is only ±19 µm, so give `--slab-um` / `--contact-um` to keep the physical size.
- **Resolution.** The edge distance is to the nearest invalid node, so it resolves one node step (~0.16 mm at 20-voxel nodes, 7.91 µm). The public ds8 predictions are 8× downsampled.
- **Coordinate frame.** Renders and predictions must come from the same mesh and volume as the `--seg` surface: the same tifxyz grid. seatcheck refuses a render whose size does not match grid / `--render-scale` (for example, a prediction made on the `-t2` variant of a mesh). `render_mean` and `echo` use valid nodes only; predictions often have values where the mesh is invalid.

## Related
[ghostkit](https://github.com/EconLearn/ghostkit) measures neighbouring wraps over whole surfaces (coincident traces, duplicate meshes). seatcheck works per feature, on a render: is *this* blob seated on *this* sheet?

## Data and citation
Meshes and predictions: **Vesuvius Challenge open data** (https://scrollprize.org/data; bucket `vesuvius-challenge-open-data`), **CC BY-NC 4.0**.
- PHerc0172 segments 20251113204233-w075, 20251106170358-w076, 20251106133152-w077 (flatboi meshes) on volume **20241024131838** (7.91 µm), and their public timesformer ink-detection predictions (`…november19…-ds8.jpg`).
- The auto-grown tile 20251115002747-…_7_flatboi on the same volume.

`fetch_demo.py` downloads them; no data is redistributed here. Code: MIT (see LICENSE).
