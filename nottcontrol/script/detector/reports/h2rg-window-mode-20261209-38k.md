# H2RG UTR — window mode, reset-mode sweep — 9 Dec 2026 (38 K)

**Instrument:** NOTT (KU Leuven)  
**Detector:** Teledyne H2RG 2048×2048 HgCdTe, 5 µm cutoff, SIDECAR ASIC (MSAC / MACIE)  
**Report date:** 9 Dec 2026  
**Data date:** 9 Dec 2026, morning reset-mode sweep, **VRefMain 0x8210**, enhanced-clocking pairs, then **normal-clocking retakes**  
**Temperature:** lab log **T = 38 K** (later row **39 K**). FITS files have **no** `DETTEMP`. Heater column empty.  
**Units:** **ADU** only. CDS = NDR[k] − NDR[1]. **Raw only** — WinMode has no HxRG ref border, so no ch-ref.

**Log:** [NOTT log summer 2026, tab “Dec 9”](https://docs.google.com/spreadsheets/d/1eX4ZtOr9IoqwAbDmvjxKbZjtb_nMhbsiufgB8uppWkU/edit?usp=sharing)  
**Data:** `labo@nott-server:/data/bench_data/H2RG_ASIC/UpTheRamp/20261209*` (20 folders).  
**Yesterday evening:** [8 Dec WinMode pair](h2rg-window-mode-20261209.md) — NDR **did not integrate**; `_R` **empty**.  
**Full-frame reference:** [8 Dec Idle = Do nothing](h2rg-idle-do-nothing-20261208.md) — NDR **flat**; beam **only** on a valid `_R` at DSub **0.50 V**.  
**0x8210 detail:** [VRefMain h602C = 0x8210](h2rg-vrefmain-8210-20261209.md).

`VRefMain` is **not** a FITS card. The h2rg-debug file `HxRG_Teledyne.mcd` still has **`602c 8400`**. The 0x8210 data are a **manual** write (log: `VRefMAIN=8210!!`).

## 1. Purpose

1. Reduce today’s **window-mode** open/closed UTRs through several **IdleMode / ASIC reset** combinations, plus the morning **10-ramp** pair.  
2. Ask whether 38 K or a different reset mode makes NDR integrate, or restores the compact beam on `_R`.  
3. Then reduce the late-morning **VRefMain h602C = 0x8210** open/closed pair (plus 10 Open ramps): since DSub left 0.50 V, `_R` has been empty (median 0). A valid reset has a **bias pedestal** (7 Dec full-frame DSub 0.50 V: **512 / 433 ADU**) and showed the beam.  
4. Then reduce the **Idle=DoNothing + enhanced clocking** 10-ramp open/closed pair (still at 0x8210).  
5. Then reduce the **Idle=ResetPerFrame + enhanced clocking** 10-ramp open/closed pair.  
6. After a log correction, reduce the **normal-clocking retakes** (`CLOCKING=0`).

## 2. Executive summary

| Observation | Result |
|-------------|--------|
| Pairing | **20/20** log rows match the twenty `20261209*` folders. ON/OFF from **cold wheel** + `ACQTIME`. **`ACQTYPE` = 2 (Dark) on every file** — unused. |
| WinMode | **Confirmed on all 20.** `FRMMODE=1`, **128×128**, `XSTART/XSTOP=960/1087`, `YSTART/YSTOP=900/1027`. |
| `CLOCKING` FITS | **Not log-only.** `CLOCKING=0` = Normal, `CLOCKING=1` = Enhanced. Matches the log labels on every 9 Dec folder. IdleMode is still log-only. |
| Morning reset cards | `NRESETS=1`, `GLBRESET=0`. `AMPRESET=0` (per frame) except pair **D** (`AMPRESET=1`, per row). IdleMode is **log-only**. |
| Morning science UTR | **No rising beam ramp** in any IdleMode / AMPRESET combination. Pairs A–D all **drift down** (Δ last−first **−4 to −112 ADU**). |
| Morning beam on NDR CDS | **Not detected.** Pair D shows **horizontal row stripes** (per-row reset), not a compact source. |
| Morning beam on **reset** | **No compact beam.** `_R` median **0**; 21×21 at the 7 Dec peak (window Y=48, X=44) is **0**. Sparse salt-and-pepper only. |
| Morning 10 ramps | **`20261209094119` (ON)** / **`20261209094445` (OFF)** — last−first scatters **≈ −40 to +80 ADU**, mean near zero. |
| 0x8210 control (loaded **0x8400**) | `100413` Closed, Idle=ResetperFrame, “Normal clocking”. `_R` still **empty** (median **0**; 6/16384 nonzero). NDR1 **26582 ADU**. |
| 0x8210 reset pedestal | **Restored.** Closed **13364 ADU**, Open **13239 ADU**, **100 %** of pixels nonzero. 10-ramp Open stays **~13.0 kADU** on every `_R`. |
| 0x8210 compact beam | **No.** 21×21 ON−OFF = **−152 ADU** (vertical gradient, not a blob). |
| 0x8210 NDR | **Still flat.** Last−first **−6 / −64 ADU**; 10 Open ramps scatter **−74 to +13 ADU**. NDR1 jumps **26.6 → 45.8 kADU** then stays there. |
| DoNothing + enhanced clocking | **`103844` Open / `104200` Closed**, 10×100 NDR, VRefMain still **0x8210**. `_R` still filled: **16434 / 16202 ADU** (R1). Compact beam **no**. NDR **still not integrating**: **only R1** steps ~+105 ADU then flattens (OFF more than ON); ramps 2–10 scatter around 0. |
| ResetPerFrame + enhanced | **`105912` Open / `105515` Closed**, `CLOCKING=1`, 10×100 NDR. `_R` still **~16.4 kADU**. Compact beam **no**. **R1 step is gone**. |
| Log correction | `105912` notes originally said “Same but closed”; cold wheel was **Open**. Sheet now says “Same but open”. Pairing already used the cold wheel. |
| Normal-clocking retakes | **`111933` Open** (`CLOCKING=0`, `NRESETS=1`, 10×100) and **`112240` Open** (`CLOCKING=0`, `NRESETS=10`, Idle=DoNothing). **No new Closed.** ON−OFF vs earlier Closed Normal `102501`. `_R` back to **~13.1 kADU** (not 16.4). NDR **flat** (R1 Δ **−38 / −2 ADU**, r² **0.05 / 0.02**). Compact beam **no** (21×21 vs `102501`: **−296 / −192 ADU**). |

**Headline:** Normal-clocking retakes (`CLOCKING=0`) restore the **~13.1 kADU** 0x8210 pedestal; NDR is **still flat**, still **no compact beam**. Both new folders are **Open**.

## 3. Pairing (morning reset-mode sweep)

Log header: *“Time Msac with window open. Clock reset frame, reset per frame…”* Notes column: **Temperature at 38K today**. Window “centered on the beam (960, 1087), (900, 1027)”. Warm shutter **Open**. DIT **0,17** s. DSub **not** restated.

Open/closed were **not** taken as immediate sequential pairs. Pairing is by **IdleMode (log) + ASIC reset (`AMPRESET`)** and cold wheel.

`ACQTIME` is on NDR1 and `_R` (UTC). Folder names are **CET (UTC+1)**.

| Pair | IdleMode (log) | ASIC (log / FITS) | Beam | Folder | Frame | Cold wheel | `ACQTIME` UTC | CET |
|------|----------------|-------------------|------|--------|-------|------------|---------------|-----|
| A | DoNothing | per frame `AMPRESET=0` `GLBRESET=0` | ON | `20261209091512` | 091512 | Open | 08:15:12Z | 09:15:12 |
| A | DoNothing† | per frame `AMPRESET=0` `GLBRESET=0` | OFF | `20261209091848` | 091848 | Closed | 08:18:49Z | 09:18:49 |
| B | ResetperFrame | per frame `AMPRESET=0` `GLBRESET=0` | OFF | `20261209092052` | 092052 | Closed | 08:20:52Z | 09:20:52 |
| B | ResetperFrame | per frame `AMPRESET=0` `GLBRESET=0` | ON | `20261209093536` | 093536 | Open | 08:35:37Z | 09:35:37 |
| C | ResetperRead | per frame `AMPRESET=0` `GLBRESET=0` | OFF | `20261209092740` | 092740 | Closed | 08:27:40Z | 09:27:40 |
| C | ResetperRead | per frame `AMPRESET=0` `GLBRESET=0` | ON | `20261209093922` | 093922 | Open | 08:39:22Z | 09:39:22 |
| D | ResetperRead | **per row** `AMPRESET=1` `GLBRESET=0` | OFF | `20261209093035` | 093035 | Closed | 08:30:35Z | 09:30:35 |
| D | ResetperRead | **per row** `AMPRESET=1` `GLBRESET=0` | ON | `20261209093356` | 093356 | Open | 08:33:56Z | 09:33:56 |
| E | DoNothing | per frame `AMPRESET=0` `GLBRESET=0` **10 ramps** | ON | `20261209094119` | 094119 | Open | 08:41:19Z | 09:41:19 |
| E | DoNothing | per frame `AMPRESET=0` `GLBRESET=0` **10 ramps** | OFF | `20261209094445` | 094445 | Closed | 08:44:45Z | 09:44:45 |

† IdleMode not restated on the 091848 row; `AMPRESET` matches 091512 and the next row explicitly switches to ResetperFrame.

`EXPTIME=0.0`. Cadence **0.17 s/NDR** from the log. `NRESETS=1`, `ASICGAIN=8`, `NOUTPUTS=32`. Pair E: ten `Frame_R000k_R0001.fits` + 100 NDR per ramp (`k=1…10`).

## 4. Scores (morning; full 128×128 window, raw; pair E = ramp 1)

Slope from linregress on N=2…last, 0.17 s/NDR. Beam 21×21 is the 7 Dec reset peak mapped into the window: full-frame (X=1004, Y=948) → window (X=44, Y=48). Δ = last − first.

| Session | Beam | Pair | NDR1 med | Δ win | Slope [ADU s⁻¹] | r² | Reset med | `_R` nz | Reset 21×21 |
|---------|------|------|----------|-------|-----------------|----|-----------|---------|-------------|
| 091512 | ON | A | 27292 | **−99** | −2.13 | 0.94 | **0** | 38 % | **0** |
| 091848 | OFF | A | 26779 | **−27** | −1.05 | 0.80 | **0** | 8.6 % | **0** |
| 093536 | ON | B | 26660 | **−79** | −0.16 | 0.08 | **0** | 7.1 % | **0** |
| 092052 | OFF | B | 26808 | **−112** | −0.67 | 0.65 | **0** | 12 % | **0** |
| 093922 | ON | C | 26550 | **−41** | −0.09 | 0.03 | **0** | 4.3 % | **0** |
| 092740 | OFF | C | 26761 | **−101** | −0.35 | 0.35 | **0** | 10 % | **0** |
| 093356 | ON | D | 26671 | **−42** | −0.03 | 0.01 | **0** | 7.4 % | **0** |
| 093035 | OFF | D | 26586 | **−4** | −0.19 | 0.24 | **0** | 4.1 % | **0** |
| 094119 R1 | ON | E | 26572 | **+80** | +0.22 | 0.01 | **0** | 3.9 % | **0** |
| 094445 R1 | OFF | E | 26375 | **+24** | +0.29 | 0.01 | **0** | 1.6 % | **0** |

ON−OFF of Δ win: A **−72**; B **+33**; C **+60**; D **−38** ADU — not a photocurrent (and the 21×21 tracks the window median). Pair A’s high r² is a **shared downward drift**, present on OFF as well.

## 5. Science UTR and CDS (morning)

![UTR pairs A–D](media/h2rg-window-mode-20261209-38k/fig01_utr_ramps.png)

**Fig. 1.** Raw UTR, 500 NDR. No IdleMode / AMPRESET combination produces a rising ON ramp. Pair A falls ~100 ADU (ON) / ~30 ADU (OFF) after an early bump. B–D are noisy and mostly negative. The 21×21 on the 7 Dec peak follows the window, not a source.

![CDS ON−OFF](media/h2rg-window-mode-20261209-38k/fig02_cds_maps.png)

**Fig. 2.** Last−first ON − OFF. Smooth offsets of order ±50–100 ADU; **no compact beam** at the yellow +. Pair D is **row-striped** (`AMPRESET=1`).

![Pair A detail](media/h2rg-window-mode-20261209-38k/fig05_pairA_detail.png)

**Fig. 5.** Pair A (same IdleMode as yesterday evening’s WinMode pair). NDR1 looks similar ON/OFF; ON−OFF of NDR1 is channel structure at ~+500 ADU (open **brighter** in pedestal today, opposite to 8 Dec). Absolute pedestal still slowly falling.

![Scores](media/h2rg-window-mode-20261209-38k/fig08_scores.png)

**Fig. 8.** Net last−first is **negative** on every 500-NDR session. Reset 21×21 median is **identically 0**.

## 6. Reset frames (morning)

![Reset A and D](media/h2rg-window-mode-20261209-38k/fig03_reset.png)

**Fig. 3.** Destructive `_R`: median 0; sparse saturated outliers, **no compact source**. Pair A ON has more nonzero pixels (6281 vs 1410) but they are salt-and-pepper, not the ~1 kADU blob of full-frame DSub 0.50 V.

![Reset ON−OFF A–D](media/h2rg-window-mode-20261209-38k/fig04_reset_onoff.png)

**Fig. 4.** Reset ON − OFF for all four modes. 21×21 Δ = **0 ADU**. Contrast: full-frame DSub 0.50 V was **~0.9–1.2 kADU** at this same pixel, which **sits inside** the window.

## 7. Repeated ramps (pair E, morning)

Folders **`20261209094119`** (open) and **`20261209094445`** (closed). Log: IdleMode=DoNothing, ASIC reset per frame, **10 ramps**, 100 reads. Disk: `R0001`…`R0010`, 100 NDR + one `_R` per ramp. `NRESETS=1` is per ramp.

![10 ramps](media/h2rg-window-mode-20261209-38k/fig06_repeated_ramps.png)

**Fig. 6.** Ten overlays. ON R1 last−first = **+80 ADU** then the rest scatter **−40 to +40**; OFF the same. Mean Δ win ≈ **+13 ADU** (ON) / **−0.2 ADU** (OFF) over 100 samples (~17 s) — not a stable photocurrent.

![10-ramp resets](media/h2rg-window-mode-20261209-38k/fig07_repeated_resets.png)

**Fig. 7.** Every ramp `_R` still median 0, no compact beam; ON has a few more hot pixels than OFF.

## 8. VRefMain h602C = 0x8210 (late morning)

Four folders after `20261209094445`. IdleMode=ResetperFrame, ASIC reset per frame, 100 NDR, same 128×128 window. `AMPRESET=0` `GLBRESET=0` `NRESETS=1`. FITS **`CLOCKING=0`** (Normal), matching the log.

| Role | VRefMain (log) | Beam | Folder | Frame | Cold wheel | `ACQTIME` UTC | CET |
|------|----------------|------|--------|-------|------------|---------------|-----|
| Control | loaded mcd **0x8400** | OFF | `20261209100413` | 100413 | Closed | 09:04:13Z | 10:04:13 |
| Pair | **0x8210** | OFF | `20261209102501` | 102501 | Closed | 09:25:01Z | 10:25:01 |
| Pair | **0x8210** | ON | `20261209102642` | 102642 | Open | 09:26:43Z | 10:26:43 |
| 10 ramps | **0x8210** | ON | `20261209102727` | 102727 | Open | 09:27:28Z | 10:27:28 |

No Closed 10-ramp at 0x8210.

| Session | Role | Beam | NDR1 med | Δ win | Slope [ADU s⁻¹] | r² | Reset med | `_R` nz | Reset 21×21 |
|---------|------|------|----------|-------|-----------------|----|-----------|---------|-------------|
| 100413 | ctrl 0x8400 | OFF | 26582 | **−46** | +0.25 | 0.01 | **0** | 0.04 % | **0** |
| 102501 | 0x8210 | OFF | 45811 | **−6** | +0.94 | 0.10 | **13364** | **100 %** | **13325** |
| 102642 | 0x8210 | ON | 45706 | **−64** | −0.35 | 0.02 | **13239** | **100 %** | **13173** |
| 102727 R1 | 0x8210 10× | ON | 45654 | **−66** | +0.30 | 0.01 | **13154** | **100 %** | **13058** |

Control at the loaded **0x8400** is still empty `_R`. **0x8210 restores a filled reset image (~13.3 kADU, 100 % nz).** 7 Dec valid full-frame `_R` was **512 / 433 ADU** — a different analog zero, but both are real pedestals, not empty planes. ON is slightly **fainter** than OFF on NDR1 (−106 ADU) and `_R` (−125 ADU).

![0x8210 UTR](media/h2rg-vrefmain-8210-20261209/fig01_utr_ramps.png)

**Fig. 9.** CDS ramps sit around −20 to −100 ADU, ON and OFF together — **NDR still does not integrate**. Absolute NDR jumps **26.6 → 45.8 kADU** when 0x8210 is applied, then stays flat.

![0x8210 CDS](media/h2rg-vrefmain-8210-20261209/fig02_cds_maps.png)

**Fig. 10.** Last−first is a banded offset, **no compact beam**. ON−OFF of CDS is ~−50 ADU across the window.

![0x8210 pair](media/h2rg-vrefmain-8210-20261209/fig04_pair_detail.png)

**Fig. 11.** NDR1 looks like a real image at ~46 kADU. Reset-pedestal bars: control **0**, 0x8210 Closed/Open **~13.3 kADU**.

![0x8210 reset](media/h2rg-vrefmain-8210-20261209/fig03_reset.png)

**Fig. 12.** Control `_R` empty. 0x8210 `_R` is a full 128×128 with a ~13 kADU floor. ON − OFF is a **smooth vertical gradient** (21×21 Δ = **−152 ADU**). Not the ~1 kADU compact blob of 7 Dec DSub 0.50 V at this same pixel.

![0x8210 10 ramps](media/h2rg-vrefmain-8210-20261209/fig05_repeated_ramps.png)

**Fig. 13.** Open only (`20261209102727`). Reset median **stays ~13.0 kADU** on R1–R10. NDR last−first **scatters around zero** (mean ≈ −17 ADU / 100 samples).

**0x8210 fixes the empty-reset failure.** It does **not** put photons on `_R` or make MULTIACCUM integrate.

## 9. Idle=DoNothing + enhanced clocking (still 0x8210)

Log: *“Same with IdleMode=DoNothing and back to enhanced clocking”* then *“Same but closed.”* VRefMain **not restated** — still the 0x8210 write. FITS **`CLOCKING=1`**. 100 reads, 10 ramps on disk. `FRMMODE=1` `AMPRESET=0` `GLBRESET=0` `NRESETS=1`.

| Role | IdleMode (log) | Clocking (log) | Beam | Folder | Frame | Cold wheel | `ACQTIME` UTC | CET |
|------|----------------|----------------|------|--------|-------|------------|---------------|-----|
| 10 ramps | DoNothing | enhanced | ON | `20261209103844` | 103844 | Open | 09:38:45Z | 10:38:45 |
| 10 ramps | DoNothing | enhanced | OFF | `20261209104200` | 104200 | Closed | 09:42:00Z | 10:42:00 |

This is the Closed 10-ramp pair that the 0x8210 set lacked.

| Session | Beam | NDR1 med | Δ win R1 | Slope R1 [ADU s⁻¹] | r² | Reset med R1 | Reset 21×21 | Mean Δ win R1–10 | Mean `_R` |
|---------|------|----------|----------|--------------------|----|--------------|-------------|------------------|-----------|
| 103844 | ON | 45701 | **+85** | +0.74 | 0.04 | **16434** | **16328** | **+3.4** | **16567** |
| 104200 | OFF | 45545 | **+134** | +1.67 | 0.21 | **16202** | **16038** | **+9.6** | **16342** |

**What changed vs 0x8210 (ResetperFrame + Normal clocking):**

| | 0x8210 pair (`102501`/`102642`) | This pair (`103844`/`104200`) |
|--|--------------------------------|-------------------------------|
| IdleMode / clocking | ResetperFrame + Normal | **DoNothing + enhanced** |
| 10-ramp Closed? | No (Open only) | **Yes** |
| `_R` median | **13.3 kADU** | **~16.4 kADU** (R1); mean **~16.5 kADU** |
| NDR1 | **~45.8 kADU** | **~45.7 kADU** (unchanged) |
| Compact beam on `_R`? | No (−152 ADU gradient) | **No** (+290 ADU 21×21; whole-window +232 ADU — a floor offset, not a ~1 kADU blob) |
| NDR integrating? | No (last−first −6 / −64) | **No** (R1 both step up then flatten; OFF rises **more**; later ramps scatter around 0) |

![Enhanced UTR](media/h2rg-window-mode-20261209-38k/fig09_enhanced_utr.png)

**Fig. 14.** Ramp 1: both ON and OFF jump ~80–130 ADU in the first ~15 samples then sit there. OFF is **higher**. Absolute NDR stays at the 0x8210 **~45.7 kADU** floor.

![Enhanced CDS](media/h2rg-window-mode-20261209-38k/fig10_enhanced_cds.png)

**Fig. 15.** Last−first of ramp 1 is a banded ~50–150 ADU offset, **no compact beam**. ON − OFF of CDS is negative (OFF rose more).

![Enhanced reset](media/h2rg-window-mode-20261209-38k/fig11_enhanced_reset.png)

**Fig. 16.** `_R` is a filled image at **~16.2–16.4 kADU** (higher than 13.3 kADU). ON − OFF is a **+200–300 ADU floor** with some right-side structure; the yellow + is **not** the compact 7 Dec blob.

![Enhanced 10 ramps](media/h2rg-window-mode-20261209-38k/fig12_enhanced_ramps.png)

**Fig. 17.** Ten Open and ten Closed ramps. Only R1 shows the early step (both wheels). Ramps 2–10 scatter **≈ −40 to +30 ADU**. Not a photocurrent.

![Enhanced first 15](media/h2rg-window-mode-20261209-38k/fig13_first15.png)

**Fig. 17 (first 15).** Zoom of the same DoNothing pair: **only R1** steps ~+105 ADU by N=15, then flattens. Ramps 2–10 stay near zero. ResetPerFrame removes this (Fig. 22).

Enhanced clocking + DoNothing **does not** make NDR integrate. It **does** keep (and slightly raise) the 0x8210 reset pedestal.

## 10. Idle=ResetPerFrame + enhanced clocking

Log: *“Same with IdleMode=ResetperFrame and enhanced clocking”* (`105515`, cold wheel **Closed**), then `105912` cold wheel **Open**. Notes on `105912` originally said “Same but closed”; the sheet now says “Same but open” (the log mistake). Pairing always used the cold-wheel column + `ACQTIME`. FITS `CLOCKING=1`. VRefMain not restated (still 0x8210). 10 ramps × 100 NDR. `FRMMODE=1` `AMPRESET=0` `GLBRESET=0` `NRESETS=1`.

| Role | IdleMode (log) | Clocking (log) | Beam | Folder | Frame | Cold wheel | `ACQTIME` UTC | CET |
|------|----------------|----------------|------|--------|-------|------------|---------------|-----|
| 10 ramps | ResetPerFrame | enhanced | OFF | `20261209105515` | 105515 | Closed | 09:55:16Z | 10:55:16 |
| 10 ramps | ResetPerFrame | enhanced | ON | `20261209105912` | 105912 | Open | 09:59:12Z | 10:59:12 |

| Session | Beam | NDR1 med | Δ win R1 | Slope R1 [ADU s⁻¹] | r² | Reset med R1 | Reset 21×21 | Mean Δ win R1–10 | Mean `_R` |
|---------|------|----------|----------|--------------------|----|--------------|-------------|------------------|-----------|
| 105912 | ON | 45641 | **+6** | +0.21 | 0.00 | **16481** | **16378** | **+1.8** | **16395** |
| 105515 | OFF | 45662 | **0** | −0.18 | 0.00 | **16418** | **16305** | **+3.4** | **16368** |

**What changed vs DoNothing + enhanced (`103844` / `104200`):**

| | DoNothing + enhanced | ResetPerFrame + enhanced |
|--|----------------------|--------------------------|
| IdleMode / clocking | DoNothing + enhanced | **ResetPerFrame + enhanced** |
| `_R` median | **~16.4 kADU** | **~16.4 kADU** (unchanged) |
| NDR1 | **~45.7 kADU** | **~45.6 kADU** (unchanged) |
| Compact beam on `_R`? | No (+290 ADU floor) | **No** (+73 ADU) |
| Ramp-1 early step? | **Yes** (~+105 ADU by N=15, ON and OFF) | **No** — first 15 samples stay in ~±40 ADU for **all 10 ramps** |
| NDR integrating? | No (R1 step then flat; later ramps scatter) | **No** (all ramps scatter around 0) |

![RPF UTR](media/h2rg-window-mode-20261209-38k/fig18_rpf_utr.png)

**Fig. 18.** Ramp 1 CDS is **noise around zero** (±40 ADU). Absolute NDR stays at **~45.6 kADU**. No early step.

![RPF CDS](media/h2rg-window-mode-20261209-38k/fig19_rpf_cds.png)

**Fig. 19.** Last−first is a weak banded offset, **no compact beam**.

![RPF reset](media/h2rg-window-mode-20261209-38k/fig20_rpf_reset.png)

**Fig. 20.** `_R` still a filled ~16.4 kADU image. ON − OFF 21×21 = **+73 ADU** — not the 7 Dec blob.

![RPF 10 ramps](media/h2rg-window-mode-20261209-38k/fig21_rpf_ramps.png)

**Fig. 21.** All ten Open and Closed ramps overlay near zero. Mean last−first **+2 / +3 ADU**.

![RPF first 15](media/h2rg-window-mode-20261209-38k/fig22_rpf_first15.png)

**Fig. 22.** First 15 NDR, every ramp. Contrast with Fig. 17 (first 15) of the DoNothing pair: **no ramp repeats the ~+105 ADU R1 step**.

ResetPerFrame + enhanced **does not** make NDR integrate. It **does** drop the DoNothing R1 settling step while keeping the ~16.4 kADU reset pedestal.

## 11. Versus 8 Dec WinMode and full-frame DSub 0.50 V

| | Full-frame DSub 0.50 V (7–8 Dec) | 0x8210 Normal | DoNothing enhanced | ResetPerFrame enhanced | Normal retake `111933` |
|--|----------------------------------|---------------|--------------------|------------------------|------------------------|
| `CLOCKING` | — | **0** | **1** | **1** | **0** |
| NDR rising with beam? | **No** | **No** | **No** | **No** | **No** |
| `_R` median | **512 / 433 ADU** | **13364 / 13239** | **16434 / 16202** | **16481 / 16418** | **13144** (Open) |
| Compact beam on `_R`? | **Yes** (~0.9–1.2 kADU) | **No** | **No** | **No** | **No** |
| R1 early step? | — | No | **Yes** (~+105 ADU) | **No** | **No** |

Lowering VRefMain to **0x8210** restores a reset pedestal. **Enhanced clocking (`CLOCKING=1`) raises it to ~16.4 kADU**; switching back to Normal (`CLOCKING=0`) returns **~13.1 kADU**. Idle=DoNothing + enhanced adds a one-ramp settling step. None of these makes NDR integrate or puts a compact beam on `_R`.

## 12. Normal-clocking retakes (`CLOCKING=0`)

Denis corrected the log (`105912` notes) and retook with **Normal clocking**. FITS `CLOCKING=0` on both new folders, same as the earlier 0x8210 pair (`102501`/`102642`/`102727`).

| Role | IdleMode (log) | `CLOCKING` | `NRESETS` | Beam | Folder | Frame | Cold wheel | `ACQTIME` UTC | CET |
|------|----------------|------------|-----------|------|--------|-------|------------|---------------|-----|
| 10 ramps | not restated (last was ResetPerFrame) | **0** | 1 | ON | `20261209111933` | 111933 | **Open** | 10:19:33Z | 11:19:33 |
| 10 ramps | DoNothing | **0** | **10** | ON | `20261209112240` | 112240 | **Open** | 10:22:41Z | 11:22:41 |
| Earlier Closed | ResetPerFrame | **0** | 1 | OFF | `20261209102501` | 102501 | Closed | 09:25:01Z | 10:25:01 |

The log lists **both retakes as Open**. There is **no new Closed** folder. ON−OFF uses `102501` (last Closed, same `CLOCKING=0`, still 0x8210). Warm shutter Open. `FRMMODE=1` `AMPRESET=0` `GLBRESET=0`.

| Session | Beam | NDR1 med | Δ win R1 | Slope R1 [ADU s⁻¹] | r² | Reset med R1 | Reset 21×21 | Mean Δ win | Mean `_R` |
|---------|------|----------|----------|--------------------|----|--------------|-------------|------------|-----------|
| 111933 | ON | 45659 | **−38** | −0.62 | 0.05 | **13144** | **13029** | **−16.3** | **13059** |
| 112240 | ON | 45732 | **−2** | +0.38 | 0.02 | **13277** (_R10) | **13133** | **+5.7** | **13264** |
| 102501 | OFF | 45811 | **−6** | +0.94 | 0.10 | **13364** | **13325** | — | — |
| 102727 | ON | 45654 | **−66** | +0.30 | 0.01 | **13154** | **13058** | **−16.6** | **12998** |

`111933` **repeats** `102727` (Open, Normal, `NRESETS=1`, 10 ramps): `_R` **13144 vs 13154**, NDR1 **45659 vs 45654**.

| | Enhanced DoNothing `103844` | This Normal `111933` / `112240` |
|--|-----------------------------|----------------------------------|
| `CLOCKING` | **1** | **0** |
| `_R` median | **~16.4 kADU** | **~13.1 kADU** (back to 0x8210 Normal) |
| R1 early step? | **Yes** (~+105 ADU) | **No** (first 15 within ~±60 ADU) |
| NDR integrating? | No | **No** (mean last−first **−16 / +6 ADU**) |
| Compact beam ON−OFF? | No | **No** (vs `102501`: 21×21 **−296 / −192 ADU**; Open is fainter) |

On `112240`, ten reset frames on ramp 1 go **13072 → 13277 ADU** (+205). The 21×21 stays ~13.1 kADU. Extra resets do **not** put the 7 Dec blob on `_R`.

![Normal UTR](media/h2rg-window-mode-20261209-38k/fig23_normal_utr.png)

**Fig. 23.** Ramp 1 CDS is noise around zero. Absolute NDR stays at **~45.7 kADU**. No enhanced-style R1 step.

![Normal CDS](media/h2rg-window-mode-20261209-38k/fig24_normal_cds.png)

**Fig. 24.** Last−first maps: banded offset, **no compact beam**.

![Normal reset](media/h2rg-window-mode-20261209-38k/fig25_normal_reset.png)

**Fig. 25.** `_R` filled at **~13.1–13.3 kADU**. ON − Closed `102501` is a **negative floor** (Open fainter), not a ~1 kADU blob.

![Normal 10 ramps](media/h2rg-window-mode-20261209-38k/fig26_normal_ramps.png)

**Fig. 26.** All 10 Open ramps scatter around zero (mean Δ **−16 / +6 ADU**).

![Normal first 15](media/h2rg-window-mode-20261209-38k/fig27_normal_first15.png)

**Fig. 27.** First 15 NDR: **no** +105 ADU R1 step.

![Normal 10 resets](media/h2rg-window-mode-20261209-38k/fig28_normal_10resets.png)

**Fig. 28.** `112240` ten resets on R1: median climbs ~200 ADU then sits. `_R[10]−_R[1]` has **no compact beam**.

Normal clocking **undoes** the enhanced ~16.4 kADU pedestal. It does **not** make NDR integrate.

## 13. Notes

- No ch-ref (no ref-pixel border).  
- CDS pedestal is NDR1; `_R` is not used as a pedestal.  
- DSub not logged on the Dec 9 tab — do not assume 0.50 V.  
- `EXPTIME=0` in FITS; DIT from the log only.  
- Pair E was still writing when first listed (OFF at 7 ramps); the files used here are the **completed** 10×100 set.  
- `VRefMain` / h602C is not in FITS; 0x8210 is from the log. Control `100413` is the same IdleMode / AMPRESET / WinMode as the 0x8210 pair, without the DAC write.  
- Enhanced-clocking pairs and the Normal retakes do not restate VRefMain; treated as still **0x8210**.  
- **`CLOCKING` is a FITS card:** `0` = Normal, `1` = Enhanced. It matches the log on every 9 Dec folder. IdleMode is still log-only.  
- Log mistake: `105912` notes originally said “Same but closed”; cold wheel was **Open**. The sheet now says “Same but open”.  
- Normal retakes `111933` and `112240` are both **Open** in the log; there is no new Closed. ON−OFF uses `102501`.

---
*Sources: lab log “Dec 9”; FITS `20261209091512` … `20261209112240`; `HxRG_Teledyne.mcd` line `602c 8400`. Style as 7–8 Dec UTR reports.*
