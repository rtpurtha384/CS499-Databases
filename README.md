# CS499 — Database Design and Optimization

**Grazioso Salvare Animal Shelter Dashboard | Python · MongoDB · Dash**

This capstone enhancement extends my April 2026 CS340 client-server development project, a dashboard for a fictional rescue organization. The enhanced application moves filtering, sorting, pagination and breed aggregation into MongoDB while strengthening database access and preserving the original dataset and rescue workflows.

## Results at a glance

- Initial table retrieval reduced from 10,000 records to 10 (99.9%).
- Filtered first-page mean retrieval times reduced by 96.84–98.41% in historical indexing benchmarks.
- 880 automated tests passed, with one dependency deprecation warning.
- 44 database verification checks and 13 manual dashboard checks passed during development.

These are historical capstone results, not live service guarantees or a new independent test run.

## Performance

| Workload | Before (ms) | After (ms) | Reduction | Documents before | Documents after |
|---|---:|---:|---:|---:|---:|
| Unfiltered Dataset | 0.427 | 0.271 | 36.53% | 10 | 10 |
| Water Rescue | 12.866 | 0.407 | 96.84% | 4,222 | 17 |
| Mountain/Wilderness Rescue | 30.984 | 0.494 | 98.41% | 10,000 | 5 |
| Disaster Rescue/Tracking | 23.466 | 0.379 | 98.38% | 10,000 | 4 |

## Architecture

The Dash notebook handles presentation and user interaction. `CRUD_Python_Module.py` encapsulates database access through `AnimalShelter`. MongoDB executes validated queries, deterministic sorting, bounded pagination and aggregation. The supplied CSV contains 10,000 shelter outcomes.

## Documentation

- [Database design](docs/database-design.md)
- [Benchmark analysis](docs/benchmark-analysis.md)
- [Security and data integrity](docs/security-and-data-integrity.md)
- [Testing and verification](docs/testing-and-verification.md)
- [Enhancement summary](docs/enhancement-summary.md)

## Local setup

Historical environment: Python 3.13.0 and MongoDB 9.0.4. Use a disposable local MongoDB instance on port 27017 with the `aac.animals` namespace. Do not run the supplied import, benchmark or integration scripts against a production or shared server: several scripts and the integration fixture use literal local connection settings. Check the target before executing any command.

From the repository root in PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Create `.env` only if it does not already exist; configure the local URI, database and collection. Never commit credentials. The dependency pins are preserved from the original development environment; fresh installation has not been independently verified.

With a dedicated empty local collection, run:

```powershell
.\.venv\Scripts\python.exe import_dataset.py
.\.venv\Scripts\python.exe configure_indexes.py
```

The importer refuses a nonempty collection. Open `ProjectTwoDashboard.ipynb` in a notebook-capable IDE using the new environment as its kernel and execute its cells. The dashboard is a local development application, not a hosted production service.

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -q
.\.venv\Scripts\python.exe -m pytest tests/ -m "integration or not integration" -q
.\.venv\Scripts\python.exe verify_final_enhancement.py
```

The first command excludes integration tests by default. The combined suite requires the dedicated local server; final verification requires the imported dataset and configured index. See the testing guide before running these commands.

## Version history and portfolio

- [Pre-enhancement baseline](https://github.com/rtpurtha384/CS499-Databases/tree/baseline-v1.0)
- [Instructor-reviewed enhancement](https://github.com/rtpurtha384/CS499-Databases/tree/enhancement-v1.0)
- [Computer science ePortfolio](https://rtpurtha384.github.io/)
- [Code review video](https://www.youtube.com/watch?v=7jSaaFoViRI)

The baseline is a development snapshot, not the untouched original coursework. This documentation update does not change the tagged technical implementation. The project demonstrates skills relevant to DevOps and Software Quality Engineering: configuration management, measurable optimization, regression testing and defensive design.
