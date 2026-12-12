.PHONY: test benchmarks dataset schemas

test:
	python -m pytest -q

benchmarks:
	python -m sentinel.cli benchmarks

dataset:
	python -m sentinel.cli dataset

schemas:
	python -m sentinel.cli schemas

