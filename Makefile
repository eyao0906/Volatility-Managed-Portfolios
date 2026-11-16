.PHONY: phase1 test

phase1:
	py -m scripts.run_phase1

test:
	py -m pytest