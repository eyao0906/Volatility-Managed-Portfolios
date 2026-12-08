.PHONY: test full-research

test:
	py -m pytest

full-research:
	py -m scripts.run_full_research