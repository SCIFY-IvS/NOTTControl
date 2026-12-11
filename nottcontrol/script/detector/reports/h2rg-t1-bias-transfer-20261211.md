# H2RG t1 bias-transfer — 11 Dec 2026

**Instrument:** NOTT (KU Leuven)  
**Detector:** Teledyne H2RG 2048×2048 HgCdTe, 5 µm cutoff, SN47, SIDECAR ASIC (MSAC / MACIE)  
**Report date:** 11 Dec 2026  
**Data date:** 11 Dec 2026 (session folders `20261211HHMMSS`, CET)  
**Temperature:** lab log **T = 38 K**.  
**Units:** **ADU** only. Raw frames after `BZERO=32768`. **No** channel-reference correction.  
**Script:** `nottcontrol/script/detector/msac_ramp/t1_bias_transfer.py`  
**Log:** [NOTT log summer 2026, tab “Dec 11”](https://docs.google.com/spreadsheets/d/1eX4ZtOr9IoqwAbDmvjxKbZjtb_nMhbsiufgB8uppWkU/edit?usp=sharing) (source of truth for bias). Pair by folder time / `ACQTIME`. **Not** `ACQTYPE` (always 2).

**Question:** In NDR1, do ref and active pixels follow VReset with the same slope as `_R` (**H0**), does neither follow VReset while `_R` does (**H1**), or does ref follow VReset while active does not and instead tracks DSub (**H2**)?

## Executive summary

`_R` **is present** (14/14 folders: 10 NDR + `Frame_R0001_R0001.fits`). `_R` **ref vs VReset** = **+63055 ± 1869 ADU/V**; `_R` **active vs VReset** = **+61384 ± 1920 ADU/V** (r ≥ 0.999). NDR1 **ref vs VReset** = **+61412 ± 2002 ADU/V**; ratio NDR1/`_R` (ref) = **0.974**.  
NDR1 **active** is **CLIPPED** (frac65535 **1.9–2.3 %**); official slope **N/A**. Medians stay **~57.5 kADU** and are **flat vs VReset** (unofficial **−1337 ± 24 ADU/V**, 46× smaller than `_R`) and **flat vs DSub** (unofficial **+969 ± 418 ADU/V**).  
NDR1 ref and `_R` (ref and active) all track DSub at **~−63 to −65 kADU/V**. HP(NDR1, `_R`) Pearson **0.736**, Spearman **0.937**, Jaccard **0.227 vs chance 5×10⁻⁴**; 50-px shift **r = −0.006**.  
**Verdict: H2**, high confidence. H0 rejected (NDR1 active does not share the ~61 kADU/V VReset slope). H1 rejected (NDR1 ref *does* follow VReset, same as `_R`). Unlike 10 Dec, `_R` of **both** ref and active follows VReset; NDR1 active remains clamped (and now saturates a 2 % tail). Active NDR1 does **not** track DSub tonight.

## 1. Method

Same as the 10 Dec T1 report. Loaders and high-pass from `t0_pixel_read_check.py`. Second folder of each bias pair used for transfer. CLIPPED = **>1 %** at 0 or 65535, ref and active separately; CLIPPED sessions dropped from the official fits. Bias hex: 10-bit, **1.953 mV/LSB**. No DAC telemetry columns in the sheet; x-axis is register-derived volts.

## 2. Protocol vs what was taken

Log header: *“Clock reset frame, reset per frame.”* First notes: *“Ok, retuned the voltages! Now 602c at 8210 and 6006 at 8720 … also created a new mcd file.”* Planned: full frame, IdleMode=ResetPerFrame, AMPRESET=0, GLBRESET=0, CLOCKING=0, VRefMain 0x8210, VBiasPower 0x8720, CellDrain/Drain 0x8000, cold wheel CLOSED, ~10 NDR + 1 reset, 2 ramps per bias.

| Planned | Taken |
|---------|--------|
| VReset 0.15 / 0.20 / 0.25 / 0.30 V then back to 0.25 V, DSub 0.50 V | **0.25 → 0.15 → 0.20 → 0.30 V**. No dedicated VReset-0.25 return before the DSub sweep (same as 10 Dec). |
| DSub 0.50 / 0.55 / 0.60 V at VReset 0.25 V | After 0.30 V, jumped to **DSub 0.55 V**. DSub 0.50 V only as opening pair + final hysteresis. |
| 2 ramps per folder | **Two 1-ramp folders** per bias; second used. |
| 10 NDR + 1 `_R` | **Yes.** 10 NDR + one `Frame_R0001_R0001.fits` in every folder (**absent on 10 Dec**). Log Reads=10 matches disk. |
| Optional ON ramp | **None.** All 14 rows Cold wheel = Closed. |
| CellDrain / Drain 0x8000 | Not in the log notes; taken from the new MCD / cfg. |

Register-derived volts (no telemetry columns):

| DAC | hex | V |
|-----|-----|---|
| VReset | 8080 / 804D / 8066 / 809A | 0.2500 / 0.1504 / 0.1992 / 0.3008 |
| DSub | 8100 / 811A / 8133 | 0.5000 / 0.5507 / 0.5996 |
| VRefMain | 8210 | (10-bit payload; enable bit set) |
| VBiasPower | 8720 | log notes only |

## 3. Session table

FITS (all 14, NDR1): `FRMMODE=0`, `AMPRESET=0`, `GLBRESET=0`, `CLOCKING=0`, `NRESETS=1`, `ASICGAIN=8`, `NOUTPUTS=32`, `SERIALN=47`, `EXPTIME=0`, `ACQTIME` = folder CET − 1 h. IdleMode log-only (ResetPerFrame). CSV: `media/h2rg-t1-bias-transfer-20261211/session_table.csv`.

| Folder | Log | Role | VReset / DSub | n NDR / `_R` | Mismatches |
|--------|-----|------|---------------|--------------|------------|
| 162312 | 162312 | settle | 8080 / 8100 | **10 / 1** | EXPTIME=0 |
| **162333** | 162333 | **use** | 8080 / 8100 | 10 / 1 | same |
| 162409 | 162409 | settle | 804D / 8100 | 10 / 1 | same |
| **162429** | 162429 | **use** | 804D / 8100 | 10 / 1 | same |
| 162452 | 162452 | settle | 8066 / 8100 | 10 / 1 | same |
| **162512** | 162512 | **use** | 8066 / 8100 | 10 / 1 | same |
| 162534 | 162534 | settle | 809A / 8100 | 10 / 1 | same |
| **162554** | 162554 | **use** | 809A / 8100 | 10 / 1 | same |
| 162628 | 162628 | settle | 8080 / 811A | 10 / 1 | same |
| **162648** | 162648 | **use** | 8080 / 811A | 10 / 1 | same |
| 162709 | 162709 | settle | 8080 / 8133 | 10 / 1 | same |
| **162729** | 162729 | **use** | 8080 / 8133 | 10 / 1 | same |
| 162753 | 162753 | settle | 8080 / 8100 | 10 / 1 | same |
| **162813** | 162813 | **use** (hysteresis) | 8080 / 8100 | 10 / 1 | same |

## 4. Clipping census

Every session, `_R`, NDR1, NDR_last × ref and active. Full CSV: `media/h2rg-t1-bias-transfer-20261211/census.csv`.

**`_R` never CLIPPED** (frac0 = frac65535 = 0). NDR **ref** never CLIPPED. **NDR1 and NDR_last active are CLIPPED on all 14 sessions**: frac65535 = **1.93–2.25 %** (NDR1) and **1.59–1.73 %** (last). Median is still ~57.5 kADU (not at the rail); p99 = 65535. **Dropped from official fits:** all NDR1-active and mean(NDR2..last)-active rows.

| Use session | `_R` ref / act med | NDR1 ref med | NDR1 act med / %sat | flag |
|-------------|--------------------|--------------|---------------------|------|
| 162333 0.25/0.50 | 32841 / 28280 | 33370 | 57541 / 2.02 % | NDR1 act CLIPPED |
| 162429 0.15/0.50 | 26862 / 22480 | 27567 | 57678 / 2.25 % | CLIPPED |
| 162512 0.20/0.50 | 29929 / 25450 | 30578 | 57609 / 2.13 % | CLIPPED |
| 162554 0.30/0.50 | 36439 / 31805 | 36910 | 57477 / 1.93 % | CLIPPED |
| 162648 0.25/0.55 | 29342 / 24868 | 29888 | 57626 / 2.14 % | CLIPPED |
| 162729 0.25/0.60 | 26341 / 21958 | 26892 | 57637 / 2.16 % | CLIPPED |
| 162813 hyst. | 32899 / 28334 | 33404 | 57544 / 2.04 % | CLIPPED |

## 5. Levels (second ramp of each pair)

Median ADU. CDS = median(NDR_last − NDR1).

| Session | VR / DS (V) | `_R` ref / act | NDR1 ref / act | CDS ref / act |
|---------|-------------|----------------|----------------|---------------|
| 162333 | 0.250 / 0.500 | 32841 / 28280 | 33370 / 57541 | −108 / −499 |
| 162429 | 0.150 / 0.500 | 26862 / 22480 | 27567 / 57678 | −85 / −559 |
| 162512 | 0.199 / 0.500 | 29929 / 25450 | 30578 / 57609 | −83 / −506 |
| 162554 | 0.301 / 0.500 | 36439 / 31805 | 36910 / 57477 | −37 / −410 |
| 162648 | 0.250 / 0.551 | 29342 / 24868 | 29888 / 57626 | −103 / −529 |
| 162729 | 0.250 / 0.600 | 26341 / 21958 | 26892 / 57637 | −102 / −577 |
| 162813 | 0.250 / 0.500 | 32899 / 28334 | 33404 / 57544 | −85 / −479 |

NDR1 ref sits ~0.5 kADU above `_R` ref. NDR1 active sits **~29 kADU above** `_R` active (~57.5 k vs ~28 k at nominal). CDS is negative (Closed); not a photocurrent ramp.

## 6. Transfer slopes

Official fits on **use** sessions; CLIPPED NDR-active dropped. Unofficial NDR1-active slopes use the **median** (not at 65535) and are marked.

| Plane × region | vs VReset @ DSub 0.50 V | vs DSub @ VReset 0.25 V |
|----------------|-------------------------|-------------------------|
| **`_R` ref** | **+63055 ± 1869 ADU/V** (r = 0.9991) | **−65283 ± 2148 ADU/V** (r = −0.9995) |
| **`_R` active** | **+61384 ± 1920 ADU/V** (r = 0.9990) | **−63497 ± 2191 ADU/V** (r = −0.9994) |
| **NDR1 ref** | **+61412 ± 2002 ADU/V** (r = 0.9989) | **−65057 ± 2084 ADU/V** (r = −0.9995) |
| **NDR1 active** | **N/A (CLIPPED)**; median-only −1337 ± 24 | **N/A (CLIPPED)**; median-only +969 ± 418 |
| mean(NDR2..last) ref | +61406 ± 2140 ADU/V | −65048 ± 2079 ADU/V |
| mean(NDR2..last) active | N/A (CLIPPED) | N/A (CLIPPED) |

**Ratios** slope(NDR1)/slope(`_R`): ref vs VReset **0.974**; ref vs DSub **0.997**. Active ratios N/A.

`_R` active / `_R` ref vs VReset = **0.973** — reset-plane ref and active share the VReset gain. NDR1 active does not.

![VReset sweep](media/h2rg-t1-bias-transfer-20261211/fig01_vreset_sweep.png)

**Fig. 1.** VReset sweep at DSub 0.50 V. `_R` ref, `_R` active, and NDR1 ref track VReset together. NDR1 active is flat (~57.5 kADU).

![DSub sweep](media/h2rg-t1-bias-transfer-20261211/fig02_dsub_sweep.png)

**Fig. 2.** DSub sweep at VReset 0.25 V. `_R` (both) and NDR1 ref fall linearly. NDR1 active is flat (does **not** track DSub, unlike 10 Dec).

## 7. Hysteresis and settling

First vs second folder: typically **|Δ| ≲ 50 ADU** (largest NDR1 ref: +97 ADU at VReset 0.15 V). Two visits to 0.25/0.50 V (`162333` vs `162813`): NDR1 ref **33370 → 33404 (Δ = +34 ADU)**; active **57541 → 57544 (Δ = +3 ADU)**; `_R` ref **+58 ADU**. Negligible vs the 9.6 kADU `_R`-ref VReset span.

## 8. Per-pixel slope maps

| Map | ref median (p16–p84) | active median (p16–p84) |
|-----|----------------------|-------------------------|
| dNDR1/dVReset | **+62728** (58542–64470) | **−1314** (−2855–−365) |
| dNDR1/dDSub | **−66265** (−67020–−62355) | **+991** (109–2741) |

Ref vs VReset is a tight ~62 kADU/V population. Active dVReset is near zero (slightly negative). Active dDSub is near zero / slightly **positive**, not the −6 kADU/V of 10 Dec. `_R` slope maps (`fig_dR_dVReset_ds8.png`, `fig_dR_dDSub_ds8.png`) are spatially **uniform** at the same ~±63 kADU/V as the median fits, including the active area — the reset image of photodiodes **does** follow bias.

![dNDR1/dVReset ×8](media/h2rg-t1-bias-transfer-20261211/fig05_dNDR1_dVReset_ds8.png)

**Fig. 5.** dNDR1/dVReset ×8. Stretch is set by active pixels; ref border saturates the scale (true ~+62 kADU/V).

![dNDR1/dVReset crops](media/h2rg-t1-bias-transfer-20261211/fig06_dNDR1_dVReset_crops.png)

**Fig. 6.** Full-res 64×64 crops of dNDR1/dVReset: centre, corner including ref, beam (1004, 948).

![histograms](media/h2rg-t1-bias-transfer-20261211/fig09_slope_hist.png)

**Fig. 9.** Per-pixel NDR1 slope histograms. Ref and active are different populations vs VReset; vs DSub, ref is ~−66 kADU/V and active is ~0.

## 9. Pixel-scale check

Nominal `162333` (Closed, 0.25/0.50 V). HP(NDR1) vs HP(`_R`), T0 high-pass, ref border masked.

| Metric | Value |
|--------|--------|
| Pearson | **0.736** |
| Spearman | **0.937** |
| Jaccard (top 0.1 %) | **0.227** (1509 / 4078) |
| chance Jaccard | **5.0×10⁻⁴** (~450×) |
| shift 50 px Pearson / Jaccard | **−0.006** / 0.0017 |

This is the H0-like pixel correspondence on the **reset** plane (T0 23 Nov Pearson 0.69, Jaccard 0.093). NDR1 still does not integrate (Closed CDS ~−0.5 kADU on active).

![HP NDR1 vs _R](media/h2rg-t1-bias-transfer-20261211/fig12_hp_ndr1_R.png)

**Fig. 12.** High-pass NDR1 vs `_R` at nominal.

## 10. ON − OFF

No ON ramp. All 14 log rows Cold wheel = **Closed**. Beam box (1004, 948) 21×21 is not differenced.

## 11. Decision table

| Hypothesis | Test | Result |
|------------|------|--------|
| **H0** | NDR1 active ≈ NDR1 ref ≈ `_R` slopes, all clearly nonzero vs VReset | **Rejected.** `_R` ref/act and NDR1 ref are **+61.4 to +63.1 kADU/V**. NDR1 active median-only **−1.3 kADU/V** (CLIPPED). |
| **H1** | Neither ref nor active NDR1 follows VReset; `_R` does | **Rejected.** NDR1 ref follows VReset with slope(NDR1)/slope(`_R`) = **0.974**. |
| **H2** | Ref NDR1 follows VReset, active NDR1 does not; active may follow DSub | **Accepted** on the VReset split. Active NDR1 is **clamped ~57.5 kADU** and does **not** track DSub tonight (10 Dec unofficial DSub slope was −6140 ADU/V, unclipped). |

**Confidence: high.** The 10 Dec gap (no `_R`) is closed: the reset image of **both** ref and active follows VReset (and DSub) with ~1:1 slopes. NDR1 still reads a DSub/VReset-insensitive high floor on active pixels, now with a 2 % ADC-sat tail after VBiasPower 0x8720.

**Vs 10 Dec:** same H2 on NDR1; `_R` now exists and is H0-like; NDR1 active moved 49.9 → 57.5 kADU and CLIPPED; NDR1-active vs DSub flattened.

*Sources: lab log “Dec 11”; FITS `nott-server:/data/bench_data/H2RG_ASIC/UpTheRamp/20261211*`. Metrics: `media/h2rg-t1-bias-transfer-20261211/metrics.json`.*
