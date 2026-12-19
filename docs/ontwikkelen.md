# Ontwikkelen

```shell
uv sync
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

De tests tekenen het paneel ook in Node; `node` (22 of nieuwer) moet dus te vinden zijn.
