# Multi-ramp reset check — 16 Dec 2026

The 64×64 run was reset before every ramp. The two 14×32 runs were not: their saved `_R` frames sit on the NDR ceiling. Ramp 1 is not a special case in any of the four folders.

Raw ADU after `BZERO=32768`. No channel reference. A ramp is `RESET_OK` when `_R` exists, fewer than 1% of its pixels are 0 or 65535, and its median is more than 15 kADU below the NDR1 bulk. On a window the bulk is the median of rows r≥4, and `_R` is the median of the whole window. `FIRSTROW_OK` when row 0 at NDR1 is more than 2 kADU below that bulk and jumps by more than 2 kADU at NDR2. Open in the log is cold-wheel step 40. `ACQTYPE` is not used. `EXPTIME=0` on these files, so the frame time is the log DIT with drops = 0. That is measured from the log, not assumed. `Groups=1` is the MACIE group count, not the number of ramps.

`20261209102727` is no longer under `/data`. It was read from `/archive/bench_data/H2RG_ASIC/UpTheRamp/`. The three 16 Dec folders are on the live disk. Idle mode for 16 Dec is the day banner, “clock reset frame, reset per frame”; these rows have no IdleMode cell. The 9 Dec row inherits `IdleMode=ResetperFrame` and VRefMain `0x8210` from the previous line.

## Folders

| Folder | Local time | Window | CLK | AMP | GLB | NRESETS | NDR / ramp | `_R` | Wheel | DIT | Ramps disk / log |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `20261216130806` | 13:08:06 CET | 64×64, X 953–1016, Y 913–976 | 0 | 0 | 0 | 1 | 100, no gaps | every ramp | log cell `Clsoed/open`; note says closed, then open around ramp 8 | 0.05 s | 10 / not stated |
| `20261216131050` | 13:10:51 CET | 14×32, X 1010–1023, Y 948–979 | 0 | 0 | 0 | 1 | 100, ramp 9 has 87 | every ramp on disk | Open | 0.01 s | 9 / 10 |
| `20261216131153` | 13:11:54 CET | same 14×32 | 0 | 0 | 0 | 1 | 100, ramp 9 has 33 | every ramp on disk | Open (`Same`) | 0.01 s | 9 / 10 |
| `20261209102727` | 10:27:28 CET | 128×128, X 960–1087, Y 900–1027 | 0 | 0 | 0 | 1 | 100, no gaps | every ramp | Open | 0.17 s | 10 / 10 |

No NDR index is missing inside a ramp. The two 14×32 folders simply stop: ramp 10 was not written, and ramp 9 was cut at read 87 and read 33. The log asked for 100 reads and 10 ramps.

## One line per ramp

`_R`, NDR1 bulk, depth, and the row values are ADU. Depth is NDR1 bulk minus `_R`.

### `20261216130806` — 64×64, reset before every ramp

| k | `_R` | NDR1 bulk | depth | r0 NDR1 | r0 step | r1 NDR1 | flags |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 9756 | 39718 | 29962 | 14981 | 24381 | 26697 | RESET_OK FIRSTROW_OK |
| 2 | 9748 | 39704 | 29957 | 14938 | 24420 | 26612 | RESET_OK FIRSTROW_OK |
| 3 | 9756 | 39726 | 29970 | 14993 | 24373 | 26696 | RESET_OK FIRSTROW_OK |
| 4 | 9771 | 39720 | 29949 | 14984 | 24390 | 26695 | RESET_OK FIRSTROW_OK |
| 5 | 9742 | 39734 | 29992 | 15008 | 24372 | 26734 | RESET_OK FIRSTROW_OK |
| 6 | 9742 | 39726 | 29984 | 14978 | 24396 | 26698 | RESET_OK FIRSTROW_OK |
| 7 | 9734 | 39726 | 29992 | 14996 | 24372 | 26714 | RESET_OK FIRSTROW_OK |
| 8 | 9748 | 39716 | 29968 | 14981 | 24373 | 26684 | RESET_OK FIRSTROW_OK |
| 9 | 9750 | 39975 | 30225 | 14972 | 24500 | 26647 | RESET_OK FIRSTROW_OK |
| 10 | 9761 | 39971 | 30210 | 14974 | 24502 | 26686 | RESET_OK FIRSTROW_OK |

Ramp 1 matches ramps 2–8: `_R` 9756 against a later median of 9748, depth 29962 against 29984, row-0 step 24381 against 24390. Ramps 9 and 10, and the last read of ramp 8, sit about 260 ADU higher in the bulk. The log says the wheel opened around ramp 8. The reset pedestal does not move. On ramp 1, row 2 is 37236 ADU (step +2219) and row 3 is 39556 (step −14), so the dark start is rows 0 and 1, with row 2 only partly down. Clip fraction of every `_R` is 0.

### `20261216131050` — 14×32, `_R` is not a reset

| k | `_R` | NDR1 bulk | depth | r0 NDR1 | r0 step | r1 NDR1 | flags |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 40353 | 40278 | −74 | 40846 | 2 | 40810 | RESET_FAIL FIRSTROW_FAIL |
| 2 | 40352 | 40286 | −66 | 40852 | −4 | 40820 | RESET_FAIL FIRSTROW_FAIL |
| 3 | 40348 | 40280 | −69 | 40829 | 39 | 40810 | RESET_FAIL FIRSTROW_FAIL |
| 4 | 40359 | 40290 | −68 | 40857 | −2 | 40832 | RESET_FAIL FIRSTROW_FAIL |
| 5 | 40336 | 40275 | −61 | 40839 | 11 | 40808 | RESET_FAIL FIRSTROW_FAIL |
| 6 | 40344 | 40282 | −63 | 40854 | −4 | 40825 | RESET_FAIL FIRSTROW_FAIL |
| 7 | 40353 | 40276 | −77 | 40841 | 14 | 40810 | RESET_FAIL FIRSTROW_FAIL |
| 8 | 40350 | 40274 | −75 | 40840 | 16 | 40819 | RESET_FAIL FIRSTROW_FAIL |
| 9 | 40352 | 40274 | −78 | 40846 | 18 | 40818 | RESET_FAIL FIRSTROW_FAIL SHORT |

### `20261216131153` — same 14×32

| k | `_R` | NDR1 bulk | depth | r0 NDR1 | r0 step | r1 NDR1 | flags |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 40352 | 40270 | −81 | 40839 | 12 | 40820 | RESET_FAIL FIRSTROW_FAIL |
| 2 | 40370 | 40262 | −108 | 40838 | 8 | 40812 | RESET_FAIL FIRSTROW_FAIL |
| 3 | 40342 | 40282 | −60 | 40856 | −8 | 40834 | RESET_FAIL FIRSTROW_FAIL |
| 4 | 40349 | 40256 | −92 | 40826 | 33 | 40803 | RESET_FAIL FIRSTROW_FAIL |
| 5 | 40350 | 40276 | −74 | 40844 | 8 | 40814 | RESET_FAIL FIRSTROW_FAIL |
| 6 | 40339 | 40285 | −54 | 40856 | −8 | 40825 | RESET_FAIL FIRSTROW_FAIL |
| 7 | 40351 | 40268 | −82 | 40849 | 12 | 40816 | RESET_FAIL FIRSTROW_FAIL |
| 8 | 40344 | 40272 | −72 | 40836 | 10 | 40814 | RESET_FAIL FIRSTROW_FAIL |
| 9 | 40336 | 40287 | −49 | 40854 | −10 | 40825 | RESET_FAIL FIRSTROW_FAIL SHORT |

Ramp 1 is the same as ramps 2–9. Rows 0–2 are about 40.8 kADU, a few hundred ADU above the bulk, and they do not jump. The window can record a reset-level image: one NDR in several ramps is near **10.2 kADU on every row**, with the neighbouring reads still at 40.3 kADU (`131050` ramps 2–8; `131153` ramps 1, 3, 4, 6, 7, 8, and a second one at the last read of ramp 4). The saved `_R` of those same ramps stays at 40.3 kADU. The 10.2 kADU reads are single frames, not the pre-ramp reset file.

### `20261209102727` — 128×128, reset before every ramp, no first-row step

| k | `_R` | NDR1 bulk | depth | r0 NDR1 | r0 step | r1 NDR1 | flags |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 13154 | 45653 | 32499 | 45740 | −94 | 45694 | RESET_OK FIRSTROW_FAIL |
| 2 | 12950 | 45596 | 32646 | 45700 | −76 | 45655 | RESET_OK FIRSTROW_FAIL |
| 3 | 13000 | 45595 | 32595 | 45671 | −106 | 45622 | RESET_OK FIRSTROW_FAIL |
| 4 | 12977 | 45592 | 32615 | 45636 | −34 | 45604 | RESET_OK FIRSTROW_FAIL |
| 5 | 12980 | 45610 | 32630 | 45700 | −74 | 45655 | RESET_OK FIRSTROW_FAIL |
| 6 | 13009 | 45614 | 32605 | 45694 | −115 | 45646 | RESET_OK FIRSTROW_FAIL |
| 7 | 12939 | 45568 | 32629 | 45622 | −47 | 45576 | RESET_OK FIRSTROW_FAIL |
| 8 | 12993 | 45610 | 32617 | 45705 | −88 | 45664 | RESET_OK FIRSTROW_FAIL |
| 9 | 12983 | 45606 | 32624 | 45696 | −104 | 45648 | RESET_OK FIRSTROW_FAIL |
| 10 | 12993 | 45594 | 32601 | 45632 | −50 | 45602 | RESET_OK FIRSTROW_FAIL |

Ramp 1 `_R` is 13154 against a later median of 12983, 171 ADU higher, and the depth is 32499 against 32617. Same reset. Row 0 is already on the 45.6 kADU ceiling.

## Figures

![Level versus ramp](media/h2rg-multiramp-reset-20261216/fig1_level_vs_ramp.png)

**Fig. 1.** `_R`, NDR1 bulk, and the last NDR. The 64×64 and the 9 Dec window keep `_R` near 10 kADU and 13 kADU. The 14×32 `_R` lies on the NDR traces. The dip to ~10 kADU in `131153` is the last read of ramp 4, one of the isolated frames above, not the `_R` file.

![First rows versus ramp](media/h2rg-multiramp-reset-20261216/fig2_first_rows_vs_ramp.png)

**Fig. 2.** NDR1 of rows 0–3 and the bulk. Only the 64×64 has row 0 and row 1 below the ceiling, on every ramp including ramp 1.

![First ten reads, concatenated](media/h2rg-multiramp-reset-20261216/fig3_concat_first10.png)

**Fig. 3.** The first 10 NDR of each ramp, bulk and row 0. Each 64×64 ramp starts low on row 0 and is up by NDR2. The other three folders are flat across those ten reads.
