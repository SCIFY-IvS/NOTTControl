# H2RG UTR — Idle Mode = Do nothing (0) — 8 Dec 2026

**Instrument:** NOTT (KU Leuven)  
**Detector:** Teledyne H2RG 2048×2048 HgCdTe, 5 µm cutoff, SIDECAR ASIC (MSAC / MACIE)  
**Report date:** 8 Dec 2026  
**Data date:** 8 Dec 2026 (session folders `20261208HHMMSS`)  
**Temperature:** lab log **T = 41.6 K** at the start, **41.2 K** by the last pair; heater **off**. FITS files have **no** `DETTEMP` / `BPTEMP` cards.  
**Idle Mode:** **Do nothing (0)** (lab log; not a FITS card).  
**Units:** **ADU** only. CDS = NDR[k] − NDR[1]. **ch-ref** = per-channel HxRG reference-pixel mean subtracted from each of the 32 SIDECAR stripes **before** CDS (same reduction as 7 Dec / 27 Nov).

**Log:** [NOTT log summer 2026, tab “Dec 8”](https://docs.google.com/spreadsheets/d/1eX4ZtOr9IoqwAbDmvjxKbZjtb_nMhbsiufgB8uppWkU/edit?usp=sharing)  
**Data:** `labo@nott-server:/data/bench_data/H2RG_ASIC/UpTheRamp/20261208*` (8 folders).  
**Yesterday:** [7 Dec bias-sweep report](h2rg-bias-sweep-20261207.md) — NDR ramps **flat**; beam **only** on the working-bias reset pair; `_R` empty after DSub 0.50 → 0.60 V.

## 1. Purpose

1. Reduce today’s **up-the-ramp** open/closed pairs with **Idle Mode = Do nothing (0)**.  
2. Four log pairs: DSub **0.50 V** reset **per row**; DSub **0.50 V** reset **per frame**; DSub **0.60 V** reset per frame; DSub **0.60 V** reset per frame **+ global reset**.  
3. Ask whether Idle = Do nothing **changes yesterday’s result** (flat NDR; beam only on a valid `_R` at working bias).

## 2. Executive summary

| Observation | Result |
|-------------|--------|
| Pairing | **8/8** log rows match the eight `20261208*` folders. ON/OFF from **cold wheel Open/Closed** + `ACQTIME` / folder name. **`ACQTYPE` = 2 (Dark) on every file** — unused. |
| Idle Mode = Do nothing | **Does not make NDR ramps integrate.** Pairs 1–3 stay flat (photonic-ROI \|Δ\| ≲ 60 ADU, **r² ≤ 0.02** except one noisy OFF). Same qualitative result as 7 Dec. |
| Beam on NDR CDS | **Not detected.** ON−OFF last−first is channel structure, not a compact source (Fig. 2). |
| Beam on **reset** frames | **Yes** at DSub **0.50 V**, both reset-per-row and reset-per-frame. 21×21 at the 7 Dec peak (X=1004, Y=948): ON−OFF = **1111 ADU** (P1) and **1234 ADU** (P2). |
| DSub 0.60 V, pixel reset | `_R` **empty** again (median 0; ~0.17 % nonzero) — **same failure as yesterday**, Idle Mode did not prevent it. |
| DSub 0.60 V, **global reset** | `_R` **comes back** (full-frame median **3123 / 3127 ADU**). ON−OFF beam is only a **weak residual** (~tens of ADU), not the ~1 kADU blob of P1/P2. |
| Global-reset NDR | **N1 → N2 drop of ~1014 ADU**, then **flat** for the rest of the ramp. Same ON and OFF — **not photocurrent**. |
| `EXPTIME` | FITS card is **0.0** on every NDR1/reset. Log DIT is still **1,4 s**; slopes use yesterday’s cadence **1.47528 s/NDR**. |

Idle Mode = Do nothing (0) **does not** change the 7 Dec conclusion: photons show up on a **valid destructive reset** at DSub 0.50 V; NDR samples do **not** accumulate a MULTIACCUM ramp.

## 3. Pairing (log + headers + folders)

Log header: *“Time Msac with window open. Clock reset frame, reset per frame. Mcd and mrf files from nottControl + branch H2RG debug.”*  
Common MSAC (NDR1 / reset): **full frame**, **32 outputs**, slow mode, `ASICGAIN=8`, ramp mode, `NRESETS=1`, 100 science NDRs + one `Frame_R0001_R0001.fits`, `WARM=0`, `KTCREMOV=0`. Warm shutter **Open** on every row.

`ACQTIME` is on **NDR1 and the reset file only** (UTC). Later NDRs are 10-card FITS. Folder names are **CET (UTC+1)**.

`AMPRESET` / `GLBRESET` in FITS match the log (1 = reset once per row, 0 = once per frame; `GLBRESET=1` only on pair 4).

| Pair | Bias / reset (log) | FITS | Beam | Folder | Frame | Cold wheel | `ACQTIME` UTC | CET |
|------|--------------------|------|------|--------|-------|------------|---------------|-----|
| 1 | DSub **0.50 V** (`8100`), Idle = Do nothing, **reset per row** | `AMPRESET=1` `GLBRESET=0` | ON | `20261208143202` | 143202 | Open | 13:32:02Z | 14:32:02 |
| 1 | same | same | OFF | `20261208143458` | 143458 | Closed | 13:34:59Z | 14:34:59 |
| 2 | DSub **0.50 V**, Idle = Do nothing, **reset per frame** | `AMPRESET=0` `GLBRESET=0` | ON | `20261208143746` | 143746 | Open | 13:37:46Z | 14:37:46 |
| 2 | same | same | OFF | `20261208144035` | 144035 | Closed | 13:40:35Z | 14:40:35 |
| 3 | DSub **0.60 V** (`8130`), Idle = Do nothing, reset per frame | `AMPRESET=0` `GLBRESET=0` | ON | `20261208144420` | 144420 | Open | 13:44:21Z | 14:44:21 |
| 3 | same | same | OFF | `20261208144754` | 144754 | Closed | 13:47:54Z | 14:47:54 |
| 4 | DSub **0.60 V**, Idle = Do nothing, reset per frame, **Global reset** | `AMPRESET=0` `GLBRESET=1` | ON | `20261208145033` | 145033 | Open | 13:50:34Z | 14:50:34 |
| 4 | same | same | OFF | `20261208145316` | 145316 | Closed | 13:53:17Z | 14:53:17 |

Disk has **exactly** these eight `20261208*` sessions.

## 4. Score table (photonic ROI, ch-ref)

Photonic box: rows 950–970, cols 1010–1030. Slope from linregress on N=2…100, converted with cadence 1.47528 s. **Beam 21×21** is centred on the 7 Dec reset peak (X=1004, Y=948), not the photonic box. Δ = last − first.

| Session | Beam | Pair | NDR1 ROI | Reset ROI | Reset 21×21 | Δ ch-ref | Slope [ADU s⁻¹] | r² | `_R` nz |
|---------|------|------|----------|-----------|-------------|----------|-----------------|----|---------|
| 143202 | ON | P1 row | 28362.5 | **784** | **1731** | −12.2 | −0.048 | 0.005 | 83 % |
| 143458 | OFF | P1 row | 28272.0 | **738** | **620** | −60.9 | −0.025 | 0.002 | 82 % |
| 143746 | ON | P2 frame | 28269.5 | **748** | **1811** | −35.6 | +0.014 | 0.001 | 83 % |
| 144035 | OFF | P2 frame | 28229.0 | **669** | **577** | −8.3 | −0.024 | 0.002 | 80 % |
| 144420 | ON | P3 frame | 28049.5 | **0** | **0** | −62.0 | −0.064 | 0.017 | **0.17 %** |
| 144754 | OFF | P3 frame | 27982.5 | **0** | **0** | −37.5 | −0.164 | 0.107 | **0.17 %** |
| 145033 | ON | P4 global | 28695.0 | **2180** | 2169 | **−1012** | +0.075 | 0.014 | 99 % |
| 145316 | OFF | P4 global | 28753.0 | **2254** | 2177 | **−1025** | +0.028 | 0.002 | 99 % |

ON−OFF net slope (ADU s⁻¹): P1 **−0.022**; P2 **+0.038**; P3 **+0.100**; P4 **+0.047**. None is a credible photocurrent (noise ±20–40 ADU on P1–P3; P4 drop is common-mode).

P4 Δ ≈ −1 kADU is an **N1→N2 step** (ON N2 = −1014 ADU, then flat). Linregress on N≥2 therefore reports a near-zero slope.

Full-frame NDR1 medians [ADU]: 30167, 30120, 30063, 30059, 29770, 29752, 30343, 30388. Reset full-frame medians: **760 / 714 / 757 / 715 / 0 / 0 / 3123 / 3127**.

## 5. Science UTR — still flat

![Idle-mode UTR ramps](media/h2rg-idle-do-nothing-20261208/fig01_utr_ramps.png)

**Fig. 1.** ch-ref UTR, all four pairs. P1–P3 sit on zero. P4 (green) drops ~1 kADU at N=2, ON and OFF together, then stays there.

![Per-session UTR](media/h2rg-idle-do-nothing-20261208/fig07_per_session_utr.png)

**Fig. 7.** Per session. No rising ramp. P4 is a pedestal jump after the first sample, not integration.

![CDS maps](media/h2rg-idle-do-nothing-20261208/fig02_cds_maps.png)

**Fig. 2.** ch-ref last−first, 200×200 around the photonic chip. ON−OFF is SIDECAR striping, not a beam. P4 last−first is ~−1000 ADU everywhere (the N1→N2 step).

## 6. Pair 2 in detail (DSub 0.50 V, reset per frame)

Closest analogue to yesterday’s working-bias pair, now with Idle = Do nothing.

![Pair 2 detail](media/h2rg-idle-do-nothing-20261208/fig05_pair2_detail.png)

**Fig. 5.** NDR CDS is noise (~28.25 kADU absolute). No compact ON−OFF source.

![Pair 2 full frame](media/h2rg-idle-do-nothing-20261208/fig06_pair2_fullframe.png)

**Fig. 6.** Full-frame NDR1 and ch-ref last−first (ds×8). Same edge drop / channel pattern as 7 Dec and 27 Nov; photonic region is in the flatter interior.

## 7. Reset frames — beam at 0.50 V; empty at 0.60 V; global reset restores `_R`

![Reset crops](media/h2rg-idle-do-nothing-20261208/fig03_reset_crops.png)

**Fig. 3.** Destructive `_R`, same crop. Green = photonic box; dashed = 7 Dec beam peak. **P1 and P2:** localized beam on ON, absent on OFF (ON−OFF ~1.1–1.2 kADU in the 21×21). **P3:** empty `_R` at DSub 0.60 V. **P4:** `_R` is a real image again, with a **weak** ON−OFF residual at the beam location.

![DSub 0.60 pixel vs global](media/h2rg-idle-do-nothing-20261208/fig08_dsub06_pixel_vs_global.png)

**Fig. 8.** DSub 0.60 V only: pixel-by-pixel reset (empty) vs **global reset** (image restored). Global-reset ON−OFF shows a faint blob near the dashed box, far weaker than P1/P2.

## 8. Levels vs pair

![Levels](media/h2rg-idle-do-nothing-20261208/fig04_levels.png)

**Fig. 4.** NDR1 pedestal is ~28.3 kADU at DSub 0.50 V, ~28.0 kADU at 0.60 V (pixel reset), then **jumps to ~28.7 kADU** with global reset. Reset ROI is ~0.7 kADU at 0.50 V, **0** at 0.60 V pixel reset, **~2.2 kADU** with global reset. Net UTR slope stays ≲ 0.10 ADU s⁻¹.

## 9. Comparison with 7 Dec (working bias)

Yesterday’s baseline was DSub 0.50 V / VReset 0.250 V, Idle Mode **not** set to Do nothing (not logged as such). Today P2 is the same DSub, reset per frame, Idle = Do nothing.

| Quantity (photonic ROI unless noted) | 7 Dec ON / OFF (`134040` / `135938`) | 8 Dec P2 ON / OFF (`143746` / `144035`) |
|--------------------------------------|--------------------------------------|-----------------------------------------|
| Idle Mode | (not “Do nothing” in the log) | **Do nothing (0)** |
| NDR1 [ADU] | 27468 / 27500 | 28270 / 28229 |
| Reset ROI [ADU] | 332 / 222 | 748 / 669 |
| Reset 21×21 ON−OFF [ADU] | **929** | **1234** |
| ch-ref Δ last−first [ADU] | −30 / −16 | −36 / −8 |
| ch-ref r² | 0.004 / 0.011 | 0.001 / 0.002 |
| Rising NDR ramp? | **No** | **No** |
| Beam on NDR CDS? | **No** | **No** |
| Beam on `_R`? | **Yes** | **Yes** |
| DSub 0.60 V `_R` | Empty | Empty (until global reset) |

NDR1 is ~800 ADU higher today; reset ROI is also higher. The **science behaviour is unchanged**: flat NDR, beam on `_R` only.

## 10. Reduction notes / assumptions

- CDS pedestal is **NDR1**, never `_R`.  
- ch-ref via `detector_qa.subtract_channel_reference_pixels` (32 outputs, 4-pixel HxRG border).  
- 10 brightest pixels chosen **per session** on last−first of the photonic patch.  
- FITS `EXPTIME=0.0`; cadence **1.47528 s** taken from the 7 Dec header for the same log DIT “1,4”.  
- uint16 + `BZERO=32768` via astropy.  
- VReset is **not** in the Dec 8 log; DSub hex is. Do not assume a VReset sweep today.  
- Beam ON/OFF is **cold wheel**, not `ACQTYPE`.  
- Log note: temperature fell **41.6 → 41.2 K** during the sequence.

## 11. Open points

1. **Idle = Do nothing does not enable NDR integration.** What else is required (kTC removal, Idle ≠ 0, a different reset/read recipe)?  
2. **DSub 0.60 V still blanks `_R`** with pixel-by-pixel reset, Idle Mode notwithstanding. **Global reset restores `_R`** — was yesterday’s empty-reset sequence also pixel-reset only?  
3. Global reset puts a **~1 kADU N1→N2 drop** on the science ramp (ON and OFF). Is NDR1 still a valid CDS pedestal in that mode?  
4. Photonic WinMode box still **misses** the reset-beam peak (~15 px).  
5. `EXPTIME=0` in today’s headers — confirm whether Idle = Do nothing zeroes that card.

---
*Sources: lab log “Dec 8”; FITS under `nott-server:/data/bench_data/H2RG_ASIC/UpTheRamp/20261208*`. Reduction as 7 Dec (`detector_qa.py` ch-ref UTR).*
