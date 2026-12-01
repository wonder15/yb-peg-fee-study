# Download & install ledger

Every network download and install made for this study, in order. Sizes are measured after the
fact unless marked *(planned)*. Nothing is installed or fetched without being listed here first.

## Done

| # | Date | What | Source | Network (approx.) | On disk |
|---|---|---|---|---|---|
| 1 | 2026-11-30 | `twocrypto-cpp` clone @ `9680f62` (LFS skipped, submodule not fetched) | github.com/curvefi | ~0.8 MB | 0.8 MB |
| 2 | 2026-11-30 | `fx-arb-harness` clone @ `cd02298` → `curve-fx-sim/curve-fx-arb-harness` | github.com/curvefi | ~1.4 MB | 1.4 MB |
| 3 | 2026-11-30 | `fx-optimization` clone @ `e053e99` → `curve-fx-sim/curve-fx-optimization` (LFS pointers only) | github.com/curvefi | ~2.5 MB | 2.5 MB |
| 4 | 2026-11-30 | `yb-research-scripts` clone @ `ba6b4c1` (full history; reference for the live-policy setup) | github.com/yield-basis | ~48 MB | 99 MB |
| | | **Subtotal** | | **~53 MB** | **~103 MB** |
| 5 | 2026-11-30 | uv 0.13.10 binary (SHA-256 verified vs release) | github.com/astral-sh | 14.7 MB | `.tools/bin` |
| 6 | 2026-11-30 | git-lfs 3.8.1 binary (SHA-256 verified vs signed sums) | github.com/git-lfs | 5.6 MB | `.tools/bin` |
| 7 | 2026-11-30 | zlib 1.3.1 source (MiniZip; SHA-256 verified) | github.com/madler | 1.5 MB | `.tools/minizip` 96 KB |
| 8 | 2026-11-30 | Boost 1.92.0 source (SHA-256 verified vs boost.io) → built headers + Boost.JSON/container | archives.boost.io | 199.0 MB | `.tools/boost` 185 MB |
| 9 | 2026-11-30 | cmake 4.4.5 + ninja 1.13.2 wheels → `.tools/venv` | PyPI | ~55 MB | 137 MB |
| 10 | 2026-11-30 | 25 locked Python packages (cp314 wheels) → `curve-fx-optimization/.venv` | PyPI | ~110 MB (uv cache total 299 MB incl. #9) | 159 MB |
| 11 | 2026-11-30 | Git LFS, 6 files: 4 WETH sources (523 MB) + published clean-live grid `results.npz` 35 MB + `heatmap.png` 0.8 MB | GitHub LFS | **559 MB** | `.git/lfs` 533 MB + checkouts |
| 12 | 2026-11-30 | (no download) WETH inputs rebuilt locally, SHA-256 matched to `finalist-inputs.json`: reports 822 MB + block tape 411 MB | local | 0 | 1.23 GB |
| | | **Total network** | | **≈ 0.95 GB** | **Project folder: 3.4 GB** |

Kept for reproducibility, can be deleted: `.tools/src` (253 MB of verified archives) and `.tools/uv-cache` (299 MB).

## Other downloads (read only, no installs)
Added 2026-11-30 (case 3b reality checks, no installs):
- `.tools/tmp/vyper/Twocrypto_invariant-change.vy`, 92,364 bytes, sha256
  `7f25b50a00736a0a27b9e7d5fb8184f4f3c625e1e6c9986336bed8e8cbe64f2e`, from
  raw.githubusercontent.com/curvefi/twocrypto-ng/invariant-change (the twocrypto-cpp submodule's authority, which was
  not checked out). Read only, to verify `tweak_price`.
- Read-only JSON-RPC calls to public endpoints (eth.drpc.org, publicnode, 1rpc): pool state every 3 days, 119 swap
  receipts, 1,190 block headers, swap logs. Results are in `.tools/tmp/onchain_*.json` (each under 1 MB).

Added 2026-12-01 (case 3J, TRD; no installs):
- YieldBasis docs pages, HTML, read only for the TRD definition and the LT / LEVAMM / pool-policy getters, saved in
  `.tools/tmp/ybdocs_*.html` (8 files, 42-280 KB each, ~1 MB total): user/protocol/fundamental-value-redemption-value-
  and-trd, user/protocol/fee-mechanics, user/reference/analytics, dev/core/{lt, amm, cryptopool-lp-oracle, pool-policy},
  dev/integration/deposit-withdraw. Fetched with `curl` from docs.yieldbasis.com.
- Read-only JSON-RPC (eth.drpc.org, 1rpc.io): `LT.pricePerShare`, `LT.preview_withdraw(1e18)`, `AMM.get_state`, pool
  balances / D / price_scale / price_oracle / totalSupply / virtual_price / fee / A and the crvUSD aggregator at 64
  blocks (every 3 days, 2026-05-29 → 2026-12-01). Output `.tools/tmp/onchain_trd.json` (~60 KB). The venv Python
  needs `SSL_CERT_FILE=/etc/ssl/cert.pem` for HTTPS (read-only use of the system CA bundle; nothing installed).

Totals:

| Scope | Network | On disk |
|---|---|---|
| Minimum (scoped toolchain 0.28 GB + Python wheels ~0.10 GB + WETH data 0.52 GB) | ~0.90 GB | ~2.4 GB steady state (incl. builds, rebuilt inputs); ~1 GB more temporarily during the Boost build |
| + optional validation grids (excl. top100) | +0.15 GB | +0.15 GB |

