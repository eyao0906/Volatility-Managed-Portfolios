.PHONY: phase1 test full-research

phase1:
	py -m scripts.run_phase1

test:
	py -m pytest

full-research:
	py -m scripts.run_full_research