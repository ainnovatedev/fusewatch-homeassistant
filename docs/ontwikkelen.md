# Ontwikkelen

```shell
uv sync
pre-commit install
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

De tests tekenen het paneel ook in Node; `node` (22 of nieuwer) moet dus te vinden zijn.

Na `pre-commit install` draait ruff bij elke commit en de testreeks bij elke push.
