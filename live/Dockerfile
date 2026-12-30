FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/app/src PYTHONWARNINGS=ignore
COPY constraints.txt ./
RUN pip install --no-cache-dir -c constraints.txt numpy pandas scikit-learn pyarrow certifi google-cloud-bigquery==3.38.0 google-cloud-storage==3.4.0
COPY src/backup_planner ./src/backup_planner
COPY live/model.pkl ./live/model.pkl
COPY live/airports.csv ./data/airports.csv
RUN useradd --create-home runner
USER runner
ENTRYPOINT ["python", "-m", "backup_planner.live"]
