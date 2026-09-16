# LAWCHANGES — constitutional ledger (append-only)

The runner, the gates and the pins cannot be edited silently: every change
to a covered file (scripts/*.py, scripts/*.sh, scripts/tools/*.py, the
Crouzeix pin files under calib/, millennium/PIN.yml) requires a new entry
here — date, direction (strengthen | weaken | neutral), why, and the
post-change SHA-256 of every covered file. scripts/check_lawchanges.py
compares the tree to the LAST entry; scripts/check_append_only.py forbids
editing old entries. A weakening is legal; a silent one is not.


## LAW-1 — 2026-09-16 — constitution established (Q-10, ported from proslambenomenos)
direction: strengthen
why: first ledger entry. Covers the runner (calibrate.py, registry_import.py)
and every per-declaration tool, bootstrap.sh, the four gates and their roster
(check_lawchanges, check_append_only, check_messages, check_claims, run_all),
the pinner, the Crouzeix pin files (calib/lean-toolchain, lakefile,
lake-manifest) and millennium/PIN.yml. Occasion: on 2026-09-15 an unknown
flag ran the full calibration in a shell without lake and the runner wrote
0/12 lock failures into the tracked claim files; nothing had checked the
runner, its arguments, its toolchain, or its output. Written from the NUC.
hashes:
  e55fe11d577025340968521514d03dd20f75e2027e2a129dd8e5dc00a2aff0bf  calib/lake-manifest.json
  37f9433fa63b465ace0f00de09e52cfa7e6f51164af61ba95ecbbe00b8494921  calib/lakefile.lean
  db7bb24b756d745bbde83fe92718b51bd3625dae3701ba0f598d0eedcd3f3028  calib/lean-toolchain
  0a89d461b7a694d3bd99fcc706b2fd524bc2c895162a35f0e5dc11e94b72d749  millennium/PIN.yml
  fce5cb95d06ee268bb120adf414e262da39b32a39c8e69b9be9680e53b0cfdf0  scripts/anchor_check.py
  aed923bbb7ce405f9a61b9bb58bf2ae4c7df9f7810d21329126cb64dc50992b4  scripts/axiom_gate.py
  1d612f60fbef76dd0098268126568c50cb6458d8a702804ba591e6cdc6f2de94  scripts/bootstrap.sh
  55c632d6460d02c1a22b7db6286fbc9650d7b8c9dcbe0c4992997e6636917b59  scripts/calibrate.py
  30c57f6bea31ff54aa9d28008346617deefcba9b444ef0861b1655c4083a3d73  scripts/check_append_only.py
  d905837eb08362c6332d09d62c0563694c76e2bb6026bd4944864067bc071cd7  scripts/check_claims.py
  92bfa40f669c59aa186b02dd81fac8833397f8c91306f1927e49a4b75ffb61a9  scripts/check_lawchanges.py
  f57aae8397b5996f928baff00b47a5743c4872d4ab794584ad95fee825217acb  scripts/check_messages.py
  644e45922f305aeaa7d5b6b3b5e4e00613365dda5a499c8cc68e29c15ed2bcf6  scripts/closure.py
  c6d6a5d2789f37f1af8a7a9059b44f2e81bc23c4dcf1b1299c5cf89185c570dd  scripts/hyp_mutant.py
  3858a5564b21638e48d68695ce80867f979ad28df2c2f429573cbe5c7d8fe690  scripts/leanenv.py
  44701e8ce72cbf8b0876a0025c10fd3f1c5e8039d033ec2bdf93092fd6f88ebc  scripts/lock.py
  0c3d689275e236318ea54292726072999737c064650519f55a8caf4f9966ccc9  scripts/refute_check.py
  4d134a4d97df467f00151e3c8eb2dc7a8b1108570407fd788703e2049f2b5f9d  scripts/registry_import.py
  31db6f9ac43bc5d9156f61f6c4890ccc03b2ee8ec1235061ace3d2894025c48d  scripts/run_all.py
  7dc583f366fc0be543a6d52e1dd8373224cf64a4bb7cc746e8e0b281aeaf674c  scripts/tools/law_pin.py
