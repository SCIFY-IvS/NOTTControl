# H2RG first rows — 16 Dec 2026

**Units:** ADU. Raw frames after `BZERO=32768`. No channel-reference correction.  
**Shutter:** Dec 16 lab log. `ACQTYPE` is unused.  
**Windows:** array row 0 is detector `YSTART`. All three windows start at Y=948.  
**Script:** `nottcontrol/script/detector/msac_ramp/firstrows_20261216.py`

On the 18×32, Y=948 is **18070 ADU** Open and **17490 ADU** Closed on NDR1, and both jump by about **+23 kADU** at NDR2 onto the ~40 kADU ceiling. Y=949 is partway up; Y=950 is already there. Open and Closed match, so this hole is not light.  
The same NDR1-only hole is in the 32×32 normal windows, which did save a reset. That reset is flat at **~10 kADU**. The 14×32 enhanced windows, also starting at Y=948, sit on the ceiling from the first row.  
The closed blob (X 1010–1022, Y 955–977) is a separate effect: only the 18×32 Closed NDR1 is low there, by about **1200 ADU**, and that deficit is gone at NDR2.  
Frame time is not in the FITS. Using the log DIT of 0.01 s, the 18×32 NDR1 levels reach ~40 kADU by about **1 ms** after the assumed reset. NDR2, one frame later, is already there.

## Interpretation

**Row 948 is the same with the shutter open or closed.** On the 18×32 use pair the NDR1 values are 18070 and 17490 ADU, and the NDR2−NDR1 jumps are +22574 and +22870 ADU. Open−Closed at that row is **+580 ADU**, a few hundred against a 23 kADU hole that is in both. The settle ramps repeat the use ramps. This is a timing or reset artefact, not a light signal.

**It is not confined to the 18×32 enhanced ramps that have no reset file.** The 32×32 normal windows (`CLOCKING=0`, `_R` saved, X 1008–1039) show a deeper hole: Y=948 is ~14 kADU, Y=949 ~26 kADU, and Y=950 is still ~37 kADU, with the body (Y=951–979) already at ~40 kADU. Their reset frames are **flat**, ~10 kADU from Y=948 through the body, so the hole is not the reset level. The 14×32 enhanced windows (`CLOCKING=1`, no `_R`, X 1010–1023) do not show it: Y=948 is 40515 Closed and 40792 Open, and the NDR2−NDR1 jump is tens of ADU. `CLOCKING=1` and a missing reset file are not what selects the effect. It is the first rows of the 18×32 and the 32×32, and it is over by NDR2.

**The closed blob is the part that depends on the shutter.** Inside X 1010–1022, Y 955–977, the 18×32 Closed NDR1 is **1192 ADU** below the rows outside that Y range, and the box jumps **+1081 ADU** at NDR2. The 18×32 Open deficit is +234 ADU with a jump of −17 ADU. Neither the 32×32 Closed nor the 14×32 Closed has this dip. On the use-ramp difference, rows near Y=960–968 are **+1100 to +1800 ADU** on NDR1 and **~+150 ADU** on NDR2. Row 948 is not that feature.

**Fill toward the ceiling, under an assumed clock.** `NRESETS=1` and the log Reset column is 1, so one reset, then the reads. Take row k = 1, 2, 3 for Y=948, 949, 950, and a row time of DIT/32. On the 18×32 Open use ramp the NDR1 levels are 18070, 33218 and 40358 ADU at 0.31, 0.63 and 0.94 ms, against an NDR2 level of ~40.6 kADU at ~10 ms. That is a rise onto the ceiling within the first millisecond, and it is the same shape when Closed. The 32×32 is the same story read against its flat ~10 kADU reset, but it has not finished by Y=950. The 14×32 is already on the ceiling at the assumed time of the first row, so this clock does not describe that window. The times are assumed. See below.

## Timing

| Card | Where it appears | Value |
|------|------------------|-------|
| `FRMTIME` | NDR1 | **0** |
| `EXPTIME` | NDR1 | **0** |
| `ACQTIME` | NDR1 only. NDR2 and the last NDR do not have it. | Folder time, to the second |
| `ACQTIME` on `_R` | 32×32 only | Same second as that folder’s NDR1 |
| `NRESETS` | NDR1 | **1** |
| `CLOCKING` | NDR1 | **1** on 18×32 and 14×32, **0** on 32×32 |
| Log DIT | Dec 16 sheet, these rows | **0.01 s** |

NDR2 and later files carry `BZERO` and the image size only. No window cards, no time cards. The gap from the reset to NDR1, and from NDR1 to NDR2, is not measured.

**Assumed, and flagged as assumed:** frame time = log DIT = 0.01 s. Row time = frame time / 32 = **312.5 µs**. Row k is read k row-times after the single reset, with k = 1 on Y=948. NDR2 of that row is one frame later. Fig. C draws NDR index, and a top axis in that assumed time.

## 1. NDR1, NDR2, and the jump

Body is the median of Y=951–979. Δ is NDR2 − NDR1. The 14×32 folders stop at 188 and 178 reads; the others have 200.

| Folder | Cold | 948 NDR1 | 948 NDR2 | Δ | 949 NDR1 | 949 NDR2 | Δ | 950 NDR1 | 950 NDR2 | Δ | Body NDR1 | Body NDR2 | Δ |
|--------|------|----------|----------|---|----------|----------|---|----------|----------|---|-----------|-----------|---|
| `111508` | Open | 18096 | 40626 | **+22530** | 33282 | 40924 | **+7642** | 40359 | 40594 | +234 | 40122 | 40096 | −26 |
| `111529` | Open | 18070 | 40644 | **+22574** | 33218 | 40928 | **+7710** | 40358 | 40588 | +229 | 40119 | 40092 | −27 |
| `111605` | Closed | 17508 | 40349 | **+22841** | 32746 | 40516 | **+7771** | 40026 | 40335 | +308 | 39362 | 39921 | **+559** |
| `111619` | Closed | 17490 | 40361 | **+22870** | 32712 | 40530 | **+7818** | 40018 | 40345 | +326 | 39352 | 39924 | **+572** |
| `102323` | Open | 13656 | 39479 | **+25822** | 25716 | 40327 | **+14612** | 36584 | 40274 | **+3690** | 39650 | 39660 | +10 |
| `102604` | Closed | 13805 | 39401 | **+25596** | 25948 | 40080 | **+14133** | 36738 | 40082 | **+3343** | 39570 | 39530 | −40 |
| `112553` | Closed | 40515 | 40540 | +25 | 40347 | 40392 | +44 | 40366 | 40408 | +42 | 40042 | 40072 | +31 |
| `112826` | Open | 40792 | 40770 | −23 | 40778 | 40768 | −10 | 40664 | 40648 | −16 | 40226 | 40212 | −15 |

NDR3 matches NDR2 on Y=948 (18×32 Open use 40639 vs 40644; Closed use 40326 vs 40361). The jump is over at the second read.

## 2. Closed-state box, X 1010–1022, Y 955–977

Deficit = NDR1 median of the rows **outside** Y=955–977, minus the NDR1 median inside the box. Positive means the box is fainter. The box is 13×23 pixels and sits inside every window here. Jump is the NDR2 median minus the NDR1 median inside the box.

| Folder | Cold | NDR1 inside | NDR1 outside | Deficit | Jump |
|--------|------|-------------|--------------|---------|------|
| `111508` | Open | 39753 | 40000 | +248 | −16 |
| `111529` | Open | 39756 | 39990 | +234 | −17 |
| `111605` | Closed | 38528 | 39706 | **+1178** | **+1047** |
| `111619` | Closed | 38500 | 39692 | **+1192** | **+1081** |
| `102323` | Open | 39649 | 39407 | −242 | +12 |
| `102604` | Closed | 39565 | 39296 | −270 | −57 |
| `112553` | Closed | 40009 | 40237 | +228 | +13 |
| `112826` | Open | 40190 | 40490 | +300 | −12 |

## 3. Level against the assumed time since reset

k = 1, 2, 3 for Y=948, 949, 950. t = k × 312.5 µs on NDR1, and t = 10 ms + k × 312.5 µs on NDR2. **Assumed.**

| Window | Y | k | t NDR1 | NDR1 Open | NDR1 Closed | NDR2 Open | NDR2 Closed |
|--------|---|---|--------|-----------|-------------|-----------|-------------|
| 18×32 use | 948 | 1 | 0.31 ms | 18070 | 17490 | 40644 | 40361 |
| 18×32 use | 949 | 2 | 0.63 ms | 33218 | 32712 | 40928 | 40530 |
| 18×32 use | 950 | 3 | 0.94 ms | 40358 | 40018 | 40588 | 40345 |
| 32×32 | 948 | 1 | 0.31 ms | 13656 | 13805 | 39479 | 39401 |
| 32×32 | 949 | 2 | 0.63 ms | 25716 | 25948 | 40327 | 40080 |
| 32×32 | 950 | 3 | 0.94 ms | 36584 | 36738 | 40274 | 40082 |
| 14×32 | 948 | 1 | 0.31 ms | 40792 | 40515 | 40770 | 40540 |
| 14×32 | 949 | 2 | 0.63 ms | 40778 | 40347 | 40768 | 40392 |
| 14×32 | 950 | 3 | 0.94 ms | 40664 | 40366 | 40648 | 40408 |

The 32×32 reset, read with the same row index, is not on this curve. It is flat and lower:

| Folder | Cold | `_R` Y=948 | Y=949 | Y=950 | Y=951–979 |
|--------|------|------------|-------|-------|-----------|
| `102323` | Open | 9975 | 10360 | 10160 | 9657 |
| `102604` | Closed | 9994 | 10375 | 10178 | 9676 |

## Figures

![Row profiles](media/h2rg-firstrows-20261216/figA_row_profiles.png)

**Fig. A.** 18×32. Median over X of each row. NDR2, NDR3 and the last read lie on the ~40 kADU line. NDR1 does not, until about Y=950. The Closed NDR1 stays a little low through the middle of the window.

![NDR1 with controls](media/h2rg-firstrows-20261216/figB_ndr1_with_controls.png)

**Fig. B.** NDR1 only. Blue is the 18×32, orange the 32×32, green the 14×32. Solid is Open, dashed is Closed. The low first rows are blue and orange. Green is on the ceiling from Y=948.

![Time series](media/h2rg-firstrows-20261216/figC_row_time.png)

**Fig. C.** Use ramps `111529` and `111619`. The top axis is (N−1) × 0.01 s from the log. Y=948 and Y=949 step up between NDR1 and NDR2 and then stay. Y=955 and the window median do not take that step. After NDR2 the Closed window median sits with the others; the NDR1 median is lower because of the blob.

![First six rows](media/h2rg-firstrows-20261216/figD_first6_images.png)

**Fig. D.** Y=948 at the top, six rows. The difference scale runs to 30000 ADU, so the ~23 kADU jump on Y=948 is inside the scale. Open and Closed look the same. The left edge of Y=948 moves less because those pixels were already bright on NDR1.

![Open minus Closed](media/h2rg-firstrows-20261216/figE_open_closed_rows.png)

**Fig. E.** `111529` − `111619`. Y=948 is **+580 ADU** on NDR1. The large NDR1 difference is Y≈955–975, the closed blob, and it collapses at NDR2.

---
*Sources: FITS on `labo@nott-server:/data/bench_data/H2RG_ASIC/UpTheRamp/` for the eight folders named above. Shutter and DIT from the Dec 16 lab log. Metrics: `media/h2rg-firstrows-20261216/metrics.json`.*
