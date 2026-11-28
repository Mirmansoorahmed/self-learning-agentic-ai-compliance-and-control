# slaicc app image (PROPOSED demo). Standard-library runtime only; no network at build beyond pip for the package itself.
FROM python:3.11-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY catalog ./catalog

# Install the package only (no runtime third-party deps; NFR-7).
RUN pip install --no-cache-dir .

ENV PYTHONUNBUFFERED=1
ENTRYPOINT ["slaicc"]
CMD ["--help"]
