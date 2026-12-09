# H2RG UTR reports

Local copies of the NOTT H2RG up-the-ramp reductions. Markdown image links here are `media/…` (relative). PDFs are self-contained. **Not committed** unless you add them.

Earlier Teledyne / persistence campaign (6–27 Nov), including how CDS and reference pixels are defined: [h2rg-nov-campaign-202611.md](h2rg-nov-campaign-202611.md). The 7–9 Dec section below is the later bias / IdleMode / VRefMain work.

## Data and pairing

- **Data:** `labo@nott-server:/data/bench_data/H2RG_ASIC/UpTheRamp/` (session folders `YYYYMMDDHHMMSS`, CET).
- **Log:** [NOTT log summer 2026](https://docs.google.com/spreadsheets/d/1eX4ZtOr9IoqwAbDmvjxKbZjtb_nMhbsiufgB8uppWkU/edit?usp=sharing) — tabs **Dec 7**, **Dec 8**, **Dec 9**.
- **Pair open/closed from the log cold wheel + `ACQTIME` / folder name.** Do **not** use `ACQTYPE` (always Dark=2).
- **CDS** = NDR[k] − NDR[1]. Do not use `_R` as the pedestal. WinMode has no HxRG ref border → **raw only**. Full-frame uses ch-ref.
- `EXPTIME` is often 0 in FITS; DIT from the log (1,4 s full-frame, 0,17 s window).

## Loaded SIDECAR file

On branch **h2rg-debug**, `nottcontrol/camera/macie/load_files/mcd/HxRG_Teledyne.mcd` has **`602c 8400`** (`VRefMain`). That value is **not** a FITS card. The 9 Dec 0x8210 data are a **manual** DAC write (log: `VRefMAIN=8210!!`).

**IdleMode** (DoNothing / ResetperFrame / ResetperRead) is **log-only**. **Clocking is in FITS:** `CLOCKING=0` Normal, `CLOCKING=1` Enhanced (matches the log). ASIC pixel reset is `AMPRESET` (0 = per frame, 1 = per row); `GLBRESET` is the global-reset bit.

## Key findings

1. **NDR never integrates the beam** (7–9 Dec). Last−first is flat, a slow decay, or a common-mode step. Same ON and OFF.
2. **Photons on `_R` only at a valid reset.** 7–8 Dec full-frame DSub **0.50 V**: `_R` medians **512 / 433 ADU** and a compact ON−OFF blob (~0.9–1.2 kADU at X=1004, Y=948). After DSub → 0.60 V, pixel-reset `_R` is **empty** (median 0). Global reset restores an image but not the ~1 kADU blob.
3. **Idle Mode = Do nothing (0)** does not fix that.
4. **Window mode** (128×128 on 960–1087 × 900–1027) does not make NDR integrate; morning 9 Dec `_R` stays empty.
5. **`VRefMain` 0x8210 restores a filled `_R` (~13.3 kADU)** after empty resets at loaded 0x8400. NDR1 jumps 26.6 → 45.8 kADU. Still **no compact beam**, NDR still flat.
6. **Idle=DoNothing + enhanced (`CLOCKING=1`)** (still 0x8210) **raises** `_R` further (~16.4 kADU). NDR still does not integrate; still no compact beam. **Only ramp 1** steps ~+105 ADU then flattens.
7. **Idle=ResetPerFrame + enhanced (`CLOCKING=1`)** keeps `_R` at **~16.4 kADU** but **removes the ramp-1 step**. All 10 ramps stay flat (~±40 ADU). Still **no compact beam**.
8. **Normal-clocking retakes (`CLOCKING=0`, `111933` / `112240`, both Open)** restore `_R` to **~13.1 kADU**. NDR still flat; still no compact beam. Extra `NRESETS=10` does not put the beam on `_R`. The log had listed `105912` notes as closed while the cold wheel was Open (now corrected).

## Reports

| File | Date | What |
|------|------|------|
| [h2rg-bias-sweep-20261207.md](h2rg-bias-sweep-20261207.md) ([pdf](h2rg-bias-sweep-20261207.pdf)) | 7 Dec | Full-frame DSub / VReset sweep. NDR flat. Beam only on `_R` at DSub 0.50 V / VReset 0.250 V. |
| [h2rg-idle-do-nothing-20261208.md](h2rg-idle-do-nothing-20261208.md) ([pdf](h2rg-idle-do-nothing-20261208.pdf)) | 8 Dec | Idle=Do nothing. Same: NDR flat; beam on `_R` at 0.50 V; empty `_R` at 0.60 V pixel reset; global reset restores `_R` without a strong beam. |
| [h2rg-window-mode-20261209.md](h2rg-window-mode-20261209.md) | 8 Dec evening | First WinMode pair. NDR does not integrate; `_R` empty. |
| [h2rg-window-mode-20261209-38k.md](h2rg-window-mode-20261209-38k.md) ([pdf](h2rg-window-mode-20261209-38k.pdf)) | 9 Dec (38 K) | **Day roll-up:** IdleMode/AMPRESET sweep; VRefMain 0x8210; enhanced pairs; Normal-clocking retakes (`111933`/`112240`). |
| [h2rg-vrefmain-8210-20261209.md](h2rg-vrefmain-8210-20261209.md) | 9 Dec | Standalone 0x8210 note (also folded into the 38 K report). |

Figures: `media/<report-stem>/fig*.png`.
