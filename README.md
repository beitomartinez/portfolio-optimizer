# Portfolio Optimizer

A REST API for portfolio optimization using historical daily asset returns and
Modern Portfolio Theory.

## Requirements

- Conda
- Python 3.12

## Local development

Create and activate a Conda environment, then install the project and its
development tools in editable mode:

```bash
conda create --name portfolio-optimizer python=3.12
conda activate portfolio-optimizer
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Start the development server from the repository root:

```bash
python -m uvicorn portfolio_optimizer.main:app --reload
```

The health endpoint is available at <http://127.0.0.1:8000/health>. Interactive
Swagger documentation is at <http://127.0.0.1:8000/docs>, and the OpenAPI schema
is at <http://127.0.0.1:8000/openapi.json>.

## Checks

Run the automated tests and Ruff checks with:

```bash
pytest
ruff check .
ruff format --check .
```
