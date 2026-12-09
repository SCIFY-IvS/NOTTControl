# H2RG UTR bias sweep — 7 Dec 2026

**Instrument:** NOTT (KU Leuven)  
**Detector:** Teledyne H2RG 2048×2048 HgCdTe, 5 µm cutoff, SIDECAR ASIC (MSAC / MACIE)  
**Report date:** 7 Dec 2026  
**Data date:** 7 Dec 2026 (session folders `20261207HHMMSS`)  
**Temperature:** lab log **T = 41 K**, heater **off**. FITS files have **no** `DETTEMP` / `BPTEMP` cards.  
**Units:** **ADU** only (no e⁻/ADU). CDS = NDR[k] − NDR[1]. **ch-ref** = per-channel HxRG reference-pixel mean subtracted from each of the 32 SIDECAR stripes **before** CDS (same reduction as the 27 Nov 2026 UTR report).

**Log:** [NOTT log summer 2026, tab “Dec 7”](https://docs.google.com/spreadsheets/d/1eX4ZtOr9IoqwAbDmvjxKbZjtb_nMhbsiufgB8uppWkU/edit?usp=sharing)  
**Data:** `labo@nott-server:/data/bench_data/H2RG_ASIC/UpTheRamp/20261207*` (10 folders; not present on the T7 archive copy, which still ends at 27 Nov).

## 1. Purpose

1. Reduce today’s **up-the-ramp** pairs at each bias step (cold wheel **open = beam ON** vs **closed = beam OFF**).  
2. Round 1: **DSub** (`h6002`) = 0.50 / 0.60 / 0.70 V with **VReset held**.  
3. Round 2: **VReset** (`h6000`) = 0.13 / 0.1953 V with **DSub restored to 0.50 V**, using the Round-1 0.50/0.250 V pair as the **0.25 V baseline** (no extra 0.25 V pair was taken).  
4. Report whether NDR ramps integrate, whether the beam is visible, and how pedestal / reset level move with bias.

## 2. Executive summary

| Observation | Result |
|-------------|--------|
| Pairing | **10/10** log rows match the ten `20261207*` folders. ON/OFF from **cold wheel Open/Closed** in the log + `ACQTIME` / folder name. **Not** from `ACQTYPE` (always 2 = Dark). |
| Science UTR | **Flat at every bias.** Photonic-ROI ch-ref Δ(last−first) is tens of ADU over 100 NDRs; **r² ≤ 0.04**. No rising MULTIACCUM ramp. Same qualitative result as the 6 Nov science UTR. |
| ON − OFF photocurrent | **Not detected** on NDR ramps. Net ch-ref slope is ~**−0.03 to +0.08 ADU s⁻¹**, consistent with noise. |
| Beam on **reset** frames | **Yes**, but **only** on the working-bias pair `134040` (ON) − `135938` (OFF). Peak at detector **(X, Y) = (1004, 948)**; 21×21 median ON−OFF = **929 ADU**. |
| Reset frames after first DSub step | **Empty.** From `140553` onward, reset FITS median = **0 ADU** (~0.1–1.4 % nonzero pixels). Restoring DSub to 0.50 V with VReset = 0.1953 or 0.13 V **did not** restore a reset image. |
| NDR1 pedestal vs DSub | Photonic ROI **27 468 → 27 377 → 27 032 ADU** at 0.50 / 0.60 / 0.70 V (ON). Full-frame median **29 393 → 29 205 → 28 820 ADU**. |
| VReset 0.25 V pair | **Reused** from Round 1. Log writes **0.1953 V (`8060`)**, not 0.20 V. No later 0.25 V session exists. |
| Photonic WinMode box | Nominal box X=1010–1030, Y=950–970 **misses the reset-beam peak** (~15 px). |

Destructive `_R` must **not** be used as the CDS pedestal (NDR1 ≈ 27–30 kADU; valid reset ≈ 0.2–0.5 kADU). After the first DSub change the `_R` planes are not a detector image at all.

## 3. Pairing (log + headers + folders)

Log header: *“Time Msac with window open. Clock reset frame, reset per frame. Mcd and mrf files from nottControl + branch H2RG debug.”*  
Common MSAC setup (from NDR1 / reset headers): **full frame** (`FRMMODE=0`), **32 outputs**, slow mode, `ASICGAIN=8` (12 dB), ramp mode, `NRESETS=1`, **100** science NDRs (`Frame_R0001_M0001_N0001…N0100.fits`) + **one** `Frame_R0001_R0001.fits`, `EXPTIME = 1.47528 s` (used as the per-NDR cadence; ramp span ≈ 146 s). `WARM=0`.

`ACQTIME` is on **NDR1 and the reset file only** (UTC). Later NDRs are 10-card FITS (`SIMPLE`…`BZERO`/`BSCALE`/`END`) with no timing cards. Folder names are **CET (UTC+1)**.

Round 1 log lines specify **DSub only**. VReset is taken as the NOTT working **0.250 V (`h6000=8080`)** until the first explicit VReset change at `141928`. DSub hex from the log: `8100` / `8130` / `8160`.

| Pair | Bias (log) | Beam | Folder | Frame | Cold wheel | `ACQTIME` UTC | CET |
|------|------------|------|--------|-------|------------|---------------|-----|
| 1 | DSub **0.50 V** (`8100`), VReset 0.250 V | ON | `20261207134040` | 134040 | Open | 12:40:41Z | 13:40:41 |
| 1 | same | OFF | `20261207135938` | 135938 | Closed | 12:59:39Z | 13:59:39 |
| 2 | DSub **0.60 V** (`8130`) | ON | `20261207140553` | 140553 | Open | 13:05:54Z | 14:05:54 |
| 2 | same | OFF | `20261207140845` | 140845 | Closed | 13:08:47Z | 14:08:47 |
| 3 | DSub **0.70 V** (`8160`) | ON | `20261207141220` | 141220 | Open | 13:12:21Z | 14:12:21 |
| 3 | same | OFF | `20261207141521` | 141521 | Closed | 13:15:22Z | 14:15:22 |
| 4 | DSub 0.50 V, VReset **0.1953 V** (`8060`) | ON | `20261207141928` | 141928 | Open | 13:19:29Z | 14:19:29 |
| 4 | same | OFF | `20261207142403` | 142403 | Closed | 13:24:03Z | 14:24:03 |
| 5 | VReset **0.13 V** (`8040`), DSub still 0.50 V | ON | `20261207142755` | 142755 | Open | 13:27:57Z | 14:27:57 |
| 5 | same | OFF | `20261207143049` | 143049 | Closed | 13:30:51Z | 14:30:51 |

Warm shutter **Open** on every log row. Disk has **exactly** these ten `20261207*` sessions (no extras, none missing).

## 4. Score table (photonic ROI, ch-ref)

Photonic box: rows 950–970, cols 1010–1030 (detector Y, X). Slope from linregress on N=2…100 vs file index, converted with `EXPTIME`. Δ = last − first.

| Session | Beam | Bias | NDR1 ROI [ADU] | Reset ROI [ADU] | Δ ch-ref [ADU] | Slope [ADU s⁻¹] | r² | 10-bri Δ [ADU] |
|---------|------|------|----------------|-----------------|----------------|-----------------|----|----------------|
| 134040 | ON | DSub 0.50 / VR 0.250 | 27468 | **332.5** | −30.4 | +0.031 | 0.004 | +2.8 |
| 135938 | OFF | DSub 0.50 / VR 0.250 | 27500 | **222.0** | −16.0 | +0.055 | 0.011 | +14.9 |
| 140553 | ON | DSub 0.60 | 27377 | **0** | +3.0 | +0.082 | 0.030 | +42.5 |
| 140845 | OFF | DSub 0.60 | 27342.5 | **0** | +10.0 | +0.001 | 0.000 | +39.0 |
| 141220 | ON | DSub 0.70 | 27032 | **0** | +17.0 | +0.039 | 0.013 | +46.0 |
| 141521 | OFF | DSub 0.70 | 27031 | **0** | −50.0 | +0.067 | 0.033 | −14.5 |
| 141928 | ON | VR 0.1953 | 27696.5 | **0** | −37.0 | +0.035 | 0.006 | −3.9 |
| 142403 | OFF | VR 0.1953 | 27649 | **0** | +25.0 | +0.058 | 0.020 | +71.5 |
| 142755 | ON | VR 0.13 | 27685.5 | **0** | −23.0 | +0.065 | 0.022 | +11.0 |
| 143049 | OFF | VR 0.13 | 27709.5 | **0** | +0.5 | +0.093 | 0.040 | +39.5 |

ON−OFF net slope (ADU s⁻¹): DSub 0.50 **−0.024**; 0.60 **+0.081**; 0.70 **−0.028**; VReset 0.1953 **−0.023**; 0.13 **−0.029**. None of these is a credible photocurrent given r² and the ±20–40 ADU sample noise.

On the working-bias pair, **raw** ROI Δ is −59 ADU vs **ch-ref −30 ADU** (channel offsets). From DSub 0.60 V onward, raw and ch-ref ROI Δ are identical (offsets cancel in CDS). Column odd−even on last−first is **−4 to −7 ADU**.

Full-frame NDR1 medians [ADU]: 29393, 29436, 29205, 29127, 28820, 28822, 29667, 29663, 29688, 29772 (same session order as the table). Reset full-frame medians: **512 / 433** then **0** for the remaining eight sessions.

## 5. Round 1 — DSub (VReset held at 0.250 V)

NDR ramps at 0.50 / 0.60 / 0.70 V are noise-like and overlap ON vs OFF (Fig. 1, Fig. 10). Last−first maps (Fig. 3) show SIDECAR channel stripes, not a compact beam. The ON−OFF CDS residual is a few tens of ADU of structure, not a source image.

NDR1 photonic pedestal falls by **~436 ADU** from 0.50 → 0.70 V (Fig. 6, top left). ON and OFF at a given DSub agree to ≲ 35 ADU.

![Round 1 DSub UTR ramps](media/h2rg-bias-sweep-20261207/fig01_dsub_utr_ramps.png)

**Fig. 1.** Round 1 ch-ref UTR: photonic-ROI median and 10 brightest pixels. Solid = cold wheel open (ON), dashed = closed (OFF).

![Round 1 DSub CDS maps](media/h2rg-bias-sweep-20261207/fig03_dsub_cds_maps.png)

**Fig. 3.** Round 1 ch-ref last−first in a 200×200 window around the photonic chip (origin X=920, Y=860). Green box = nominal photonic ROI. No compact ON−OFF beam on NDR CDS.

## 6. Round 2 — VReset (DSub = 0.50 V)

Log values: **0.1953 V (`8060`)** then **0.13 V (`8040`)**. The **0.250 V (`8080`)** point in Figs. 2, 4, 5, 6 is the Round-1 baseline pair, **not** a later return to 0.25 V.

NDR ramps remain flat (Fig. 2). Pedestal at VReset 0.1953 / 0.13 V is **~27.7 kADU**, slightly **above** the 0.250 V baseline (~27.47 kADU). CDS maps (Fig. 4) again show channel structure, not a beam.

![Round 2 VReset UTR ramps](media/h2rg-bias-sweep-20261207/fig02_vreset_utr_ramps.png)

**Fig. 2.** Round 2 ch-ref UTR. The 0.25 V curves are the Round-1 baseline pair.

![Round 2 VReset CDS maps](media/h2rg-bias-sweep-20261207/fig04_vreset_cds_maps.png)

**Fig. 4.** Round 2 ch-ref last−first (same crop as Fig. 3). Panel order: 0.25 V (baseline), 0.13 V, 0.1953 V.

## 7. Slope and absolute levels vs bias

![Slope vs bias](media/h2rg-bias-sweep-20261207/fig05_slope_vs_bias.png)

**Fig. 5.** Photonic-ROI ch-ref slope vs DSub / VReset. ON−OFF (red) is not a monotonic photocurrent trend; |net| ≲ 0.08 ADU s⁻¹.

![Pedestal and reset vs bias](media/h2rg-bias-sweep-20261207/fig06_levels_vs_bias.png)

**Fig. 6.** Top: NDR1 photonic pedestal vs bias (ON ≈ OFF at each step; DSub 0.70 V is ~400 ADU lower). Bottom: reset ROI median on a 0–400 ADU scale. **Only the 0.50 / 0.250 V pair has a non-zero reset image.** The 0.25 V reset points on the right are that same earlier pair.

## 8. Baseline pair (DSub 0.50 V, VReset 0.250 V) in detail

This is the only pair with a **valid destructive reset** and the only pair where the **source is obvious**.

![Baseline pair UTR](media/h2rg-bias-sweep-20261207/fig07_baseline_pair.png)

**Fig. 7.** Working-bias ON/OFF. NDR CDS is flat (~27.45 kADU absolute); last−first is channel structure, not a beam.

![Baseline full frame](media/h2rg-bias-sweep-20261207/fig08_baseline_fullframe.png)

**Fig. 8.** Full-frame NDR1 (ds×8) and ch-ref last−first. Edge of last−first goes **~−1000 ADU** (settling / channel drop, as on 27 Nov full-frame UTR); the photonic region is in the flatter interior.

## 9. Reset frames — beam present, then gone

![Reset crops](media/h2rg-bias-sweep-20261207/fig09_reset_crops.png)

**Fig. 9.** Destructive `Frame_R0001_R0001.fits`, same 200×200 crop. **Row 1 (DSub 0.50 V):** localized beam on ON, absent on OFF; ON−OFF peak **2264 ADU** at (1004, 948). Photonic box (green) sits on the shoulder of that blob (ROI medians 332.5 vs 222 ADU). **Rows 2–5:** reset planes are empty (median 0; colour scale ±0.1 ADU).

Non-zero pixel counts in the 2048×2048 reset (astropy + `BZERO=32768`):

| Session | Bias | Reset median | Non-zero pixels | Fraction |
|---------|------|--------------|-----------------|----------|
| 134040 ON | DSub 0.50 / VR 0.250 | 512 | 3 480 588 | 83 % |
| 135938 OFF | DSub 0.50 / VR 0.250 | 433 | 3 317 604 | 79 % |
| 140553–141521 | DSub 0.60 / 0.70 | 0 | ~5.8k–6.7k | **0.14–0.16 %** |
| 141928–142403 | VR 0.1953 | 0 | ~58k–59k | **1.4 %** |
| 142755–143049 | VR 0.13 | 0 | ~6.5k | **0.16 %** |

The handful of leftover pixels include saturated `65535` outliers; they are not a reset image. This is the same class of failure noted in the NOTT bias reference when `VRefMain` is wrong (all-zero resets). Here **NDR science frames stay at ~27–30 kADU**, so the array is still being read; only the **saved `_R` plane** dies after the first DSub write.

Beam 21×21 at the peak (DSub 0.50 V): **ON 1154 ADU**, **OFF 160 ADU**, difference **929 ADU** (median). Photons reach the H2RG on the reset sample when biases are at the working point.

## 10. Per-session UTR

![Per-session UTR](media/h2rg-bias-sweep-20261207/fig10_per_session_utr.png)

**Fig. 10.** Every session, ch-ref photonic ROI (blue/grey) and 10 brightest (red). No session shows a linear integrating ramp.

## 11. Reduction notes / assumptions

- CDS pedestal is **NDR1**, never `_R` (plot_uptheramp / 6 Nov / 27 Nov convention).  
- ch-ref uses `detector_qa.subtract_channel_reference_pixels` (32 outputs, 4-pixel HxRG border).  
- 10 brightest pixels are chosen **per session** on that session’s last−first photonic patch.  
- `EXPTIME=1.47528 s` is the per-NDR cadence from the MSAC header; log DIT “1,4” is the same number with a decimal comma.  
- uint16 + `BZERO=32768` handled by astropy.  
- No e⁻ conversion, no dark-current Arrhenius (single T≈41 K, heater off).  
- VReset = 0.250 V on Round 1 is **not written on those log rows**; it is the NOTT working value until `141928`.  
- Beam ON/OFF is **cold wheel**, not MSAC `ACQTYPE`.

## 12. Open points

1. **NDR ramps do not integrate** the source at any DSub/VReset tried today (same as 6 Nov UTR at ~36 K). Reset frames *do* show the source at the working bias. What MSAC / IdleMode / kTC / `GLBRESET` setting is required for photons to accumulate on NDR samples?  
2. **Reset FITS go empty after the first DSub change** (`h6002` 0.50 → 0.60 V) and stay empty when DSub is put back to 0.50 V with VReset 0.1953 or 0.13 V. Was a SIDECAR re-Init / telemetry check done after each DAC write? Did `VRefMain` (`h602C`) or the reset path drop?  
3. Round 2 log value is **0.1953 V (`8060`)**, not 0.20 V; **no dedicated 0.25 V pair** after the VReset sweep.  
4. Photonic WinMode box is **offset** from the reset-beam peak (1004, 948). Worth recentering before the next sweep.  
5. Later NDRs omit MSAC header cards — timing/bias provenance is NDR1 + the lab log only.

---
*Sources: lab log “Dec 7”; FITS under `nott-server:/data/bench_data/H2RG_ASIC/UpTheRamp/20261207*`. Metrics: ch-ref UTR as in `rebuild_nov27_chref.py` / `detector_qa.py`. Style: 6 Nov ~37 K report + 27 Nov UTR A4.*
