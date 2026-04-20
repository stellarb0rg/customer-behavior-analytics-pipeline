.PHONY: test run

test:
	python3 -m pytest

run:
	python3 -m customer_behavior_pipeline --users 5000 --seed 42

