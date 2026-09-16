# quod — entry points. Gates are cheap and run everywhere; the recompute is Lean and slow.
PYTHON ?= python3
export PATH := $(HOME)/.elan/bin:$(PATH)

gates:            ## every cheap gate (law, append-only, message, claims)
	$(PYTHON) scripts/run_all.py

smoke:            ## two controls, recompute-and-diff, no ket (~2 min); run before any full run
	$(PYTHON) scripts/calibrate.py --smoke

check:            ## full calibration recompute, diff against the recorded files, write nothing (~15 min)
	$(PYTHON) scripts/calibrate.py --check

check-registry:   ## same for the Millennium import (~4 min)
	$(PYTHON) scripts/registry_import.py --check

law-pin:          ## append LAW-$(N) pinning every covered file; prose from WHY=file (first line = header)
	$(PYTHON) scripts/tools/law_pin.py $(N) $(WHY)
