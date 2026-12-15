FROM python:latest

WORKDIR /ideadashboard2026

# Dependencies first, so Docker caches this layer and rebuilds stay fast
# when only your code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Render sets $PORT. Default to 8050 for local runs.
ENV PORT=8050
EXPOSE 8050

# CMD ["gunicorn", "--bind", "0.0.0.0:8050", "src.app:server"]
CMD ["python"]