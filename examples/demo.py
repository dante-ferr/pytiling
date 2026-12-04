"""pytiling quick demo (headless).

Builds a small tilemap from an ASCII layout, lets pytiling's autotiler pick
the right tile for every cell from its neighbours, then:

  * prints the autotiled result as ASCII art (each tile drawn as 3x3 chars),
  * renders the map to a PNG using a procedurally generated tileset,
  * traces the collision borders of the layer (TilemapBorderTracer),
  * saves the map to JSON and loads it back (serialization round-trip).

No window or GPU is needed; only Pillow/numpy are used for rendering.

Usage:
    uv run --python 3.12 --with-editable . examples/demo.py [--out DIR] [--scale N]
"""

from __future__ import annotations

import argparse
import warnings
from pathlib import Path

from PIL import Image, ImageDraw

from pytiling import (
    Tilemap,
    TilemapBorderTracer,
    TilemapLayer,
    Tileset,
    load_map,
    save_map,
)
from pytiling.grid_element.tile.autotile.default_rules import (
    detailed_default_autotile_rules,
)

TILE = 16

# '#' = terrain. Shapes chosen to exercise many autotile forms: a big block with
# a hole (inner corners), a thin bridge, T/cross junctions, a lone tile...
LAYOUT = """
....................
.#######......#.....
.#######.....###....
.##...##......#.....
.##...######........
.#######..#.....#...
.#######..#.........
..........#####.....
..##..........#.....
..##..........#.....
....................
"""

# Display coordinate in the tileset -> 3x3 rule matrix that selects it.
# 0 = empty neighbour, 3 = same terrain, 2 = don't care, 1 = the tile itself.
RULE_BY_DISPLAY = {
    tuple(rule.display): rule.rule_matrix for rule in detailed_default_autotile_rules
}


def parse_layout(text: str) -> tuple[list[tuple[int, int]], tuple[int, int]]:
    rows = [r for r in text.strip("\n").splitlines()]
    cells = [(x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch == "#"]
    return cells, (max(len(r) for r in rows), len(rows))


# --------------------------------------------------------------------------- #
# Procedural tileset: one tile per autotile rule, drawn from the rule itself  #
# --------------------------------------------------------------------------- #
def build_tileset_image(path: Path) -> None:
    cols = 1 + max(d[0] for d in RULE_BY_DISPLAY)
    rows = 1 + max(d[1] for d in RULE_BY_DISPLAY)
    atlas = Image.new("RGBA", (cols * TILE, rows * TILE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(atlas)
    fill, edge, grass = (120, 84, 56, 255), (40, 26, 18, 255), (92, 170, 70, 255)
    last = TILE - 1

    for (dx, dy), m in RULE_BY_DISPLAY.items():
        ox, oy = dx * TILE, dy * TILE
        draw.rectangle([ox, oy, ox + last, oy + last], fill=fill)
        if m[0][1] == 0:  # open top -> grass + outline
            draw.rectangle([ox, oy, ox + last, oy + 3], fill=grass)
            draw.line([ox, oy, ox + last, oy], fill=edge)
        if m[2][1] == 0:
            draw.line([ox, oy + last, ox + last, oy + last], fill=edge)
        if m[1][0] == 0:
            draw.line([ox, oy, ox, oy + last], fill=edge)
        if m[1][2] == 0:
            draw.line([ox + last, oy, ox + last, oy + last], fill=edge)
        # inner corners: diagonal empty while both sides are filled
        for (cy, cx), (px, py) in {
            (0, 0): (ox, oy),
            (0, 2): (ox + last - 1, oy),
            (2, 0): (ox, oy + last - 1),
            (2, 2): (ox + last - 1, oy + last - 1),
        }.items():
            if m[cy][cx] == 0 and m[cy][1] != 0 and m[1][cx] != 0:
                draw.rectangle([px, py, px + 1, py + 1], fill=edge)
    atlas.save(path)


# --------------------------------------------------------------------------- #
# ASCII rendering                                                             #
# --------------------------------------------------------------------------- #
def tile_ascii(display: tuple[int, int]) -> list[str]:
    m = RULE_BY_DISPLAY.get(tuple(display))
    if m is None:
        return ["???"] * 3
    top, bottom = m[0][1] == 0, m[2][1] == 0
    left, right = m[1][0] == 0, m[1][2] == 0

    def corner(v_open: bool, h_open: bool, diag_empty: bool) -> str:
        if v_open and h_open:
            return "+"
        if v_open:
            return "-"
        if h_open:
            return "|"
        return "+" if diag_empty else "#"  # "+" alone marks an inner corner

    return [
        corner(top, left, m[0][0] == 0) + ("-" if top else "#") + corner(top, right, m[0][2] == 0),
        ("|" if left else "#") + "#" + ("|" if right else "#"),
        corner(bottom, left, m[2][0] == 0) + ("-" if bottom else "#") + corner(bottom, right, m[2][2] == 0),
    ]


def ascii_render(layer: TilemapLayer, size: tuple[int, int]) -> str:
    w, h = size
    out = []
    for y in range(h):
        lines = ["", "", ""]
        for x in range(w):
            tile = layer.get_tile_at((x, y))
            block = tile_ascii(tile.display) if tile else ["   "] * 3
            for i in range(3):
                lines[i] += block[i]
        out.extend(lines)
    return "\n".join(line.rstrip() for line in out if line.strip())


# --------------------------------------------------------------------------- #
# PNG rendering (headless: crops tiles from the Tileset pytiling sliced)      #
# --------------------------------------------------------------------------- #
def png_render(tilemap: Tilemap, layer: TilemapLayer, path: Path, scale: int) -> None:
    w, h = tilemap.size
    canvas = Image.new("RGBA", (w, h), (170, 210, 240, 255))
    for tile in layer.tiles:
        dx, dy = tile.display
        raw = layer.tileset.tile_images[dy, dx]  # bytes sliced by pytiling
        img = Image.frombytes(layer.tileset.atlas_image.mode, (TILE, TILE), raw)
        x, y = tile.position
        canvas.alpha_composite(img.convert("RGBA"), (x * TILE, y * TILE))
    canvas = canvas.resize((w * scale, h * scale), Image.NEAREST)
    canvas.save(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default="demo-output", help="output directory")
    parser.add_argument("--scale", type=int, default=4, help="PNG upscale factor")
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    tileset_path = out / "tileset.png"
    build_tileset_image(tileset_path)

    cells, grid_size = parse_layout(LAYOUT)
    tilemap = Tilemap((TILE, TILE), grid_size, (1, 1), (64, 64))
    layer = TilemapLayer("terrain", Tileset(str(tileset_path)))
    tilemap.add_layer(layer)

    for position in cells:
        layer.create_autotile_tile_at(position, "terrain")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tilemap.format_all_tiles()

    print(f"pytiling demo: {len(cells)} autotiles on a {grid_size[0]}x{grid_size[1]} grid\n")
    print("Input layout:")
    print(LAYOUT.strip("\n"))
    print("\nAutotiled result (each tile drawn as 3x3 chars from the rule it matched):")
    print(ascii_render(layer, grid_size))

    used = sorted({t.display for t in layer.tiles})
    print(f"\nDistinct tileset displays chosen by the autotiler: {len(used)}")

    tracer = TilemapBorderTracer(layer)
    print(f"Collision border segments traced: {len(tracer.lines)}")

    png_path = out / "tilemap.png"
    png_render(tilemap, layer, png_path, args.scale)
    print(f"Rendered PNG: {png_path} ({tilemap.size[0] * args.scale}x{tilemap.size[1] * args.scale})")

    json_path = out / "tilemap.json"
    save_map(tilemap, str(json_path))
    loaded = load_map(str(json_path))
    loaded_layer = loaded.get_layer("terrain")
    same = sorted((t.position, t.display) for t in loaded_layer.tiles) == sorted(
        (t.position, t.display) for t in layer.tiles
    )
    print(f"Saved map JSON: {json_path} (round-trip identical: {same})")
    if not same:
        raise SystemExit("serialization round-trip mismatch")


if __name__ == "__main__":
    main()
