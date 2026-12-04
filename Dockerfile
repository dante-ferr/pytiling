FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml poetry.lock MANIFEST.in ./
COPY pytiling ./pytiling
RUN pip install --no-cache-dir .

COPY examples ./examples
ENTRYPOINT ["python", "examples/demo.py"]
CMD ["--out", "/out"]
