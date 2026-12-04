.PHONY: demo test docker-demo clean

# Headless demo: ASCII output in the terminal + PNG/JSON in ./demo-output
demo:
	mkdir -p demo-output
	uv run --python 3.12 --with-editable . examples/demo.py --out demo-output

test:
	uv run --python 3.12 --with-editable . --with pytest pytest -q

# Same demo with only Docker installed
docker-demo:
	docker compose run --rm demo

clean:
	rm -rf .venv && find demo-output -mindepth 1 ! -name .gitkeep -delete
