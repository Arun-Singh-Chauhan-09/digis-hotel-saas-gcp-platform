# Build stage: install dependencies into a plain directory.
# Python 3.11 matches the interpreter inside distroless/python3-debian12.
FROM python:3.11-slim-bookworm AS build
WORKDIR /src
COPY requirements.txt .
RUN pip install --no-cache-dir --target /deps -r requirements.txt
COPY app/ /out/app/

# Runtime stage: no shell, no package manager, non-root user (65532).
FROM gcr.io/distroless/python3-debian12:nonroot
WORKDIR /app
COPY --from=build /deps /deps
COPY --from=build /out/app /app/app
ENV PYTHONPATH=/deps:/app \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
USER 65532:65532
EXPOSE 8080
ENTRYPOINT ["python3", "-m", "uvicorn", "app.main:build", "--factory", \
            "--host", "0.0.0.0", "--port", "8080", "--no-access-log"]
