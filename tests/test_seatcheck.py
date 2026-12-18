"""Known-answer checks for seatcheck on synthetic surfaces (fast, no network)."""
import math
import numpy as np
import pytest
from PIL import Image

import seatcheck as sc

STEP, UM = 20.0, 10.0          # 20 vx between nodes, 10 um voxels -> 0.2 mm per node step


def flat(rows=60, cols=80, z=1000.0):
    r, c = np.mgrid[0:rows, 0:cols].astype(np.float64)
    return np.stack([1000 + c * STEP, 1000 + r * STEP, np.full_like(r, z)], -1)


def curved(rows=60, cols=80):
    G = flat(rows, cols)
    G[..., 2] += 30 * np.sin(G[..., 0] / 300.0)
    return G


def write(path, G, scale=0.05):
    path.mkdir()
    for i, ch in enumerate("xyz"):
        Image.fromarray(G[..., i].astype(np.float32)).save(path / f"{ch}.tif")
    (path / "meta.json").write_text('{"scale": [%g, %g], "format": "tifxyz"}' % (scale, scale))


def test_pixel_to_node():
    assert sc.px_to_node(400, 200, 0.05) == (10.0, 20.0)


@pytest.mark.parametrize("col", [0, 2, 7])
def test_array_border_counts_as_edge(col):
    """A grid valid up to its border: the true edge distance is (col + 1) node steps; the naive EDT sees no edge at all."""
    V = np.ones((50, 60), bool)
    E = sc.edge_distance_nodes(V, (STEP, STEP), pad=True)
    assert E[25, col] == pytest.approx((col + 1) * STEP)
    assert np.isinf(sc.edge_distance_nodes(V, (STEP, STEP), pad=False)[25, col])


def test_naive_edt_misses_border_but_sees_hole():
    """With one interior hole, the naive EDT measures to the hole even for a node 1 step from the array border."""
    V = np.ones((50, 60), bool)
    V[25, 40] = False
    naive = sc.edge_distance_nodes(V, (STEP, STEP), pad=False)[25, 1]
    padded = sc.edge_distance_nodes(V, (STEP, STEP), pad=True)[25, 1]
    assert naive == pytest.approx(39 * STEP) and padded == pytest.approx(2 * STEP)


@pytest.mark.parametrize("d_nodes", [0.5, 5.0, 10.0])
def test_disc_seat_matches_circular_segment(d_nodes):
    """Surface valid for col < 100; disc of radius 20 nodes centred d nodes inside the edge -> seat = circular-segment share."""
    V = np.zeros((120, 200), bool)
    V[:, :100] = True
    R = 20.0
    rc = (60.0, 99.5 - d_nodes)
    reg, ntot, _ = sc.disc_region(V.shape, rc, (R, R))
    seat = (reg & V).sum() / ntot
    h = d_nodes / R                                    # distance from centre to the edge line, in radii
    expected = 1 - (math.acos(h) - h * math.sqrt(1 - h * h)) / math.pi
    assert seat == pytest.approx(expected, abs=0.02)


@pytest.mark.parametrize("shift,verdict", [(2.0, "CONTACT"), (6.0, "SHARED"), (-6.0, "SHARED"), (14.0, "SEATED")])
def test_slab_verdicts_and_signed_offset(tmp_path, shift, verdict):
    G = curved()
    N = sc.normals(G)
    write(tmp_path / "t", G)
    write(tmp_path / "n", G + shift * N)
    rows = sc.run(str(tmp_path / "t"), [str(tmp_path / "n")], str(tmp_path / "o"), px=[(800, 600)], voxel_um=UM, figure=False)
    r = rows[0]
    assert r["verdict"] == verdict
    assert r["n:median_offset_vx"] == pytest.approx(shift, abs=0.5)
    assert r["seat_pct"] == 100.0


def test_partial_neighbour_gives_partial_slab_share(tmp_path):
    """Neighbour at +6 vx only over cols < 40; a disc centred on col 40 sees it in the slab on about half its area."""
    G = curved()
    N = sc.normals(G)
    Gn = G + 6.0 * N
    Gn[:, 40:, 2] = 0          # invalid beyond col 40
    write(tmp_path / "t", G)
    write(tmp_path / "n", Gn)
    rows = sc.run(str(tmp_path / "t"), [str(tmp_path / "n")], str(tmp_path / "o"), px=[(40 * 20 - 10, 30 * 20)], voxel_um=UM, disc_mm=1.0, figure=False)
    assert 35 <= rows[0]["n:in_slab_pct"] <= 65


def test_edge_and_off_mesh(tmp_path):
    G = flat()
    write(tmp_path / "t", G)
    # 1 mm disc = 5 node steps; a pixel 2 nodes from the array border runs off the surface
    rows = sc.run(str(tmp_path / "t"), [], str(tmp_path / "o"), px=[(2 * 20, 30 * 20), (40 * 20, 30 * 20), (-100, 30 * 20)], voxel_um=UM, figure=True)
    near, mid, off = rows
    assert near["verdict"] == "EDGE" and near["centre_edge_mm"] == pytest.approx(0.6) and near["centre_edge_mm_unpadded"] == "inf"
    assert mid["verdict"] == "SEATED" and mid["seat_pct"] == 100.0
    assert off["verdict"] == "OFF_MESH"
    assert (tmp_path / "o" / "seat.csv").exists() and (tmp_path / "o" / "seat_0.png").exists()


def test_box_and_mask(tmp_path):
    G = flat()
    write(tmp_path / "t", G)
    m = np.zeros((60 * 20, 80 * 20), np.uint8)
    m[400:600, 400:600] = 255
    Image.fromarray(m).save(tmp_path / "mask.png")
    rows = sc.run(str(tmp_path / "t"), [], str(tmp_path / "o"), boxes=[(400, 400, 600, 600)], mask=str(tmp_path / "mask.png"), voxel_um=UM, figure=False)
    assert [r["verdict"] for r in rows] == ["SEATED", "SEATED"]
    assert rows[1]["region_nodes"] == 100


def test_echo_and_mask_components(tmp_path):
    """Two blobs on the target render; the neighbour (2 vx away: same sheet) shows the first blob at the same 3D spot only."""
    G = curved()
    N = sc.normals(G)
    write(tmp_path / "t", G)
    write(tmp_path / "n", G + 2.0 * N)
    own = np.zeros((60, 80), np.uint8); own[10:16, 10:16] = 255; own[40:46, 50:56] = 255      # render at 1 px per node
    nb = np.zeros((60, 80), np.uint8); nb[10:16, 10:16] = 255
    Image.fromarray(own).save(tmp_path / "own.png"); Image.fromarray(nb).save(tmp_path / "nb.png")
    rows = sc.run(str(tmp_path / "t"), [str(tmp_path / "n")], str(tmp_path / "o"), voxel_um=UM, render_scale=1.0, figure=False,
                  render=str(tmp_path / "own.png"), neighbour_renders=[str(tmp_path / "nb.png")], mask_threshold=0.5, mask_components=True)
    assert len(rows) == 2
    a, b = sorted(rows, key=lambda r: r["centre_row"])
    assert a["verdict"] == b["verdict"] == "CONTACT"
    assert a["render_mean"] == pytest.approx(1.0) and a["n:echo"] > 0.9      # the same blob on both wraps
    assert b["n:echo"] < 0.1                                                 # only on the target
    assert a["region_nodes"] == 36


def test_densify_has_no_stray_points_and_crop_is_exact():
    """Densified points stay on the surface (none pulled towards invalid nodes) and cropping the neighbour gives the same
    distances for every query inside the crop box."""
    G = curved()
    V = np.ones(G.shape[:2], bool)
    V[20:30, 30:45] = False                      # a hole
    V[:, :3] = False                             # an invalid margin
    P, RC = sc.densify(G, V)
    full = sc.dense_tree(G, V)
    d, _ = sc.cKDTree(G[V]).query(P)
    assert d.max() <= STEP          # every point lies inside its own grid cell (stray rim points would be 100s of vx away)
    lo, hi = G[V].min(0) + 200, G[V].max(0) - 200
    crop = sc.dense_tree(G, V, lo=lo, hi=hi)
    Q = G[V & np.all((G >= lo + 60) & (G <= hi - 60), axis=-1)] + (0, 0, 7.0)
    assert np.allclose(full[0].query(Q)[0], crop[0].query(Q)[0])


def test_physical_thresholds_and_edge_too(tmp_path):
    """--slab-um / --contact-um scale with the voxel size; a CONTACT feature that also runs off the surface says so."""
    G = curved()
    N = sc.normals(G)
    write(tmp_path / "t", G)
    write(tmp_path / "n", G + 6.0 * N)
    # 6 vx at 10 um = 60 um: inside a 63 um slab, outside a 50 um slab, CONTACT with a 70 um contact distance
    run = lambda **kw: sc.run(str(tmp_path / "t"), [str(tmp_path / "n")], str(tmp_path / "o"), px=[(800, 600)], voxel_um=UM, figure=False, **kw)[0]
    assert run(slab_um=63.0)["verdict"] == "SHARED"
    assert run(slab_um=50.0)["verdict"] == "SEATED"
    assert run(contact_um=70.0)["verdict"] == "CONTACT"
    edge = sc.run(str(tmp_path / "t"), [str(tmp_path / "n")], str(tmp_path / "o"), px=[(2 * 20, 600)], voxel_um=UM, figure=False, contact_um=70.0)[0]
    assert edge["verdict"] == "CONTACT" and edge["edge_too"] is True and edge["seat_pct"] < 100


def test_render_of_another_grid_is_refused(tmp_path):
    G = flat()
    write(tmp_path / "t", G)
    Image.fromarray(np.zeros((60, 40), np.uint8)).save(tmp_path / "half.png")        # half the width of a 60 x 80 grid at 1 px/node
    with pytest.raises(SystemExit):
        sc.run(str(tmp_path / "t"), [], str(tmp_path / "o"), voxel_um=UM, render_scale=1.0, render=str(tmp_path / "half.png"), mask_threshold=0.5, figure=False)
    sc.run(str(tmp_path / "t"), [], str(tmp_path / "o"), voxel_um=UM, render_scale=1.0, render=str(tmp_path / "half.png"), mask_threshold=0.5, figure=False, allow_size_mismatch=True)


def test_sparse_densify_warns(tmp_path, capsys):
    """20 vx node step / k=2 = 10 vx between neighbour points is too sparse for a 4 vx contact: warn. k=4 (5 vx) is fine."""
    G = flat()
    write(tmp_path / "t", G)
    write(tmp_path / "n", G + (0, 0, 2.0))
    sc.run(str(tmp_path / "t"), [str(tmp_path / "n")], str(tmp_path / "o"), px=[(800, 600)], voxel_um=UM, figure=False, densify=2)
    assert "too sparse" in capsys.readouterr().err
    sc.run(str(tmp_path / "t"), [str(tmp_path / "n")], str(tmp_path / "o"), px=[(800, 600)], voxel_um=UM, figure=False)
    assert "too sparse" not in capsys.readouterr().err


def test_default_densify_silent_on_real_node_steps(tmp_path, capsys):
    """Public meshes have node steps of ~20.02 vx: the default k=4 with a 4 vx contact must not warn."""
    r, c = np.mgrid[0:60, 0:80].astype(np.float64)
    G = np.stack([1000 + c * 20.03, 1000 + r * 20.03, np.full_like(r, 1000.0)], -1)
    write(tmp_path / "t", G)
    write(tmp_path / "n", G + (0, 0, 3.0))
    sc.run(str(tmp_path / "t"), [str(tmp_path / "n")], str(tmp_path / "o"), px=[(800, 600)], voxel_um=UM, figure=False)
    assert "too sparse" not in capsys.readouterr().err
    sc.run(str(tmp_path / "t"), [str(tmp_path / "n")], str(tmp_path / "o"), px=[(800, 600)], voxel_um=UM, figure=False, densify=2, contact_um=70.0)
    assert "too sparse" in capsys.readouterr().err                          # 10 vx spacing v 7 vx contact still warns
