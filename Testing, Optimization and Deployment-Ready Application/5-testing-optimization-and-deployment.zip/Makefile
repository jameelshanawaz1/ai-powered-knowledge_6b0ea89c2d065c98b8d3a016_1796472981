test:
	pytest -q

check:
	python scripts/predeploy_check.py

bench:
	python scripts/prompt_benchmark.py

up:
	docker compose up --build -d

smoke:
	python scripts/smoke_test.py --url http://localhost:8000
