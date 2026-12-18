"""Download the demo data (public Vesuvius Challenge open data, CC BY-NC 4.0; ~17 MB) into ./data/:
five adjacent PHerc0172 windings (w074-w078) (tifxyz meshes on volume 20241024131838, 7.91 um) and each one's public ink-detection
prediction (the 8x downsampled jpg, i.e. 0.4 grid nodes per pixel). Nothing is redistributed by this repo."""
import os, urllib.request

B = "https://vesuvius-challenge-open-data.s3.amazonaws.com/"
DEMO = [
    ("PHerc0172_w074", "PHerc0172/segments/20251113152136-w074_20251113152136889_flatboi/mesh/20251113152136-on-20241024131838-7.91um.tifxyz/", "PHerc0172/segments/20251113152136-w074_20251113152136889_flatboi/ink-detection/downsampled/PHerc0172-20251113152136-7.91um-53keV-volume-20241024131838-20251222202946-timesformer_scroll5_november19-tile64-stride16-ds8.jpg"),
    ("PHerc0172_w075", "PHerc0172/segments/20251113204233-w075_20251113204233755_flatboi/mesh/20251113204233-on-20241024131838-7.91um.tifxyz/", "PHerc0172/segments/20251113204233-w075_20251113204233755_flatboi/ink-detection/downsampled/PHerc0172-20251113204233-7.91um-53keV-volume-20241024131838-20251222202946-timesformer_scroll5_november19-tile64-stride16-ds8.jpg"),
    ("PHerc0172_w076", "PHerc0172/segments/20251106170358-w076_20251106170358232_flatboi/mesh/20251106170358-on-20241024131838-7.91um.tifxyz/", "PHerc0172/segments/20251106170358-w076_20251106170358232_flatboi/ink-detection/downsampled/PHerc0172-20251106170358-7.91um-53keV-volume-20241024131838-20251222202946-timesformer_scroll5_november19-tile64-stride16-ds8.jpg"),
    ("PHerc0172_w077", "PHerc0172/segments/20251106133152-w077_20251106133152767_flatboi/mesh/20251106133152-on-20241024131838-7.91um.tifxyz/", "PHerc0172/segments/20251106133152-w077_20251106133152767_flatboi/ink-detection/downsampled/PHerc0172-20251106133152-7.91um-53keV-volume-20241024131838-20251222202946-timesformer_scroll5_november19-tile64-stride16-ds8.jpg"),
    ("PHerc0172_w078", "PHerc0172/segments/20250926112011-w078_20250926112011918_flatboi/mesh/20250926112011-on-20241024131838-7.91um.tifxyz/", "PHerc0172/segments/20250926112011-w078_20250926112011918_flatboi/ink-detection/downsampled/PHerc0172-20250926112011-7.91um-53keV-volume-20241024131838-20251222202946-timesformer_scroll5_november19-tile64-stride16-ds8.jpg"),
]

def get(url, path):
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "seatcheck-demo"})
        with urllib.request.urlopen(req, timeout=120) as r, open(path, "wb") as f: f.write(r.read())

def main(root="data"):
    for name, mesh, ink in DEMO:
        d = os.path.join(root, name); os.makedirs(d, exist_ok=True)
        for f in ("x.tif", "y.tif", "z.tif", "meta.json"): get(B + mesh + f, os.path.join(d, f))
        get(B + ink, os.path.join(root, name + "_ink_ds8.jpg"))
        print("got", name)

if __name__ == "__main__":
    main()
