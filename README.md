# pytiling

## Quick demo

The demo is headless. It builds a small map, autotiles it, prints the result as
ASCII art and writes `demo-output/tilemap.png`, `tileset.png` and `tilemap.json`.

With [uv](https://docs.astral.sh/uv/) installed:

```sh
uv run --python 3.12 --with-editable . examples/demo.py      # or: make demo
```

With only Docker installed:

```sh
docker compose up --build                       # or: make docker-demo
docker compose down                             # afterwards
```

Run the tests:

```sh
uv run --python 3.12 --with-editable . --with pytest pytest -q   # or: make test
```

Any Python from 3.10 to 3.14 works (for example `--python 3.14` in the commands above).
The metadata lives in the standard PEP 621 `[project]` table, so Poetry 2 also works:
`poetry install && poetry run python examples/demo.py`.

## What it is

pytiling is a Python library for grid/tile maps in 2D games and level editors:

- **Tilemaps and layers**: `Tilemap` / `TilemapLayer` on top of a generic `GridMap` / `GridLayer`.
  Maps can grow or shrink in any direction, and layers can be "concurrent" (placing on one clears the other).
- **Autotiling**: `AutotileTile` picks its sprite from a tileset by matching its 3x3 neighbourhood
  against rule matrices. A detailed rule set with 47 variants is built in, and rules can be
  rotated in groups or loaded from JSON. `preview_autotile_displays` does a dry run for editor ghosts.
- **Attached tiles**: `AttachedTile` stays next to a "master" tile (for example a spike on a platform),
  turns to face away from it, and is removed when the master is removed.
- **Multi-cell elements**: `GridElement` can take up more than one cell.
- **Tools**: `TilemapBorderTracer` merges tile edges into collision lines, and `PymunkTilemapPhysics`
  turns them into pymunk bodies.
- **Serialization**: `save_map` / `load_map` to JSON, with pluggable deserializers.
- **Rendering**: optional pyglet support in `pytiling.pyglet_support`. The demo renders with Pillow so it works headless.
