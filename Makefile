.PHONY: test benchmarks dataset eval schemas demo

test:
	python -m pytest -q

benchmarks:
	python -m sentinel.cli benchmarks

dataset:
	python -m sentinel.cli dataset

eval:
	python -m sentinel.cli eval --all

demo:
	python -m sentinel.cli demo

schemas:
	python -m sentinel.cli schemas

