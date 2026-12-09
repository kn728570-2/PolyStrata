# Heterogeneous KV qualification — R01

## Evidence and scope

This CPU-only induction uses BasinKV at 3649b66fa5ac447fc996ffabb2acd4f620c513a4, with its 16-token blocks, eight default new admissions per head per step, and 128 resident slots. See [configuration](../../engine/src/poly/basinkv.hpp), allocation and background gather in [basinkv.cu](../../engine/src/poly/basinkv.cu), and [Qwen3.5](../../engine/src/poly/qwen35.cpp). MFlashKV uses 4096-byte blocks at d9abc9d4d152347b2ddcc4bfca6352596f69c326. The source has four separate host arrays for K/V payloads and FP32 scales. No native code is changed.

The public witness projection includes 65 exact arithmetic results verified in TI desktop CAS and on a physical CX II CAS; the original document and receipts remain in the private research archive. Its SHA-256 provenance hashes are retained in tests/math/witness_r01.json. CI re-evaluates these exact expressions; it does not re-execute either calculator.

## Mathematics

LLM-M01: B tokens, dimension D, q bits, page P; each K or V payload has H=B D q/8 bytes, and combined scales M=8B bytes. For positive size S and nonnegative absolute offset o, pages are floor(o/P) through floor((o+S-1)/P), inclusive. An empty range has no pages. Packed records from a page-aligned base have uniform reachable start phases with spacing gcd(S,P). Mean page count for m adjacent records is 1+(mS-gcd(S,P))/P. This is not a model of arbitrary biased admission distributions. Actual demand is the union of required page IDs minus cached pages.

LLM-M02: D=128, B=16, INT8: H=2048, M=128. For aligned disjoint K and V arrays and both payloads required, a cold admission set A needs 2 times the number of distinct floor(b/2) pairs; packed interleaved K/V needs |A|. Thus |A| <= separate <= 2|A|. For even N and uniform k distinct admissions, expected separate pages are 2k-k(k-1)/(N-1). At N=64, k=8: 136/9 vs 8, relative reduction of means 8/17. Not a command-count or latency theorem. A cache counterexample explicitly removes cold-page premise. Byte roundtrip preserves quantized payloads and host scales; no floating point reconstruction or attention equivalence is established.

LLM-M04: same-layer lookahead targets the next token, shared serialized background service, graph-end join. For synthetic releases r_l and nonnegative service tau_l, F_l=max(r_l,F_(l-1))+tau_l. Completion max(main end,F_last). In the frozen 8-layer profile, main end=12000 us, last release=11700 us, background finish=12500 us, stall=500 us. Background service includes all score/select/read/reconstruct work in this model. The profile is synthetic; no inference timings are inferred.

LLM-M07: hypothetical next-token layer-start waits on prior-token same-layer background completion. Main and background serial dependencies remain, last outstanding background work must drain. CPU dependency graphs check ordering and critical paths only. Graph restructure and resource contention require native qualification.

## Gate table

| Package | Initial executable gate | Remaining |
|---|---|---|
| M01 | finite byte/phase oracle and actual geometries | native integration |
| M02 | 65,536 subsets, uniform expectation, seeded samples, byte roundtrip | dequantization/attention equivalence |
| M03 | not claimed | native traces then exact union replay |
| M04 | FIFO versus DAG oracle, baseline and overload, sweeps | measured releases, service and shared resources |
| M05 | exact CAS footprint witnesses | measured resource shadow prices and discrete allocation |
| M06 | separate MFlashKV contract | native DMA and hot-slab publication |
| M07 | conditional per-layer dependency model | native CUDA graphs and end-to-end equivalence |

Run from root: `python3 tests/math/run_qualification.py --report qualification_report.json`. No model weights or SDK needed. The report records exact source SHA, toolchain, input hashes, parameter bounds, passed/failed checks, explicit skips, and profile provenance. Any failure is a failure, not a skipped GPU test. No claim of novelty or measured speedup.

## Next stage

Capture baseline admission lists, residency and release/finish timestamps on trusted hardware. Keep raw traces and measured hardware profiles source-pinned. A calibrated model must identify its assumptions and independent validation trace. Speculation cannot evict baseline-resident records; no incomplete or stale transfer may be published.
