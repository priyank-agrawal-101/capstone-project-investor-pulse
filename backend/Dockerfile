FROM python:3.13-slim
WORKDIR /app
COPY backend/requirements.txt backend/requirements.lock /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt -c /tmp/requirements.lock
COPY backend/src /app/backend/src
COPY data/research/funds.json data/research/fund-expenses.json data/research/help-articles-final.json data/research/video-candidates.json /app/data/research/
COPY data/preparation/p12-20261220-final/*.json /app/data/preparation/p12-20261220-final/
COPY data/acquisition/p1-20261220-amfi-downloads/snapshots/ /app/data/acquisition/p1-20261220-amfi-downloads/snapshots/
COPY data/acquisition/p1-20261220-amfi-investor/snapshots/ /app/data/acquisition/p1-20261220-amfi-investor/snapshots/
COPY data/acquisition/p1-20261220-amfi-scheme-catalog/snapshots/ /app/data/acquisition/p1-20261220-amfi-scheme-catalog/snapshots/
COPY data/acquisition/p1-20261220-catalogs/snapshots/ /app/data/acquisition/p1-20261220-catalogs/snapshots/
COPY data/acquisition/p1-20261220-core/snapshots/ /app/data/acquisition/p1-20261220-core/snapshots/
COPY data/acquisition/p1-20261220-document-catalogs/snapshots/ /app/data/acquisition/p1-20261220-document-catalogs/snapshots/
COPY data/acquisition/p1-20261220-documents/snapshots/ /app/data/acquisition/p1-20261220-documents/snapshots/
COPY data/acquisition/p1-20261220-education/snapshots/ /app/data/acquisition/p1-20261220-education/snapshots/
COPY data/acquisition/p1-20261220-support/snapshots/ /app/data/acquisition/p1-20261220-support/snapshots/
ENV PYTHONPATH=/app/backend/src INVESTORPULSE_DB_PATH=/data/investorpulse/app.sqlite
CMD ["python", "-m", "investorpulse.serve"]
