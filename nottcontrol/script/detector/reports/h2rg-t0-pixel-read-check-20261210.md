# H2RG t0 pixel-read check — 10 Dec 2026

**Instrument:** NOTT (KU Leuven)  
**Detector:** Teledyne H2RG 2048×2048 HgCdTe, 5 µm cutoff, SN47, SIDECAR ASIC (MSAC / MACIE)  
**Report date:** 10 Dec 2026  
**Data:** existing UTR only (7–9 Dec on `nott-server`; 23–24 Nov on the T7 archive). No new acquisitions.  
**Units:** **ADU** only. Raw frames after `BZERO=32768`. **No** channel-reference correction.  
**Script:** `nottcontrol/script/detector/msac_ramp/t0_pixel_read_check.py`

**Question:** NDR samples never integrate the beam; destructive `_R` follows VReset and can show it. Are NDR reads not addressing photodiodes (**H1**), are the diodes clamped after reset release (**H2**), or is the detector healthy (**H0**)?

## Executive summary

**(a)** On full-frame sessions with a non-empty `_R`, HP(NDR1) vs HP(`_R`) has Pearson **0.22–0.28**, Spearman **0.73–0.76**, and hot-pixel Jaccard **~0.11 vs chance 5×10⁻⁴ (~200×)**. NDR1 vs NDR2 is **r = 0.992**. The 50-pixel shift control falls to **~0.12**. Window 0x8210: Pearson **0.60** (enhanced **0.10**), Spearman **~0.89**; Jaccard is uninformative (k = 16).  
**(b)** NDR1 **does** distinguish the 4-px ref border from active: medians **~200–600 ADU vs ~29 kADU**. CDS (last−first) is more negative on active (**−260 to −360 ADU**) than on ref (**~0 to −40**).  
**(d)** Active NDR1 vs DSub (VReset fixed 0.250 V): **−3053 ± 596 ADU/V** (ON) and **−3271 ± 15 ADU/V** (OFF). `_R` vs bias has **only one valid point** — `_R` is empty after DSub leaves 0.50 V, so there is no 3-point `_R` slope. The 3-point VReset slopes are **confounded** (0.1875 V and 0.125 V were taken after `_R` had already died).  
**Clipping:** NDR is never CLIPPED. `_R` is **EMPTY** (~99 % zeros) after DSub > 0.50 V, on 8–9 Dec window until VRefMain 0x8210, and on 9 Dec morning. Valid 7–8 Dec `_R` is **FLOOR_CLIP** (~17 % at ADC 0, median **430–760 ADU**). 0x8210 `_R` is not clipped.  
**Hypothesis:** **H2 favored, H0 rejected, H1 incomplete.** NDR addresses pixels (hot-pixel overlap ≫ chance; ref ≠ active) but does not integrate. Active NDR sits at a DSub-dependent floor. The 23 Nov rising UTR is the H0-like control (Pearson **0.69**, Jaccard **0.093**, shift **~0**).

## 1. Method

- Frames: `Frame_R000k_M0001_N####.fits` (NDR) and `Frame_R000k_R####.fits` (`_R`). Ramp 1 used for (a)(b)(d); census includes every ramp.  
- Physical ADU from astropy (`memmap=False`). Mask **0** and **65535**. Full-frame ref border = 4 px every side; active = `[4:2044, 4:2044]`. 32 channels × 64 columns. Window 128×128 has **no** ref border.  
- CLIPPED: **>1 %** of pixels at 0 or 65535. EMPTY (for (a)/(d)): median **< 10 ADU** or **>50 %** zeros. Valid 7–8 Dec `_R` is CLIPPED by the 1 % rule (ADC floor) but is **not** empty.  
- High-pass: 7×7 median filter, then per-row median in each 64-col stripe. Pearson / Spearman on unmasked HP pixels. Hot pixels = top **0.1 %** of HP values; Jaccard vs chance **k/N**. Shift control: roll `_R` by 50 px in x.  
- Bias hex as given: 10-bit, **1.953 mV/LSB**. DSub 0x8100/8130/8160 = 0.500/0.594/0.688 V. VReset 0x8080/8060/8040 = 0.250/0.1875/0.125 V.  
- 24 Nov session: **`20261124141701`** (next full-frame science UTR after `141117`; `141353` is reset-only).

## 2. Census (ramp 1)

CLIPPED = frac0 or frac65535 **> 0.01**. Full CSV: `media/h2rg-t0-pixel-read-check-20261210/census.csv` (459 rows).

| Session | NDR1 med | NDR1 %0 | last med | `_R` med | `_R` %0 | `_R` flag | beam 21×21 %0 |
|---------|----------|---------|----------|----------|---------|-----------|----------------|
| 134040 ON 0.50/0.250 | 29393 | 0.25 | 28829 | **512** | 17.0 | FLOOR_CLIP | 4.1 |
| 135938 OFF | 29436 | 0.29 | 28918 | **433** | 20.9 | FLOOR_CLIP | 42 |
| 140553 ON DSub 0.594 | 29205 | 0.78 | 28647 | **0** | 99.8 | EMPTY | 99.8 |
| 140845 OFF | 29127 | 0.78 | 28574 | **0** | 99.8 | EMPTY | 99.8 |
| 141220 ON DSub 0.688 | 28820 | 0.80 | 28220 | **0** | 99.9 | EMPTY | 99.8 |
| 141521 OFF | 28822 | 0.80 | 28201 | **0** | 99.9 | EMPTY | 99.8 |
| 141928 ON VR 0.1875 | 29667 | 0.78 | 29067 | **0** | 98.6 | EMPTY | 98.2 |
| 142403 OFF | 29663 | 0.78 | 29087 | **0** | 98.6 | EMPTY | 99.8 |
| 142755 ON VR 0.125 | 29688 | 0.79 | 29014 | **0** | 99.8 | EMPTY | 99.8 |
| 143049 OFF | 29772 | 0.79 | 29121 | **0** | 99.8 | EMPTY | 99.8 |
| 143202 ON 8 Dec row rst | 30167 | 0.05 | 29642 | **760** | 16.6 | FLOOR_CLIP | 0.5 |
| 143458 OFF | 30120 | 0.08 | 29590 | **714** | 18.1 | FLOOR_CLIP | 9.5 |
| 143746 ON frame rst | 30063 | 0.08 | 29554 | **757** | 16.8 | FLOOR_CLIP | 0.7 |
| 144035 OFF | 30059 | 0.09 | 29534 | **715** | 19.7 | FLOOR_CLIP | 11.6 |
| 144420 ON DSub 0.60 | 29770 | 0.78 | 29193 | **0** | 99.8 | EMPTY | 99.8 |
| 144754 OFF | 29752 | 0.78 | 29158 | **0** | 99.8 | EMPTY | 99.8 |
| 145033 ON global rst | 30343 | 0.00 | 29189 | **3123** | 1.12 | FLOOR_CLIP | 0 |
| 145316 OFF | 30388 | 0.00 | 29226 | **3127** | 1.12 | FLOOR_CLIP | 0 |
| 165743 / 165953 WinMode | 26858 / 26574 | 0 | ~same | **0** | 99.8 | EMPTY | — |
| 9 Dec morning window (×11) | ~26.3–27.3 k | 0 | ~same | **0** | 62–100 | EMPTY | — |
| 102501+ 0x8210 window | ~45.6–45.8 k | 0 | ~same | **13.1–16.4 k** | 0 | ok | — |
| 093201 23 Nov | 37462 | 0 | 36957 | **7560** | 0 | ok | 0 |
| 141701 24 Nov | 29429 | 0.38 | 28927 | **291** | 29.3 | FLOOR_CLIP | 2.9 |

No NDR plane is CLIPPED. frac65535 is **≤ 0.01 %** everywhere. Empty `_R` is a failed reset image, not a saturated one.

## 3. (a) Pixel-scale correlation — HP(NDR1) vs HP(`_R`)

Only **non-empty** `_R`. High-pass as in §1. Chance Jaccard ≈ **k / (2N)** with k = 0.1 % of unmasked pixels.

| Session | Pearson | Spearman | Jaccard | chance | overlap / k | NDR1 vs NDR2 | shift 50 px | NDR1 ON↔OFF | `_R` ON↔OFF |
|---------|---------|----------|---------|--------|-------------|--------------|-------------|-------------|-------------|
| 134040 | **0.241** | 0.740 | **0.109** | 0.00050 | 680/3458 | 0.992 | 0.115 | 1.000 | 0.999 |
| 135938 | 0.223 | 0.730 | 0.114 | 0.00050 | 677/3298 | 0.992 | 0.103 | 1.000 | 0.999 |
| 143202 | 0.278 | 0.758 | 0.105 | 0.00050 | 661/3480 | 0.992 | 0.127 | 1.000 | 0.999 |
| 143746 | 0.277 | 0.757 | 0.105 | 0.00050 | 662/3471 | 0.992 | 0.129 | 1.000 | 0.999 |
| 145033 global | **0.526** | 0.729 | 0.109 | 0.00050 | 807/4123 | 0.931 | 0.263 | 0.999 | 1.000 |
| 102501 Win 0x8210 | **0.595** | 0.889 | 0.000 | 0.00049 | 0/16 | **1.000** | 0.380 | 1.000 | 1.000 |
| 103844 enhanced | **0.098** | 0.808 | 0.000 | 0.00049 | 0/16 | **1.000** | 0.269 | 1.000 | 0.997 |
| 111933 Normal | 0.601 | 0.897 | 0.000 | 0.00049 | 0/16 | 1.000 | 0.386 | — | — |
| **093201 23 Nov** | **0.694** | 0.725 | **0.093** | 0.00050 | 708/4162 | 0.993 | **−0.001** | — | — |
| 141701 24 Nov | 0.192 | 0.708 | 0.129 | 0.00050 | 675/2950 | 0.993 | 0.083 | — | — |

![Pearson](media/h2rg-t0-pixel-read-check-20261210/fig01_pearson.png)

**Fig. 1.** Pearson r of high-pass NDR1 vs `_R`, vs NDR2, and vs `_R` shifted 50 px.

![Jaccard](media/h2rg-t0-pixel-read-check-20261210/fig02_jaccard.png)

**Fig. 2.** Hot-pixel Jaccard vs chance. Full-frame valid `_R` is **~200× chance**. Window k = 16 is noise.

![Crops 134040](media/h2rg-t0-pixel-read-check-20261210/fig03_crop_134040.png)

**Fig. 3.** 64×64 HP crops, `134040` (valid `_R`, beam ON). Array centre and (1004, 948). Some shared salt; not a copy.

![Crops 143746](media/h2rg-t0-pixel-read-check-20261210/fig04_crop_143746.png)

**Fig. 4.** Same for `143746` (8 Dec, Idle = Do nothing, DSub 0.50 V).

![Crops 102501](media/h2rg-t0-pixel-read-check-20261210/fig05_crop_102501.png)

**Fig. 5.** Window 0x8210 Closed. HP is channel/row hash; Pearson 0.60 is that hash, not hot pixels (Jaccard 0).

If NDR1 read the same photodiodes as `_R`, hot pixels should match ≫ chance **and** Pearson should be high after high-pass. Full-frame Dec data does the first (Jaccard ~0.11) but not the second (Pearson 0.24). NDR1 is almost a copy of NDR2 (r = 0.992) and of the other wheel (r = 1.000) — **stable FPN, no photocurrent**. That is **not** pure H1 (no addressing): outliers line up with `_R`. It is **not** H0: the linear pixel match is weak and NDR does not ramp.

## 4. (b) Ref border vs active (full frame)

| Session | NDR1 ref | NDR1 act | NDR1 ref rstd | `_R` ref | `_R` act | CDS ref | CDS act |
|---------|----------|----------|---------------|----------|----------|---------|---------|
| 134040 | **278** | **29409** | 85–451 | 246 | 514 | −39 | **−360** |
| 135938 | 197 | 29452 | — | 135 | 435 | 0 | −299 |
| 143746 | 612 | 30079 | — | ~435 | 759 | +9 | −259 |
| 145033 | 7094 | 30359 | — | ~3.1 k | ~3.1 k | −67 | **−964** |
| 093201 | **8020** | **37471** | ~500 | **8099** | **7557** | +34 | −513 |
| 141701 | 99 | 29445 | — | ~67 | 293 | 0 | −270 |

Ref = mean of top/bottom/left/right strip medians. rstd = 1.4826 × MAD.

**Working-read test:** “If NDR1 ref ≈ active with the same texture, the read is not distinguishing pixels.” **Not observed.** NDR1 ref is **~50–100× fainter** than active. The analog chain **does** separate border from photodiode columns.

On 23 Nov, NDR1 **ref ≈ `_R` ref** (~8.0 kADU) while NDR1 **active ≫ `_R` active** (37.5 vs 7.6 kADU). Ref looks like a successful read of the same nodes as `_R`; active NDR is offset high. That is the H2 signature.

When `_R` is empty (DSub 0.594 V), NDR1 **ref also goes to 0** while active stays ~29 kADU. Ref and `_R` fail together; active NDR does not.

![Ref vs active](media/h2rg-t0-pixel-read-check-20261210/fig09_ref_vs_active.png)

**Fig. 9.** Strip medians vs session. NDR1 active is a high floor; NDR1 ref tracks whether `_R` is alive.

![Corners](media/h2rg-t0-pixel-read-check-20261210/fig08_corners.png)

**Fig. 8.** 32×32 corners of NDR1 and `_R` for `134040` and `143746`. `_R` shows a filled image at low ADU; NDR1 corners are the high active floor plus a dark 4-px border.

## 5. (d) Bias transfer — 7 Dec

VReset sweep at DSub **0.500 V**: 0.250 / 0.1875 / 0.125 V. DSub sweep at VReset **0.250 V**: 0.500 / 0.594 / 0.688 V. ON and OFF separate. `_R` points dropped when EMPTY.

| Quantity | ON slope [ADU/V] | OFF slope [ADU/V] |
|----------|------------------|-------------------|
| NDR1 active vs DSub | **−3053 ± 596** (r = −0.981) | **−3271 ± 15** (r = −1.000) |
| NDR1 ref vs DSub | −1477 ± 853 (r = −0.866) | −1048 ± 605 (r = −0.866) |
| NDR1 active vs VReset | −2368 ± 1164 (r = −0.897) | −2696 ± 540 (r = −0.980) |
| NDR1 ref vs VReset | +2222 ± 1283 (r = 0.866) | +1576 ± 910 (r = 0.866) |
| `_R` vs DSub or VReset | **no 3-point** (only 0.50/0.250 V is non-empty) | same |

![Bias transfer](media/h2rg-t0-pixel-read-check-20261210/fig10_bias_transfer.png)

**Fig. 10.** Raw medians. `_R` present only at DSub 0.50 V / VReset 0.250 V.

**Confound:** VReset 0.1875 V and 0.125 V were taken **after** DSub had been to 0.60/0.70 V; `_R` never recovered, and NDR1 **ref is 0** on those two points. The 3-point VReset “slope” for ref is **0, 0, 278 ADU**, not a healthy VReset law. Active NDR1 stays ~29.4–29.8 kADU on all three VReset values.

**Pattern vs hypotheses**

| | H0: ref and active NDR1 follow VReset, same slope | H1: neither follows VReset | H2: ref follows VReset, active does not (active may follow DSub) |
|--|---------------------------------------------------|----------------------------|------------------------------------------------------------------|
| Data | **No.** Opposite signs; VReset ref slope is an empty-reset step. | **No.** Active vs DSub is a tight line. | **Closest.** Active tracks DSub; ref/`_R` die together; no clean VReset 3-point on a live reset. |

**Confidence:** **high** that active NDR1 follows DSub (OFF stderr **15 ADU/V** on a 3.3 kADU/V slope). **None** on a `_R` vs VReset slope (one live point). **Low** on VReset for NDR1 (confounded by the dead-reset points).

## 6. (e) November

![Nov 23 crops](media/h2rg-t0-pixel-read-check-20261210/fig06_crop_nov23.png)

**Fig. 6.** `20261123093201` — the only rising-looking UTR in this set. HP crops share salt; shift control **r ≈ 0**.

![Nov 24 crops](media/h2rg-t0-pixel-read-check-20261210/fig07_crop_nov24.png)

**Fig. 7.** `20261124141701` (T-stable, after `141117`). Looks like 7 Dec: Pearson **0.19**, Jaccard **0.13**, NDR1 ref ~100 ADU vs active **29.4 kADU**, `_R` median **291** (FLOOR_CLIP). **Not** a pixel-level rising ramp — same row/channel + hot-pixel overlap as December, without integration.

23 Nov is different: NDR1 ref **~ `_R` ref ~ 8 kADU**, active NDR1 **37.5 kADU** vs `_R` **7.6 kADU**, HP Pearson **0.69**, Jaccard **186× chance**, shift **0**. That session **is** pixel-level, and it is the one that actually ramps. December NDR is the 24 Nov / 7 Dec state, not the 23 Nov state.

## 7. Hypothesis

| | Supported? | Why |
|--|------------|-----|
| **H0** healthy | **No** | NDR never integrates the beam (7–9 Dec, 24 Nov). NDR1 pedestal ~29–46 kADU vs `_R` 0.3–16 kADU. |
| **H1** NDR not addressing pixels | **Incomplete** | Against: ref ≠ active on NDR1; hot-pixel Jaccard ~200× chance; 23 Nov HP match with shift 0. For: Pearson only 0.24 on Dec full-frame; window Jaccard 0. |
| **H2** photodiodes clamped, reads work | **Favored** | Active NDR locked to a DSub-dependent floor; last−first is a common-mode step, same ON and OFF; ref and `_R` fail together when pixel reset dies; 23 Nov shows what a working (ref ≈ `_R`) analog path looks like. |

**What would settle it:** a VReset sweep **with live `_R` at every point** (do not empty the reset with DSub first). If active NDR1 then tracks VReset with the **same** slope as NDR1 ref, that is H0-like addressing of the diode. If ref tracks VReset and active stays on the DSub floor, that is H2. A SIDECAR register dump of DSub / VBiasGate / VReset at the ASIC during a live 0.50 V UTR would remove the “DSub not reaching the detector” ambiguity.

## 8. Notes

- Raw only; no ch-ref. CDS = NDR_last − NDR1, never `_R` as pedestal.  
- 9 Dec `CLOCKING` is a FITS card (0 = Normal, 1 = Enhanced). IdleMode is log-only.  
- Window Jaccard k = 16 is too small; use Spearman / Pearson there.  
- Global-reset pair (145033/145316): `_R` median ~3125 ADU, NDR1→last drop ~−964 ADU on active, ON and OFF — still not photocurrent.

---
*Sources: FITS listed in §2; script `t0_pixel_read_check.py`. Style as 7–9 Dec UTR reports.*
