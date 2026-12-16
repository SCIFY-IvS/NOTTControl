# Beam versus DIT, 16 Dec 2026, centred windows

The spot ON−OFF stays at a constant level: +457 ADU at 0.01 s, +498 ADU at 0.05 s, +503 ADU at 0.17 s, +510 ADU at 0.68 s, and +721 ADU at 1.4 s. The DIT ratio from the shortest frame to the full frame is 140; the ON−OFF ratio is 1.58. An integrating pixel anchored at the 0.01 s point would be about 64 000 ADU on the full frame. ON−OFF of CDS stays within +40 to −12 ADU on the four windows. On the full frame it is −36 ADU for NDR2−NDR1 and −95 ADU for last−first; the annulus moves by −75 ADU, so the compact part of that last−first shift is about −20 ADU. Reset ON−OFF is +11 ADU or less on the windows and +84 ADU on the full frame, where the annulus is +82 ADU, so that reset difference is a pedestal. No pixels clip, every folder has a reset, CLOCKING stays 0, and no channel edge falls inside the 21×21. The logged 64×64 is a 64×32 in the FITS headers, and ON and OFF are taken in blocks.

Raw ADU after `BZERO=32768`. No channel-reference subtraction. CDS pedestal is NDR1. The spot is the median of a 21×21 centred at detector (X=985, Y=945), so X 975–995 and Y 935–955. ON−OFF is the median of that box on the mean-ON image minus the mean-OFF image.

## Measured and assumed

Measured from the FITS headers: window (`XSTART`/`XSTOP`/`YSTART`/`YSTOP`), `CLOCKING`, `AMPRESET`, `GLBRESET`, `NRESETS`, `FRMTIME`, `EXPTIME`, `BZERO`, and whether `Frame_R0001_R0001.fits` exists. `ACQTIME` is present on NDR1 and on the reset only. Wheel state is the cold-wheel column of the 16 Dec log (Open = step 40 = beam ON, Closed = beam OFF). Every row in this set is Open or Closed. The warm shutter is Open on every row, and the bias column is NA. `ACQTYPE` is not used.

`FRMTIME` is 0 on every window and 1 on both full frames. `EXPTIME` is 0. Neither card is the frame time. The time used below, and the time on the figures, is the log DIT. Drops are 0, so the spacing between reads is that DIT. The pixel-time estimate is a separate column: 32×32 is taken as 10 ms and other windows are scaled by pixel count; the full frame is the stated 1.48 s, not an area scaling. The logged 64×64 DIT is 0.05 s. The file is 64×32, whose pixel-time estimate is 0.02 s. Plotted at either time, that point stays on the constant line.

Background is the median of an annulus 60–100 px from (985, 945), with channel columns ±1 px removed, and only when that annulus contains at least 200 pixels. The 32×32 and 64×32 windows do not contain it. The 128×128 window reaches about 64 px from the centre, so its annulus is the corners only (4939 pixels). The 256×256 and the full frame contain the ring (19333 pixels). Full-frame background is further restricted to the active area [4:2044, 4:2044].

## Windows

| Log size | FITS | Verdict |
| --- | --- | --- |
| 32×32, X 969–1000, Y 929–960 | 32×32, same | matches |
| 64×64, X 953–1016, Y 913–976 | 64×32, X 953–1016, Y 929–960 | height and Y range differ; the spot is still inside |
| 128×128, X 921–1048, Y 881–1008 | same | matches |
| 256×256, log X stop 1012, Y 817–1072 | 256×256, X 857–1112, Y 817–1072 | matches the 857–1112 window; the log stop 1012 is one digit short; this is not 832–1087 |
| full frame | 2048×2048, no window cards | as expected |

Every folder: `CLOCKING=0`, `AMPRESET=0`, `GLBRESET=0`, `NRESETS=1`, 100 NDR, reset file present, fraction at 0 ADU and at 65535 ADU equal to zero on the reset, on NDR1, and on the last NDR. Channel edges at X = 896, 960, 1024, and 1088 lie outside the spot box. The nearest, X = 960, is 15 px left of X = 975. Those edges do cross the 128, 256, and full-frame windows, and they show as vertical stripes on the full-frame difference.

## Pairing

ON and OFF are blocked, not interleaved. Each size uses mean(ON) − mean(OFF). The 256×256 block is three OFF frames and two ON frames. The full frame is one ON and one OFF, so it has no repeat.

| Size | Order |
| --- | --- |
| 32×32 | 115750 ON, 115840 ON, 115928 OFF, 115941 OFF |
| 64×32 | 120046 OFF, 120058 OFF, 120148 ON, 120156 ON |
| 128×128 | 120254 ON, 120337 ON, 120408 OFF, 120431 OFF |
| 256×256 | 120702 OFF, 120823 OFF, 120935 OFF, 121227 ON, 121420 ON |
| 2048×2048 | 121540 ON, 121825 OFF |

The repeat floor is the max−min of the NDR1 spot median among frames of the same wheel. The largest is 44 ADU, between the two 128×128 OFF frames (39509 and 39553).

## Per folder, spot median

Shared cards are listed above. These are the absolute 21×21 medians, in ADU.

| Frame | Wheel | Window | Log DIT [s] | Pixel-time est. [s] | Reset | NDR1 | NDR2 | Last |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 115750 | ON | 32×32 | 0.01 | 0.010 | 9959 | 40343 | 40353 | 40322 |
| 115840 | ON | 32×32 | 0.01 | 0.010 | 9951 | 40351 | 40341 | 40366 |
| 115928 | OFF | 32×32 | 0.01 | 0.010 | 9941 | 39901 | 39897 | 39876 |
| 115941 | OFF | 32×32 | 0.01 | 0.010 | 9951 | 39905 | 39880 | 39869 |
| 120046 | OFF | 64×32 | 0.05 | 0.020 | 9775 | 39692 | 39704 | 39691 |
| 120058 | OFF | 64×32 | 0.05 | 0.020 | 9782 | 39698 | 39691 | 39709 |
| 120148 | ON | 64×32 | 0.05 | 0.020 | 9786 | 40168 | 40167 | 40162 |
| 120156 | ON | 64×32 | 0.05 | 0.020 | 9774 | 40167 | 40157 | 40154 |
| 120254 | ON | 128×128 | 0.17 | 0.160 | 9924 | 40014 | 40030 | 40035 |
| 120337 | ON | 128×128 | 0.17 | 0.160 | 9925 | 40013 | 40004 | 40008 |
| 120408 | OFF | 128×128 | 0.17 | 0.160 | 9923 | 39509 | 39551 | 39533 |
| 120431 | OFF | 128×128 | 0.17 | 0.160 | 9925 | 39553 | 39518 | 39554 |
| 120702 | OFF | 256×256 | 0.68 | 0.640 | 10142 | 39367 | 39379 | 39380 |
| 120823 | OFF | 256×256 | 0.68 | 0.640 | 10133 | 39370 | 39356 | 39378 |
| 120935 | OFF | 256×256 | 0.68 | 0.640 | 10133 | 39369 | 39369 | 39354 |
| 121227 | ON | 256×256 | 0.68 | 0.640 | 10137 | 39887 | 39875 | 39855 |
| 121420 | ON | 256×256 | 0.68 | 0.640 | 10123 | 39888 | 39884 | 39894 |
| 121540 | ON | 2048×2048 | 1.4 | 1.48 | 10863 | 38859 | 38824 | 38752 |
| 121825 | OFF | 2048×2048 | 1.4 | 1.48 | 10769 | 38130 | 38137 | 38123 |

## One row per size

ON−OFF of the difference image, 21×21 median at the spot and annulus median in the background. ADU. The repeat is ON / OFF. Clipping is none at every size.

| Size | Log DIT [s] | Est. [s] | NDR1 spot | NDR2−NDR1 spot | last−first spot | Reset spot | NDR1 bg | NDR2−NDR1 bg | last−first bg | Reset bg | Repeat ON/OFF |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 32×32 | 0.01 | 0.010 | +457 | +25 | +40 | +11 | — | — | — | — | 8 / 4 |
| 64×32 | 0.05 | 0.020 | +498 | +2 | −9 | +2 | — | — | — | — | 1 / 6 |
| 128×128 | 0.17 | 0.160 | +503 | −3 | +3 | 0 | +87 | +7 | +8 | −1 | 1 / 44 |
| 256×256 | 0.68 | 0.640 | +510 | −7 | −12 | −4 | +106 | −8 | −13 | −7 | 1 / 3 |
| 2048×2048 | 1.4 | 1.48 | +721 | −36 | −95 | +84 | +218 | −4 | −75 | +82 | — |

From 0.01 s to 0.68 s the spot moves from +457 to +510 ADU, a factor 1.12, while DIT grows by 68. The full-frame spot is +721 ADU and its annulus is +218 ADU, so the compact excess on that frame is about +500 ADU, in the same range as the windows. The 128×128 annulus (+87 ADU) sits above the 44 ADU OFF repeat; the 256×256 annulus (+106 ADU) sits above a 3 ADU OFF repeat. Both backgrounds are well below the spot.

## Figures

![NDR1 spot ON−OFF versus log DIT](media/h2rg-beam-vs-dit-20261216/fig1_ndr1_vs_dit.png)

Fig. 1. ON−OFF of NDR1 in the 21×21 versus log DIT. The dashed line is constant and the dotted line is proportional to DIT, both anchored at the 0.01 s point (+457 ADU). The error bar is the larger same-wheel repeat and is smaller than the symbol. The proportional curve is the integrating-pixel expectation.

![CDS ON−OFF versus log DIT](media/h2rg-beam-vs-dit-20261216/fig2_cds_vs_dit.png)

Fig. 2. ON−OFF of NDR2−NDR1 and of last−first in the same box. Each series has its own constant and proportional overlay, anchored at 0.01 s.

![ON−OFF images and radial profile](media/h2rg-beam-vs-dit-20261216/fig3_onoff_images_radial.png)

Fig. 3. NDR1 ON−OFF for each size, with the 21×21 and the centre marked, and the radial median about (985, 945). On the 128×128 and larger frames the excess is a compact patch that falls by about 30 px. The 32×32 and 64×32 windows are smaller than that patch, which is why they have no annulus. The full-frame floor stays near +200 ADU; the window floors fall to about +100 ADU.

![Spot and annulus versus NDR index](media/h2rg-beam-vs-dit-20261216/fig4_spot_time.png)

Fig. 4. Mean of the ON frames and of the OFF frames, spot median versus NDR index for the first 20 reads. The dashed lines are the 60–100 px annulus where it exists. Both the spot and the annulus are flat in NDR. The ON spot sits above the OFF spot by the offset in the table.

![Spot ON−OFF at five reads versus linear frame time](media/h2rg-beam-vs-dit-20261216/fig5_spot_ndr_linear.png)

Fig. 5. On a linear frame-time axis the same pairs give a 21×21 ON−OFF that stays flat from NDR1 through NDR50, and every size has 100 reads so NDR50 is that read: 457, 480, 496, 504 and 486 ADU at 0.01 s; 498.5, 498.5, 489.5, 486.5 and 508.5 ADU at 0.05 s; 503, 497, 497.5, 500.5 and 510.5 ADU at 0.17 s; 509.8, 502.3, 502.7, 476.8 and 506.2 ADU at 0.68 s; and 721, 685, 682, 659 and 653 ADU at 1.4 s.

## How to rerun

```bash
python3 nottcontrol/script/detector/msac_ramp/beam_vs_dit.py \
  --data-root /data/bench_data/H2RG_ASIC/UpTheRamp \
  --start-folder 20261216112826 \
  --log-csv dec16.csv \
  --out-dir nottcontrol/script/detector/reports/media/h2rg-beam-vs-dit-20261216
```

The script reads every folder after `20261216112826`, caches one `.npz` per folder, and writes `metrics.json` plus the four figures. `python3 -m unittest test_beam_vs_dit.py` checks the DIT parser, the pixel-time estimate, the wheel labels, and the 21×21 geometry.
