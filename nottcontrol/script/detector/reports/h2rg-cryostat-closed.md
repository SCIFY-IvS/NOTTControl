# Cryostat window closed — 24 Sep and 22 Sep 2026

No beam at the 16 Dec pixel, and the field does not integrate. The first-row hole is present on the 22 Sep window and absent on the 24 Sep science rows.

Raw ADU after `BZERO=32768` (astropy default scaling). No channel reference. The four log days whose banner is “Msac, cryostat empty and window closed” are 22 Sep, 24 Sep, 7 Oct, and 8 Oct 2026. Cold wheel and warm shutter are NA on those rows. 24 Sep (40 K) and 22 Sep (the small window) are both in the archive, so those are the ones measured. 7 Oct and 8 Oct use the same banner; 8 Oct is a warm-up from 45 K to 95 K and was not reduced.

The files are not under `/data/bench_data` anymore. `backup_hawaii_frames.py` copies `/data/bench_data` to `/archive/bench_data`. These ramps were read from `/archive/bench_data/H2RG_ASIC/UpTheRamp/`.

## What was measured

| Folder | Local time | Log | Geometry | Reads | Reset file |
| --- | --- | --- | --- | --- | --- |
| `20260924132219` | 24 Sep 13:22 CEST | 40 K, heater 0.3 W, “with the reset frame”, after 602c 8334→8400 | 2048×2048 | 100 | yes, `NRESETS=1` |
| `20260924131321` | 24 Sep 13:13 CEST | 40 K, before that 602c change | 2048×2048 | 100 | no, `NRESETS=0` |
| `20260922142519` | 22 Sep 14:25 CEST | 29 K, heater off, “weird bright line” | 37×37, X/Y 988–1024 | 10000 (`N0001`–`N10000`) | no, header `NRESETS=0` (log Reset=1) |
| `20260924151232` | 24 Sep 15:12 CEST | 40 K, after 6000=8100, 602c=8480, 6002=8150 | 36×36, X/Y 988–1023 | 1000 | file is 99.8% zeros |

`ACQTIME` is UTC. In September 2026 Brussels was CEST (UTC+2), and the folder names match that local time. `CLOCKING=1` on all four. The 21×21 used on 16 Dec is detector X 975–995, Y 935–955, centre (985, 945). Both windows start at Y=988, so that box is outside them. The beam test is the full frame.

Frame spacing is FITS `EXPTIME` where it is filled: 1.47528 s on the full frames (log DIT 1.4 s) and 0.01672 s on the 22 Sep window (log DIT 0.02 s). The 24 Sep window has `EXPTIME=0`. The 1.4 s in that log row is the full-frame DIT, so it is not used as a window cadence. Changes on that window are quoted in ADU.

## Beam

On `20260924132219` the 21×21 median is **35714 ADU** at NDR1. The 60–100 px annulus (19333 px, active area, channel columns ±1 removed) is **35851 ADU**. Spot minus annulus is **−137 ADU** at NDR1, **−144** at NDR2, and **−143** at the last read. The spot itself moves −7 ADU then +6 ADU. A radial median from (985, 945) stays between 35530 and 35890 ADU out to 80 px, and the CDS of those rings is between −6 and +1 ADU. There is no compact excess at the beam pixel, and it does not grow.

The same difference on the earlier full frame (`20260924131321`, pedestal near 14.5 kADU) is −184, −162, and −171 ADU. Same statement at the other offset.

The frame is not flat. A static patch near (1530, 1778) is about **+2500 ADU** on a 20 px block mean and does not ramp (r≤10 px: NDR1 39765, then −325, then +16). Separately, pixels within 5 px of **(378, 290)** start low and climb: NDR1 median **11611**, NDR2 **15222**, last **36965**, which is the pedestal the rest of the array already had at NDR1 (active median 37267, then 37113, then 37117). That patch is about 10 px across. It is not the beam coordinate. On the 14.5 kADU frame the same pixels go from 0 to 14158 by the last read.

## Does NDR integrate

No, on the field. After the first read the active median of `20260924132219` changes by **+4 ADU** over the remaining 98 reads (0.033 ADU/s, r²=0.15; repeat about 3 ADU). The one-read drop into NDR2 is −154 ADU for the active median and −7 ADU in the spot. The no-reset full frame does the same at the lower pedestal: −162 ADU, then +8. The 22 Sep window median is 37225, then 37220, and stays at 37220 (a fitted drift of about −20 ADU over 10000 reads). The 24 Sep window is 18371, then 18366.5, then 18385.5 (**+19 ADU** over 998 reads).

The climbing patch at (378, 290) is the exception. It is catching up to the pedestal, not a source on top of it.

## First-row hole

**Yes on the 22 Sep window, first row only.** Detector Y=988 (array row 0) is **6661 ADU** at NDR1, **30730 ADU** below the median of rows r≥8. NDR2 is **36897** (step **+30236**). From NDR2 to the last read that row moves **−10 ADU**. Row 1 (Y=989) is already 37024 at NDR1 and steps −24. The darkest pixel in the window, 1145 ADU, is (989, 988), on that first row. Apart from row 0, NDR1 row medians span 36795–37865. The log’s “weird bright line” is not a second hole: the brightest row is Y=1010 at 37865, a few hundred ADU above the others.

**No on the 24 Sep full frame.** Y=948 is 37120 at NDR1, **+8 ADU** against the active-row bulk, then −88.5 and +3, in line with the field’s one-read drop. The first active row, Y=4, is 37204 at NDR1 and stays there (37186, then 37195). Reference rows Y=0..3 sit near **7.0 kADU** and do not jump (Y=0: 7036, step +10, then +2.5). The saved reset is an 8 kADU pedestal (active median **8440**, spot 7714, Y=948 8176), and the science rows have already left it by NDR1.

**No on the 24 Sep window.** Row 0 is 18297.5 against a bulk near 18380 (**−82 ADU**). Its NDR2−NDR1 step is **−99.5 ADU**, then +20. The whole NDR1 row-median span is 296 ADU. This window is 36 columns wide, close to the 37-column window that does show the hole, but the register state and the 18 kADU level are not the same.

## Figures

![24 Sep NDR1 and CDS](media/h2rg-cryostat-closed/fig1_sep24_full_ndr1_cds.png)

**Fig. 1.** `20260924132219`, NDR1 and last−NDR1. The orange box is the 16 Dec 21×21. The CDS colour scale is the 99th percentile of |CDS|, about ±400 ADU. The beam box is not a peak. A compact red spot near (378, 290) is the patch that climbs to the pedestal; the scale saturates it.

![24 Sep spot series](media/h2rg-cryostat-closed/fig2_sep24_full_series.png)

**Fig. 2.** Left: active median, the 21×21, and the annulus for the reset ramp, and the active median of the no-reset ramp (near 14.5 kADU). Middle: spot minus annulus, flat near −140 ADU. Right: radial median. The “last” curve is the NDR1 ring plus the median CDS of that ring; the two overlap.

![24 Sep rows](media/h2rg-cryostat-closed/fig3_sep24_full_rows.png)

**Fig. 3.** Reference rows stay near 7 kADU. Y=948 and Y=4 sit on the active median for the whole ramp.

![22 Sep window](media/h2rg-cryostat-closed/fig4_sep22_window.png)

**Fig. 4.** 22 Sep window. Row 0 is the hole: one step at NDR2, then flat for 9998 reads. Y=948 is outside this window.

![24 Sep window](media/h2rg-cryostat-closed/fig5_sep24_window.png)

**Fig. 5.** 24 Sep window at the later register setting. Row 0 tracks the other rows to about 100 ADU. The saved reset is empty (99.8% of pixels at 0) and is not a reset level.
