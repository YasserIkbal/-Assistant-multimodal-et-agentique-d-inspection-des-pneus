.PHONY: install test eval experiment serve up web-install web-dev web-build web-start
install:
	pip install -r requirements.txt
test:
	PYTHONPATH=src:. pytest -q
eval:
	PYTHONPATH=src python -m pneudoc.cli eval
experiment:
	PYTHONPATH=src python -m pneudoc.cli experiment
serve:
	PYTHONPATH=src python -m pneudoc.cli serve
up:
	docker compose up --build
web-install:
	cd web && npm install
web-dev:
	cd web && PNEUDOC_API_URL=http://localhost:8080 npm run dev
web-build:
	cd web && npm run build
web-start:
	cd web && PNEUDOC_API_URL=http://localhost:8080 npm run start
