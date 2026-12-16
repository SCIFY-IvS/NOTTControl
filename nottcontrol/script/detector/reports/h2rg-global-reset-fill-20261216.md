# Global-reset fill, 16 Dec 2026

NDR1 does not start full. After the global reset the first active row is still at the reset pedestal, and the row stays there until about Y=150. It then reaches 90% of the NDR2 ceiling at Y=303 on the 32-column window (117 ms after Y=4) and at Y=325 on the 16-column window (75 ms). Both wheels are Closed. There is no Open run, no LN2 cup, no full-frame global reset, and no rolling-reset copy of this window. The 90% point is nearly the same row in both windows, so the time follows the row clock rather than one shared physical time.

Raw ADU after BZERO=32768. No channel reference. Two folders on the live tree, both `GLBRESET=1`, `AMPRESET=0`, `NRESETS=1`, `CLOCKING=0`. No other 16 Dec folder has `GLBRESET=1`, and none is a full frame. The log asked for 100 reads; the disk has N0001–N0010 plus `Frame_R0001_R0001.fits`, contiguous, so the last frame below is NDR10. Frame time is the log DIT: 0.40 s and 0.24 s are within a factor of two of `pixels × 10 µs` (0.328 s and 0.164 s). Row time is that DIT divided by 1024 rows. Times below are measured from detector Y=4. The four reference rows add at most 1.6 ms and 0.9 ms, and that offset was not fitted separately.

The second window is 16 columns in the FITS header, X 1096–1111, not the 18 columns in the request and not the log note X(1111, 1127). The FITS window is the one reduced. There is no 18-column global-reset frame, so the 32:18 row-time check is a 32:16 check. Log DIT gives a row-time ratio of 1.67. The column ratio is 2.0, which is also the ratio of the 10 µs estimates.

## Folders

| Folder | Local | Window | Wheel | DIT | Row time | NDR on disk | Reset level | NDR2 ceiling |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20261216131427 | 13:14:27 CET | 32×1024, X 1096–1127, Y 0–1023 | Closed | 0.40 s, log | 391 µs | 10 of 100 | 18984 | 39682 |
| 20261216131605 | 13:16:05 CET | 16×1024, X 1096–1111, Y 0–1023 | Closed | 0.24 s, log | 234 µs | 10 of 100 | 18682 | 39894 |

Reset level is the median of the `_R` row medians on Y≥4. The ceiling is the median of the NDR2 row medians on Y≥4. Both are measured. The reset pedestal here is about 19 kADU. It is not the 9–13 kADU pedestal of the rolling-reset frames from the same afternoon. `VRefMain` is not in these log rows.

Reference rows, median over the window columns. Y=0 of NDR1 sits 1.7–1.9 kADU below Y=1–3, which is the window-start step on the reference border. Y=1–3 are close to each other. NDR2 keeps Y=0–3 near 18–19 kADU while Y=4 has already moved.

| Folder | `_R` Y=0–3 | NDR1 Y=0 | NDR1 Y=1–3 | NDR1 Y=4 | NDR2 Y=4 |
| --- | --- | --- | --- | --- | --- |
| 131427 | 22012 | 17268 | 18954, 19110, 19097 | 19567 | 24162 |
| 131605 | 21451 | 17430 | 19090, 19370, 19074 | 19558 | 23160 |

NDR2 at Y=4 is still far from the ceiling after one extra frame (0.40 s and 0.24 s). Row number on NDR1 is therefore not only time since a single reset: the same early rows stay low on the next read. The fill curve below is still the NDR1 row profile, timed by the row clock.

## Fill

Fill fraction is `(NDR1 row − reset level) / (ceiling − reset level)` on Y≥4. The time of a row is `(Y − 4) × row time`. The measured time to 90% is the first active row whose fraction reaches 0.9. The first active row itself is at fraction 0.03, so this is not an upper limit of one row time.

| Folder | f = 0.1 | f = 0.5 | f = 0.9 | 90% row | 90% time |
| --- | --- | --- | --- | --- | --- |
| 32 col | Y=138 | Y=271 | Y=303 | 303 | 117 ms |
| 16 col | Y=137 | Y=294 | Y=325 | 325 | 75 ms |

The two 90% rows differ by 22 rows. A fill that took the same physical time would put the faster 16-column 90% point near Y=502, because that window’s row is 1.67 times shorter. It does not. The time ratio of the two 90% points is 1.55, close to the row-time ratio.

Model A is a delayed straight line: fraction 0 until t1, then a linear rise to 1 at t2. Model B is `1 − exp(−(t − t0)/τ)` with t0 free. Both are fit on Y≥4, with the fraction clipped to 0–1.5 only inside the fit. Piecewise fits better on both windows. τ is the e-folding of the rising part after the delay. It is not the time to 90%.

| Folder | Piecewise t1 | t2 | Fit 90% | Slope | Piecewise rms | τ | Exp. rms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 32 col | 72 ms | 126 ms | 121 ms | 380 ADU/ms | 0.052 | 15 ms | 0.065 |
| 16 col | 55 ms | 81 ms | 78 ms | 809 ADU/ms | 0.054 | 8.2 ms | 0.065 |

The 10% trimmed mean of each row, after dropping pixels at 0 and 65535, stays within 200 ADU of the median on the pedestal and within 1.3 kADU on the rising rows. No row used for these medians is clipped.

The slope is an estimate of the initial rise, not a measured photocurrent. Node gain 62 kADU/V (the 11 Dec reference-pixel VReset slope) and C_node = 40 fF give about 4.0 e−/ADU. Over C = 30–50 fF the 32-column slope is 1.1–1.9×10^6 e−/s/pixel, and the 16-column slope is 2.4–4.1×10^6 e−/s/pixel. The 16-column number is steeper because the same rise in row number is assigned less time. The 16 Dec log has no DSub current, so there is nothing to compare with 4.19×10^6 pixels.

## Figures

![NDR1, NDR2 and the reset versus row and versus time](media/h2rg-global-reset-fill-20261216/fig1_profiles.png)

The left column is the first 100 rows: still on the reset pedestal, with Y=0 low. The right column is every active row against time after Y=4. The rise sits near 70–120 ms, which is why the first 100 rows alone do not show it.

![Fill fraction and the piecewise fit](media/h2rg-global-reset-fill-20261216/fig2_fill_fraction.png)

Both runs are Closed, so the colour does not separate a wheel state. The solid line is 32 columns and the dashed line is 16. The red curves are the piecewise fits.

![NDR1, first 64 rows, both closed](media/h2rg-global-reset-fill-20261216/fig3_ndr1_first64.png)

There is no Open global-reset frame. Both panels are Closed and share one stretch. The first rows are the low pedestal; the beam is not in this window.

![Time to 90% and the exponential time constant](media/h2rg-global-reset-fill-20261216/fig4_time_and_tau.png)

The left bars are the measured times to 90%. The right bars are τ from the delayed exponential, which is the rise after the delay and is much shorter than the time to 90%.
