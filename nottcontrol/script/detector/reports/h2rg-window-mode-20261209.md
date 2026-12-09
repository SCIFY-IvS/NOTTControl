# H2RG UTR — window mode — 8 Dec 2026

**Instrument:** NOTT (KU Leuven)  
**Detector:** Teledyne H2RG 2048×2048 HgCdTe, 5 µm cutoff, SIDECAR ASIC (MSAC / MACIE)  
**Report date:** 9 Dec 2026  
**Data date:** 8 Dec 2026, evening (after the idle-mode full-frame set)  
**Temperature:** not restated on these log rows; earlier the same afternoon **41.6 → 41.2 K**, heater off. No `DETTEMP` in FITS.  
**Units:** **ADU** only. CDS = NDR[k] − NDR[1]. **Raw only** — WinMode has no HxRG ref border, so no ch-ref.

**Log:** [NOTT log summer 2026, tab “Dec 8”](https://docs.google.com/spreadsheets/d/1eX4ZtOr9IoqwAbDmvjxKbZjtb_nMhbsiufgB8uppWkU/edit?usp=sharing) (no Dec 9 H2RG tab)  
**Data:** `labo@nott-server:/data/bench_data/H2RG_ASIC/UpTheRamp/20261208165743` and `…165953`  
**Earlier the same day:** [Idle Mode = Do nothing](h2rg-idle-do-nothing-20261208.md) — full-frame NDR **flat**; beam **only** on a valid `_R` at DSub **0.50 V**.

## 1. Purpose

Reduce the **window-mode** open/closed UTR pair and compare with that full-frame result.

## 2. Executive summary

| Observation | Result |
|-------------|--------|
| Pairing | **2/2** log rows (`165743` closed, `165953` open) match the two folders after `20261208145316`. ON/OFF from **cold wheel** + `ACQTIME`. **`ACQTYPE` = 2 (Dark) on both** — unused. |
| WinMode | **Confirmed.** `FRMMODE=1`, shape **128×128**, `XSTART/XSTOP=960/1087`, `YSTART/YSTOP=900/1027` — same box as the log and as 27 Nov WinMode. |
| Science UTR | **No rising beam ramp.** After a ~50–150 ADU rise in the first ~20 samples, both ON and OFF **drift down** (~−0.13 ADU/frame; r² ≈ 0.5–0.6 on that slow decay). ON−OFF last−first is a ~50 ADU offset, not a compact source. |
| Beam on NDR CDS | **Not detected.** |
| Beam on **reset** | **No.** `_R` is **empty** for both (median 0; 36/16384 pixels nonzero). Unlike full-frame DSub 0.50 V, WinMode does not show the source on the reset plane. |
| NDR1 level | Window median **26858 ADU** closed vs **26574 ADU** open (−284 ADU). Open is **fainter**, not brighter. |

**Headline:** Window mode does **not** fix the UTR: NDR still does not integrate the beam, and `_R` is empty so the beam is not visible on reset either.

## 3. Pairing

Log: 500 reads, 1 reset, Size **Window**, DIT **0,17** s, window “centered on the beam (960, 1087), (900, 1027)”. Warm shutter Open. DSub / Idle Mode **not** restated on these rows (last logged full-frame state was DSub 0.60 V + global reset at 14:50 CET).

| Beam | Folder | Frame | Cold wheel | `ACQTIME` UTC | CET | FITS |
|------|--------|-------|------------|---------------|-----|------|
| OFF | `20261208165743` | 165743 | Closed | 15:57:43Z | 16:57:43 | `FRMMODE=1` 128×128 |
| ON | `20261208165953` | 165953 | Open | 15:59:53Z | 16:59:53 | `FRMMODE=1` 128×128 |

`EXPTIME=0.0` (same as the idle-mode set). Cadence taken as **0.17 s/NDR** from the log; 500 samples ≈ 85 s. `AMPRESET=0`, `GLBRESET=0`, `ASICGAIN=8`, `NRESETS=1`, `NOUTPUTS=32`. No later `20261209*` folders on disk.

## 4. Scores (full 128×128 window, raw)

| Session | Beam | NDR1 med | NDR500 med | Δ last−first | Slope [ADU/frame] | r² | 10-bri Δ | Reset med | `_R` nz |
|---------|------|----------|------------|--------------|-------------------|----|----------|-----------|---------|
| 165743 | OFF | 26858 | 26856 | **−4** | −0.129 | 0.62 | +78 | **0** | 36 (0.22 %) |
| 165953 | ON | 26574 | 26629 | **+53** | −0.108 | 0.51 | +142 | **0** | 36 (0.22 %) |

Net ON−OFF slope ≈ **+0.13 ADU s⁻¹** (~11 ADU over the ramp) — not a photocurrent. Center 5×5 tracks the window median.

## 5. UTR and CDS

![WinMode UTR](media/h2rg-window-mode-20261209/fig01_utr_ramps.png)

**Fig. 1.** Raw UTR. Early bump then a **shared downward drift** on ON and OFF. 10-brightest sit higher but have the same shape.

![WinMode CDS](media/h2rg-window-mode-20261209/fig02_cds_maps.png)

**Fig. 2.** Last−first of the delivered window. Vertical gradient (brighter bottom); ON−OFF is a smooth ~50 ADU offset, **no compact beam**.

## 6. Reset frames

![WinMode reset](media/h2rg-window-mode-20261209/fig03_reset.png)

**Fig. 3.** Destructive `_R` is empty on both (a handful of saturated outliers). **No beam** — contrast with full-frame DSub 0.50 V, where `_R` ON−OFF was ~1 kADU at (X=1004, Y=948), which sits **inside** this window (X 960–1087, Y 900–1027).

## 7. NDR1 pair

![Pair detail](media/h2rg-window-mode-20261209/fig04_pair_detail.png)

**Fig. 4.** NDR1 images look similar; ON−OFF of NDR1 is channel banding at **−240 to −340 ADU** (open fainter). Absolute pedestal ~26.6–26.9 kADU, slowly falling.

## 7. Versus full-frame (7–8 Dec)

| | Full-frame DSub 0.50 V | This WinMode pair |
|--|------------------------|-------------------|
| NDR rising with beam? | **No** (flat, r² ≲ 0.04) | **No** (slow decay, same ON/OFF) |
| Beam on NDR CDS? | **No** | **No** |
| Beam on `_R`? | **Yes** (~0.9–1.2 kADU in 21×21) | **No** (`_R` empty) |
| Delivered size | 2048×2048 | **128×128** on the beam |

Windowing onto the source does **not** make NDR samples integrate. It also **removes** the one place the beam was visible (a valid full-frame reset).

## 8. Notes

- No ch-ref (no ref-pixel border).  
- CDS pedestal is NDR1; `_R` is not used as a pedestal.  
- DSub / Idle Mode not logged for this pair — do not assume 0.50 V. Empty `_R` matches the 8 Dec **pixel-reset DSub 0.60 V** behaviour, but that is not stated here.  
- `EXPTIME=0` in FITS; DIT from the log only.

---
*Sources: lab log “Dec 8” window rows; FITS `20261208165743` / `20261208165953`. Style as 7–8 Dec UTR reports.*
