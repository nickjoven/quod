# RUNS — run ledger (append-only)

One line per full runner pass, appended by the runner itself. Format:
`utc | tool | mode | runner=sha256:<12> | outcome | seconds | host | note`
mode is run (files written) or check (recompute-and-diff, nothing written).
A record here is the only evidence that a recorded status was computed by
the pinned runner; the sha must match a LAWCHANGES entry.

2026-09-15T23:32:22Z | calibrate | run | runner=sha256:7dd04cde4f8c | PASS 12/12 | 807 | NucBoxk11 | first run after the 19 GB WSL cap; byte-identical to the 2026-09-06 record (entered by hand: predates this ledger)
2026-09-16T04:04:04Z | calibrate | check | runner=sha256:55c632d6460d | PASS 12/12 clean | 969 | NucBoxk11
2026-09-16T04:20:36Z | registry_import | check | runner=sha256:4d134a4d97df | OK 7 declarations clean | 215 | NucBoxk11
2026-09-16T04:43:32Z | calibrate | run | runner=sha256:99c4414802b0 | PASS 12/12 | 419 | NucBoxk11 | 10 waves, 33 lean processes, 8 checker/mutant processes
2026-09-16T04:50:59Z | calibrate | check | runner=sha256:99c4414802b0 | PASS 12/12 clean | 422 | NucBoxk11 | 10 waves, 33 lean processes, 8 checker/mutant processes
2026-09-16T04:58:14Z | registry_import | run | runner=sha256:da840f953fd2 | OK 7 declarations | 242 | NucBoxk11 | 7 waves, 25 lean processes, 0 checker/mutant processes
2026-09-16T05:02:16Z | registry_import | check | runner=sha256:da840f953fd2 | OK 7 declarations clean | 178 | NucBoxk11 | 7 waves, 25 lean processes, 0 checker/mutant processes
