.PHONY: test benchmarks schemas

test:
	python -m pytest -q

benchmarks:
	python -m sentinel.cli benchmarks

schemas:
	python -m sentinel.cli schemas

