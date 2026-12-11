# HxRG_Teledyne_20261211_37K.mcd
Created: 2026-12-11. Detector: H2RG SN47 (5 µm), SIDECAR + MACIE, MSAC 6.0.
Detector temperature: 37 K. Base: HxRG_Teledyne.mcd (h2rg-debug).
Changes vs base: 602c 8400 -> 8210 ; 6006 87ff -> 8720. All else identical.

Telemetry read-back 2026-12-11 (calibrated, Ref Offset 16128 ADU, 13082 ADU/V):
| Bias | Register | Value | Read-back | Teledyne sheet |
| VReset | 6000 | 8080 | 0.2548 V | 0.250 V |
| DSub | 6002 | 8100 | 0.4966 V | 0.500 V |
| VBiasGate | 6004 | b567 | 2.3071 V | 2.300 V |
| VBiasPower | 6006 | 8720 | 3.2782 V | 3.300 V |
| CellDrain | 6008 | 8000 | -0.0017 V | 0.010 V |
| Drain | 600a | 8000 | -0.0018 V | 0.010 V |
| VDDA | 600c | 87e3 | 3.3178 V | 3.320 V |
| VDD | 600e | 87ff | 3.3658 V | 3.320 V |

Notes:
- VRefMain (602c) is a SIDECAR preamp offset; it does not bias the detector.
  About -39 ADU of offset per +1 LSB. 8400 puts the reset level at/below ADC zero
  (_R reads as zeros); 8210 raises all levels by ~19 kADU so _R, ref and active
  pixels are all in range. Use 8400 only when comparing with Teledyne's levels.
- VBiasPower: 87ff (Teledyne MCD value) reads 3.50-3.55 V on this SIDECAR;
  8720 reads 3.28 V. 8788 read 3.44 V.
- CellDrain/Drain DAC steps are coarse (~20-30 mV/LSB: 8005 -> 0.150 V,
  8006 -> 0.168 V). 8000 (~0 V) is the closest to Teledyne's 10 mV.
- The hex values in docs/H2RG_Teledyne_bias_reference.html for CellDrain/Drain (8006)
  and VBiasPower are NOT valid for this SIDECAR; Teledyne's sheet gives volts only.
- Register 0x4002 = 000c in this file: bit 0 (SaveRstFrames) = 0, so reset frames
  are not saved unless enabled in MSAC (or 0x4002 = 000d).
- Known issue (unchanged by these biases so far): active pixels sit ~29.6 kADU
  (~0.48 V) above the reference pixels after reset and do not integrate; DSub
  current reads 14-29 µA today (0.5 µA on 7 Dec). See reports/h2rg-t1-bias-transfer-20261210.md.
