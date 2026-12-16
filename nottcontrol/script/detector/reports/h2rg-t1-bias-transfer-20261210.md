# H2RG t1 bias-transfer — 10 Dec 2026

**Instrument:** NOTT (KU Leuven)  
**Detector:** Teledyne H2RG 2048×2048 HgCdTe, 5 µm cutoff, SN47, SIDECAR ASIC (MSAC / MACIE)  
**Report date:** 10 Dec 2026  
**Data date:** 10 Dec 2026 (session folders `20261210HHMMSS`, CET)  
**Temperature:** lab log **T = 38 K**.  
**Units:** **ADU** only. Raw frames after `BZERO=32768`. **No** channel-reference correction.  
**Script:** `nottcontrol/script/detector/msac_ramp/t1_bias_transfer.py`  
**Log:** [NOTT log summer 2026, tab “Dec 10”](https://docs.google.com/spreadsheets/d/1eX4ZtOr9IoqwAbDmvjxKbZjtb_nMhbsiufgB8uppWkU/edit?usp=sharing) (source of truth for bias). Pair by folder time / `ACQTIME`. **Not** `ACQTYPE` (always 2).

**Question:** In NDR1, do ref and active pixels follow VReset with the same slope as `_R` (**H0**), does neither follow VReset while `_R` does (**H1**), or does ref follow VReset while active does not and instead tracks DSub (**H2**)?

## Executive summary

NDR1 **ref vs VReset** (DSub 0.50 V) = **+61817 ± 741 ADU/V** (r = 0.9999, n = 4). NDR1 **active vs VReset** = **−1006 ± 476 ADU/V** (consistent with ~0; 60× smaller than ref). `_R` slopes are **N/A**: log Reset=1 and FITS `NRESETS=1`, but **no** `Frame_*_R*.fits` on disk (14/14 folders).  
NDR1 **active vs DSub** (VReset 0.25 V) = **−6140 ± 429 ADU/V** (r = −0.998, n = 3). NDR1 **ref vs DSub** = **−41760 ± 15164 ADU/V** (nonlinear; 0.60 V outlier).  
**Clipping:** NDR1 / NDR_last never CLIPPED (frac0 = 0, frac65535 ≤ 0.016 %). No session dropped from the NDR fits.  
**Verdict: H2**, high confidence on NDR1. H0 rejected (active does not share the ref–VReset slope). H1 rejected (ref NDR1 *does* follow VReset). `_R` transfer on this night is missing; T0 / 7 Dec already showed valid `_R` follows VReset. Extra measurement that would close the ratio `slope(NDR1)/slope(_R)`: save reset FITS on the same bias grid.

## 1. Method

- 14 folders `20261210161339` … `20261210162330`. Each is **one ramp of 10 NDR**, no `_R`. Two sequential folders per bias (first = settle, **second used** for transfer).  
- Physical ADU from astropy (`memmap=False`). Full-frame ref border = 4 px every side; active = `[4:2044, 4:2044]`. 32 channels × 64 columns. Mask 0 and 65535 for high-pass only.  
- CLIPPED: **>1 %** of pixels at 0 or 65535, ref and active separately. Exclude CLIPPED sessions from fits.  
- Bias hex: 10-bit, **1.953 mV/LSB**, bit 15 enable. \(V=(\mathrm{reg}\ \&\ \mathrm{0x3FF})\times 1.953\times10^{-3}\). Log has **no** DAC telemetry read-back; x-axis is register-derived volts.  
- High-pass (T0): 7×7 median, then per-row median per 64-col stripe. Hot pixels = top **0.1 %**; Jaccard vs chance; 50-px x-shift null.  
- Linear ADU/V from `scipy.stats.linregress` on the four VReset “use” sessions (DSub 0.50 V) and the three DSub “use” sessions (VReset 0.25 V; hysteresis **not** in the DSub slope).  
- CDS = NDR_last − NDR1 (median of the difference image). `mean(NDR2..last)` is the pixel-wise mean of NDR2–NDR10, then a spatial median.

## 2. Protocol vs what was taken

Log header: *“Clock reset frame, reset per frame.”* Planned: full frame, IdleMode=ResetPerFrame, AMPRESET=0, GLBRESET=0, CLOCKING=0, VRefMain `h602C=0x8210`, cold wheel CLOSED, ~10 NDR + 1 reset, 2 ramps per bias.

| Planned | Taken |
|---------|--------|
| VReset 0.15 / 0.20 / 0.25 / 0.30 V, then back to 0.25 V, DSub 0.50 V | **0.25 → 0.15 → 0.20 → 0.30 V**. No dedicated VReset-0.25 return before the DSub sweep. |
| DSub 0.50 / 0.55 / 0.60 V at VReset 0.25 V | After 0.30 V, jumped to **DSub 0.55 V** (VReset already 0.25). DSub 0.50 V only as the **opening pair** and the **final hysteresis** pair. |
| 2 ramps per folder, use the second | **Two 1-ramp folders** per bias; second folder used. |
| 10 NDR + 1 `_R` | **10 NDR, zero `_R` files.** `NRESETS=1` in FITS. |
| Last five log rows Reads=100 | Disk still **10 NDR**. |
| Optional ON ramp | **None.** All 14 rows Cold wheel = Closed. |

Register-derived volts (no telemetry columns in the sheet):

| DAC | hex | V |
|-----|-----|---|
| VReset | 8080 / 804D / 8066 / 809A | 0.2500 / 0.1504 / 0.1992 / 0.3008 |
| DSub | 8100 / 811A / 8133 | 0.5000 / 0.5507 / 0.5996 |
| VRefMain | 8210 | 0.516 V (10-bit payload; enable bit set) |

## 3. Session table

FITS (all 14, NDR1): `FRMMODE=0`, `AMPRESET=0`, `GLBRESET=0`, `CLOCKING=0`, `NRESETS=1`, `ASICGAIN=8`, `NOUTPUTS=32`, `SERIALN=47`, `EXPTIME=0`, `ACQTIME` = folder CET − 1 h. IdleMode is **log-only** (header: ResetPerFrame). CSV: `media/h2rg-t1-bias-transfer-20261210/session_table.csv`.

| Folder | Log | Role | VReset hex / V | DSub hex / V | Wheel | IdleMode | n NDR / `_R` | Mismatches |
|--------|-----|------|----------------|--------------|-------|----------|--------------|------------|
| 161339 | 161339 | settle | 8080 / 0.250 | 8100 / 0.500 | Closed | ResetPerFrame | 10 / 0 | no `_R`; EXPTIME=0 |
| **161429** | 161429 | **use** | 8080 / 0.250 | 8100 / 0.500 | Closed | ResetPerFrame | 10 / 0 | same |
| 161642 | 161642 | settle | 804D / 0.150 | 8100 / 0.500 | Closed | ResetPerFrame | 10 / 0 | same |
| **161730** | 161730 | **use** | 804D / 0.150 | 8100 / 0.500 | Closed | ResetPerFrame | 10 / 0 | same |
| 161814 | 161814 | settle | 8066 / 0.199 | 8100 / 0.500 | Closed | ResetPerFrame | 10 / 0 | same |
| **161838** | 161838 | **use** | 8066 / 0.199 | 8100 / 0.500 | Closed | ResetPerFrame | 10 / 0 | same |
| 161914 | 161914 | settle | 809A / 0.301 | 8100 / 0.500 | Closed | ResetPerFrame | 10 / 0 | same |
| **161935** | 161935 | **use** | 809A / 0.301 | 8100 / 0.500 | Closed | ResetPerFrame | 10 / 0 | same |
| 162046 | 162046 | settle | 8080 / 0.250 | 811A / 0.551 | Closed | ResetPerFrame | 10 / 0 | same |
| **162108** | 162108 | **use** | 8080 / 0.250 | 811A / 0.551 | Closed | ResetPerFrame | 10 / 0 | log Reads=100 vs 10 NDR |
| 162153 | 162153 | settle | 8080 / 0.250 | 8133 / 0.600 | Closed | ResetPerFrame | 10 / 0 | Reads=100 vs 10 |
| **162214** | 162214 | **use** | 8080 / 0.250 | 8133 / 0.600 | Closed | ResetPerFrame | 10 / 0 | Reads=100 vs 10 |
| 162307 | 162307 | settle | 8080 / 0.250 | 8100 / 0.500 | Closed | ResetPerFrame | 10 / 0 | Reads=100 vs 10 |
| **162330** | 162330 | **use** (hysteresis) | 8080 / 0.250 | 8100 / 0.500 | Closed | ResetPerFrame | 10 / 0 | Reads=100 vs 10 |

## 4. Clipping census

Every session, NDR1 and NDR_last, ref and active. `_R` is **MISSING** (14/14), not CLIPPED. Full CSV: `media/h2rg-t1-bias-transfer-20261210/census.csv`.

No NDR plane is CLIPPED. frac0 = **0**. frac65535 ≤ **0.016 %** (active; ref = 0). p01–p99 stay interior: NDR1 ref ~12–27 kADU, NDR1 active ~46–53 kADU. **Dropped from fits:** all `_R` rows (absent). **No NDR session dropped.**

| Use session | NDR1 ref med / p01 / p99 | NDR1 act med | NDR_last ref / act | flag |
|-------------|--------------------------|--------------|--------------------|------|
| 161429 0.25/0.50 | 20337 / 18317 / 23958 | 49936 | 19780 / 49159 | ok |
| 161730 0.15/0.50 | 14276 / 12098 / 18204 | 49974 | 13690 / 49078 | ok |
| 161838 0.20/0.50 | 17342 / 15151 / 21138 | 49895 | 16684 / 49045 | ok |
| 161935 0.30/0.50 | 23620 / 21684 / 27195 | 49792 | 23154 / 49115 | ok |
| 162108 0.25/0.55 | 19516 / 17514 / 23270 | 49661 | 19013 / 48950 | ok |
| 162214 0.25/0.60 | 16160 / 14122 / 19979 | 49324 | 15683 / 48603 | ok |
| 162330 hyst. | 20018 / 17998 / 23719 | 49732 | 19517 / 49015 | ok |

## 5. Levels (second ramp of each pair)

Median ADU. CDS = median(NDR_last − NDR1). Uncertainty: first vs second folder of the pair (settling, §7), and the two visits to 0.25/0.50 V.

| Session | VR / DS (V) | NDR1 ref | NDR1 act | mean(NDR2..last) ref / act | CDS ref / act |
|---------|-------------|----------|----------|----------------------------|---------------|
| 161429 | 0.250 / 0.500 | 20337 | 49936 | 19786 / 49164 | −174 / −811 |
| 161730 | 0.150 / 0.500 | 14276 | 49974 | 13689 / 49081 | −145 / −917 |
| 161838 | 0.199 / 0.500 | 17342 | 49895 | 16663 / 49035 | −162 / −875 |
| 161935 | 0.301 / 0.500 | 23620 | 49792 | 23159 / 49120 | −142 / −697 |
| 162108 | 0.250 / 0.551 | 19516 | 49661 | 19012 / 48946 | −175 / −734 |
| 162214 | 0.250 / 0.600 | 16160 | 49324 | 15676 / 48599 | −157 / −744 |
| 162330 | 0.250 / 0.500 | 20018 | 49732 | 19512 / 49009 | −137 / −725 |

Per-channel (32): the channel pattern is a **fixed** ~2 kADU sawtooth. VReset 0.15–0.30 V moves every channel together by ≲ 150 ADU (Fig. 4). No channel follows VReset the way the ref border does.

## 6. Transfer slopes

Fits on **use** sessions only. Errors are linregress stderr. `_R` skipped (missing). Ratios `slope(NDR1)/slope(_R)` are **N/A**.

| Plane × region | vs VReset @ DSub 0.50 V | vs DSub @ VReset 0.25 V |
|----------------|-------------------------|-------------------------|
| `_R` ref | **N/A** (no reset FITS) | **N/A** |
| `_R` active | **N/A** | **N/A** |
| **NDR1 ref** | **+61817 ± 741 ADU/V** (r = 0.9999) | −41760 ± 15164 ADU/V (r = −0.940) |
| **NDR1 active** | **−1006 ± 476 ADU/V** (r = −0.831) | **−6140 ± 429 ADU/V** (r = −0.998) |
| mean(NDR2..last) ref | +62833 ± 923 ADU/V | −41092 ± 15310 ADU/V |
| mean(NDR2..last) active | +494 ± 487 ADU/V | −5664 ± 807 ADU/V |

NDR1 ref vs VReset is **linear over 0.150–0.301 V** (14276 → 17342 → 20337 → 23620 ADU). Active NDR1 stays **~49.8–50.0 kADU**; the −1.0 kADU/V slope is a ~150 ADU drift across the sweep, comparable to settling, **not** the ref gain.

NDR1 active vs DSub is linear (49936 → 49661 → 49324). That is **−0.61 kADU per 0.1 V**, not a 1:1 copy of the **+61.8 kADU/V** ref–VReset gain. Ref vs DSub is **not** linear: the 0.60 V point drops ~3.4 kADU after only −0.8 kADU from 0.50 → 0.55 V, so that slope is not used in the verdict.

![VReset sweep](media/h2rg-t1-bias-transfer-20261210/fig01_vreset_sweep.png)

**Fig. 1.** VReset sweep at DSub 0.50 V. NDR1 ref tracks VReset; NDR1 active is flat. `_R` not on disk.

![DSub sweep](media/h2rg-t1-bias-transfer-20261210/fig02_dsub_sweep.png)

**Fig. 2.** DSub sweep at VReset 0.25 V. Active NDR1 falls linearly; ref is weaker and bends at 0.60 V.

## 7. Hysteresis and settling

First vs second folder of each pair (NDR1): typically **|Δ| = 30–210 ADU** (Fig. 10). Largest: VReset 0.15 V (−169 ref / −103 act) and the first DSub step (+209 / +119). Small compared with the **9.3 kADU** ref VReset span.

Two visits to nominal 0.25/0.50 V (`161429` vs `162330`): NDR1 ref **20337 → 20018 (Δ = −319 ADU)**; active **49936 → 49732 (Δ = −204 ADU)**. Slow downward drift, not a bias-path hysteresis large enough to move the slopes.

## 8. Per-pixel slope maps

Vectorized dNDR1/dVReset from the four VReset use frames; dNDR1/dDSub from the three DSub use frames. Downsample ×8 = 8×8 block mean. `d_R/dVReset` and `d_R/dDSub` **cannot be made**.

| Map | ref median (p16–p84) | active median (p16–p84) |
|-----|----------------------|-------------------------|
| dNDR1/dVReset | **+61479** (60200–63965) | **−1026** (−1909–+220) |
| dNDR1/dDSub | −41473 (−43245–−40372) | **−6129** (−8072–−4348) |

Ref vs VReset is **bimodal** (~60.2 and ~64.0 kADU/V; Fig. 9) — likely top/bottom vs left/right border strips — but **both peaks are ~60 kADU/V**, cleanly separated from active (~0). Active dVReset is **regionally** not a perfect zero: a faint centre/edge pattern and 32-channel stripes, plus a small positive blob near the bottom edge in the ×8 map. Centre and beam 64×64 crops sit near 0; the **(0,0) corner crop shows the 4-px ref border at the display clip (~+60 kADU/V) against a blue active interior** (Fig. 6). That spatial split is the H2 signature.

dNDR1/dDSub is **negative everywhere** in the active area (channel stripes, cosmetics), not a compact beam. Corner crop: ref border more negative than active.

![dNDR1/dVReset ×8](media/h2rg-t1-bias-transfer-20261210/fig05_dNDR1_dVReset_ds8.png)

**Fig. 5.** dNDR1/dVReset, ×8. Colour stretch is set by the active pixels (~±2 kADU/V); the ref border saturates the scale (true ~+61 kADU/V).

![dNDR1/dVReset crops](media/h2rg-t1-bias-transfer-20261210/fig06_dNDR1_dVReset_crops.png)

**Fig. 6.** Full-res 64×64 crops of dNDR1/dVReset: centre, corner including ref, beam (1004, 948).

![dNDR1/dDSub ×8](media/h2rg-t1-bias-transfer-20261210/fig07_dNDR1_dDSub_ds8.png)

**Fig. 7.** dNDR1/dDSub, ×8. Active is uniformly negative at several kADU/V; not absent, not a point-source.

![histograms](media/h2rg-t1-bias-transfer-20261210/fig09_slope_hist.png)

**Fig. 9.** Per-pixel slope histograms. Ref and active are different populations vs VReset; both are negative vs DSub, with ref more so (and more spread).

## 9. Pixel-scale check (no `_R`)

T0 already favoured H2 and rejected H0. Task 7 vs `_R` **cannot run**: there is no reset image. Fallback at nominal `161429` (Closed, 0.25/0.50 V): HP(NDR1) vs HP(NDR2) Pearson **0.988**, Spearman **0.983**, hot-pixel Jaccard **0.702 vs chance 5.0×10⁻⁴** (3433/4161 overlap). 50-px shift: Pearson **0.234**, Jaccard **3.6×10⁻⁴** (chance). NDR1 and NDR2 address the same pixels; they are not a reset-vs-read comparison.

## 10. ON − OFF

No ON ramp. All 14 log rows Cold wheel = **Closed**. Beam box (1004, 948) 21×21 is not differenced.

## 11. Decision table

| Hypothesis | Test | Result |
|------------|------|--------|
| **H0** | NDR1 active ≈ NDR1 ref ≈ `_R` slopes, all clearly nonzero vs VReset | **Rejected.** Ref +61817 ± 741 ADU/V; active −1006 ± 476 ADU/V. `_R` N/A. |
| **H1** | Neither ref nor active NDR1 follows VReset; `_R` does | **Rejected.** Ref NDR1 follows VReset with r = 0.9999. `_R` not recorded tonight. |
| **H2** | Ref NDR1 follows VReset, active NDR1 does not; active tracks DSub | **Accepted.** Active vs DSub −6140 ± 429 ADU/V (r = −0.998). Maps: ref border vs active interior. |

**Confidence: high** for the NDR1 half of H2. The missing `_R` prevents `slope(NDR1)/slope(_R)` and prevents repeating the T0 HP(NDR1, `_R`) test on this grid. That does not reopen H0 or H1 given the ref/active split.

**To settle the leftover:** one Closed VReset sweep **with `Frame_*_R*.fits` actually written** (same 0.15/0.20/0.25/0.30 V at DSub 0.50 V, VRefMain 0x8210, Normal, ResetPerFrame). Optional: one Open ramp at 0.25/0.50 V for ON−OFF on `_R`, NDR1, and CDS.

*Sources: lab log “Dec 10”; FITS `nott-server:/data/bench_data/H2RG_ASIC/UpTheRamp/20261210*`. Loaders and high-pass from `t0_pixel_read_check.py`. Metrics: `media/h2rg-t1-bias-transfer-20261210/metrics.json`.*
