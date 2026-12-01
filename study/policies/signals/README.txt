report_lean_peg2 signal files: header float64 {t0, step}, then float32 per slot. d > 0 = downside depeg.
t0 = 1742774411, step = 12 s, 4283999 slots. Made by tools/make_signals.py.

signal_1.bin  real depeg 1 - oracle_live  (mean +3.08 bp, p1 +37.6 bp downside, share > 10 bp 8.5%)
signal_2.bin  placebo: real depeg shifted +91 days (circular)  (mean +3.08 bp, p1 +37.6 bp downside, share > 10 bp 8.5%)
signal_3.bin  placebo: real depeg shifted +182 days (circular)  (mean +3.08 bp, p1 +37.6 bp downside, share > 10 bp 8.5%)
signal_4.bin  placebo: real depeg shifted +273 days (circular)  (mean +3.08 bp, p1 +37.6 bp downside, share > 10 bp 8.5%)
signal_5.bin  placebo: real depeg time-reversed  (mean +3.08 bp, p1 +37.6 bp downside, share > 10 bp 8.5%)
signal_6.bin  placebo: depeg values re-timed to ETH volatility (deepest -> most volatile hour)  (mean +3.08 bp, p1 +37.9 bp downside, share > 10 bp 8.5%)
signal_7.bin  placebo: depeg values re-timed against ETH volatility (deepest -> calmest hour)  (mean +3.08 bp, p1 +37.9 bp downside, share > 10 bp 8.5%)

correlation of hourly real depeg with trailing 24 h ETH realised variance: +0.348

Late-start signals (tools/make_signals_late.py):
signal_8.bin  cell 4: constant -1.250 bp (base_eff 0.60%) until 2025-09-01, real depeg after
signal_9.bin  cell 4: constant -1.250 bp (base_eff 0.60%) until 2026-01-01, real depeg after
signal_10.bin  cell 4: constant -1.250 bp throughout (base_eff 0.60%: the paired control)
signal_11.bin  cell 1: constant -1.667 bp (base_eff 0.60%) until 2025-09-01, real depeg after
signal_12.bin  cell 1: constant -1.667 bp (base_eff 0.60%) until 2026-01-01, real depeg after
signal_13.bin  cell 1: constant -1.667 bp throughout (base_eff 0.60%: the paired control)
