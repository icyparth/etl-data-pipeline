# Automated Data Integration & ETL Pipeline

An educational AI-assisted starter project using Python's standard library, CSV/JSON, optional HTTP API ingestion, and SQLite. The included synthetic product dataset makes it runnable offline. This is a local batch ETL prototype, not a production or cloud deployment.

## How it works

1. **Extract:** read CSV and JSON; optionally fetch the same record format from a trusted HTTP API.
2. **Transform:** standardise category names, validate fields and prices, and remove duplicate IDs (last valid record wins). Invalid records are preserved in a rejects file.
3. **Load:** parameterised SQLite upserts keep repeat runs from duplicating existing IDs.
4. **Report:** SQL GROUP BY calculates count, average and total price per category; a run log records statistics.

## Run (Windows/macOS/Linux)

Requires Python 3.10+; no external packages.

```sh
python pipeline.py
python -m unittest -v
```

On Windows use `py` instead of `python` if required. Inspect `output/report.csv`, `output/rejected.json`, `output/pipeline.log`, and `output/products.db`.

Expected offline result: 5 accepted unique records, 3 rejected, 1 duplicate, 3 categories. Running again leaves 5 database records. The reported total price is a sum of listed prices, not sales revenue.

## Optional REST API integration (local demo)

In one terminal: `python -m http.server 8000 --bind 127.0.0.1 --directory data`

In a second terminal: `python pipeline.py --api http://127.0.0.1:8000/products.json`

This demonstrates HTTP JSON ingestion from a local server, not a third-party commercial API. The API must return an array of objects with id, title, category and price.

## Optional Docker

```sh
docker build -t etl-demo .
docker create --name etl-run etl-demo
docker start -a etl-run
docker cp etl-run:/app/output ./docker-output
docker rm etl-run
```

Dockerfile runs as a non-root user. Docker configuration is provided but has not been executed in the generation environment; validate it locally before claiming Docker experience.

## Your contribution checklist

- Run the demo and automated tests.
- Add an invalid record and a duplicate; predict the output before running.
- Implement a new report metric (e.g. minimum/maximum price) and add a test.
- Explain ETL, validation, deduplication, parameterised SQL and upserts in your own words.
- Record what you personally changed and tested here before presenting the repository.

Initial code and documentation were generated with AI assistance. Do not claim features, personal work, or deployment that you have not actually completed.
