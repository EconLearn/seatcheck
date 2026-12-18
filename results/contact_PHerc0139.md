# PHerc0139: CONTACT by winding
Measured on 18 Dec 2026 with seatcheck 0.1.0:
`examples/contact_by_winding.py --scroll PHerc0139 --volume 20260102150214 --voxel-um 2.399 --model new_canon --slab-um 63 --contact-um 32 --densify 2`
- about 26 min on a laptop CPU, up to 6.6 GB of memory, ~25 MB download per winding. `--densify 2` is safe here because the contact distance (13.3 vx) is large against the point spacing (~10 vx); at the default 4 vx contact use the default `--densify 4`;
- the thresholds in µm equal the defaults on a 7.91 µm volume (±8 vx slab, 4 vx contact).

Inputs: the 35 PHerc0139 winding traces (w024-w058) on volume 20260102150214 (2.399 µm) that have traces at w−1 and w+1, with their public `new_canon_autoresearch_recipe` ds8 ink predictions.

- **23500 ink blobs: 19.1 % CONTACT, 11.7 % SHARED.**
- Per winding, CONTACT has median 13.1 % and range 2.6-86.4 %.
- The four windings far above the rest are the ones ghostkit's audit finds ≥ 50 % coincident with an adjacent winding (measured on another volume, 20250728140407, from geometry alone; the audit calls w045 / w046 likely one sheet traced twice):

| winding | CONTACT of ink blobs (here) | coincident share of trace (ghostkit audit) |
|---|---|---|
| w041 | 55.7 % | 58.8 % |
| w042 | 57.4 % | 61.6 % |
| w045 | 85.3 % | 84.5 % |
| w046 | 86.4 % | 83.5 % |

- Echo at CONTACT blobs: median 56 % (range 32-81). At SEATED blobs: median 10 % (3-26). CONTACT > SEATED on 35 of 35 windings.
- Caveats: one model, one threshold, 8× downsampled predictions. A CONTACT blob may be real ink on either winding.

| winding | blobs | CONTACT % | SHARED % | echo at CONTACT % | echo at SEATED % | segment |
|---|---|---|---|---|---|---|
| w024 | 533 | 19.1 | 5.6 | 64.7 | 24.3 | 20260215000000-w024_2026021572 |
| w025 | 493 | 18.1 | 7.9 | 60.7 | 25.9 | 20250108000000-w025_2025010863 |
| w026 | 457 | 16.6 | 11.4 | 39.5 | 16.9 | 20250108000001-w026_2025010854 |
| w027 | 460 | 19.3 | 9.3 | 50.6 | 8.4 | 20250108000002-w027_2025010845 |
| w028 | 639 | 14.7 | 7.8 | 57.4 | 10.1 | 20250108000003-w028_2025010836 |
| w029 | 589 | 17.0 | 9.5 | 48.0 | 17.3 | 20250108000004-w029_2025010827 |
| w030 | 728 | 15.7 | 6.7 | 67.5 | 10.7 | 20250108000005-w030_2025010818 |
| w031 | 653 | 20.2 | 13.9 | 61.4 | 24.8 | 20260130000000-w031_2026013019 |
| w032 | 662 | 21.6 | 17.2 | 61.5 | 20.0 | 20260203000000-w032_2026020303 |
| w033 | 894 | 13.1 | 20.1 | 60.7 | 15.6 | 20260219000000-w033_2026021913 |
| w034 | 781 | 11.4 | 21.4 | 59.6 | 15.5 | 20260303000000-w034_2026030317 |
| w035 | 438 | 15.1 | 25.8 | 56.1 | 18.0 | 20260317000000-w035_2026031718 |
| w036 | 616 | 3.9 | 10.2 | 54.2 | 9.7 | 20260316000000-w036_2026031607 |
| w037 | 653 | 5.2 | 11.9 | 58.8 | 9.2 | 20260310000000-w037_2026031015 |
| w038 | 637 | 6.4 | 9.7 | 53.7 | 8.1 | 20260306000000-w038_2026030608 |
| w039 | 581 | 11.0 | 6.2 | 62.5 | 7.5 | 20260302000000-w039_2026030210 |
| w040 | 651 | 10.1 | 6.6 | 51.5 | 8.2 | 20250831000000-w040_2025083102 |
| w041 | 729 | 55.7 | 16.2 | 69.0 | 7.6 | 20260108000000-w041_2026010816 |
| w042 | 695 | 57.4 | 19.0 | 65.2 | 18.0 | 20260206000000-w042_2026020613 |
| w043 | 771 | 9.5 | 10.1 | 63.0 | 13.3 | 20260112000000-w043_2026011217 |
| w044 | 747 | 9.8 | 7.5 | 47.9 | 14.6 | 20260115000000-w044_2026011522 |
| w045 | 681 | 85.3 | 2.6 | 81.1 | 11.0 | 20260126000000-w045_2026012619 |
| w046 | 669 | 86.4 | 1.6 | 79.4 | 9.4 | 20260325000000-w046_20260325 |
| w047 | 544 | 2.6 | 3.5 | 71.4 | 8.1 | 20260206000001-w047_2026020613 |
| w048 | 408 | 7.1 | 15.7 | 37.9 | 13.0 | 20260219000001-w048_2026021912 |
| w049 | 476 | 11.1 | 8.6 | 32.1 | 3.1 | 20260318000000-w049_20260318 |
| w050 | 175 | 25.7 | 9.7 | 62.2 | 5.3 | 20260302000001-w050_2026030220 |
| w051 | 663 | 10.4 | 12.7 | 46.4 | 4.8 | 20260306000001-w051_2026030600 |
| w052 | 871 | 13.8 | 10.7 | 42.5 | 3.5 | 20260227000000-w052_2026022705 |
| w053 | 680 | 16.5 | 12.9 | 37.5 | 10.6 | 20260220000000-w053_2026022021 |
| w054 | 1066 | 12.4 | 15.0 | 53.8 | 6.2 | 20260206000002-w054_2026020617 |
| w055 | 987 | 13.1 | 14.6 | 53.5 | 8.1 | 20251226000000-w055_2025122611 |
| w056 | 919 | 9.4 | 13.6 | 47.7 | 5.7 | 20260115000001-w056_2026011514 |
| w057 | 829 | 9.3 | 11.5 | 42.9 | 11.8 | 20260127000000-w057_2026012713 |
| w058 | 1125 | 5.7 | 11.6 | 42.2 | 8.7 | 20260210000000-w058_2026021020 |
