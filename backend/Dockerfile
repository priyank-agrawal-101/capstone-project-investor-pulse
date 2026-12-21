FROM python:3.13-slim
WORKDIR /app
COPY backend/requirements.txt backend/requirements.lock /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt -c /tmp/requirements.lock
COPY backend/src /app/backend/src
# Build only the allowlisted context produced by scripts/prepare_deployment.py.
# Requiring this file prevents an accidental build from the raw project/data tree.
COPY deploy/candidate.json /app/deploy/candidate.json
COPY data /app/data
ENV PYTHONPATH=/app/backend/src INVESTORPULSE_DB_PATH=/data/investorpulse/app.sqlite INVESTORPULSE_CHECKPOINT_PATH=/data/investorpulse/checkpoints.sqlite INVESTORPULSE_QUOTA_PATH=/data/investorpulse/provider-usage.sqlite INVESTORPULSE_CANDIDATE_PATH=/app/deploy/candidate.json
ENV INVESTORPULSE_EXTRA_PREPARATION_PATHS=/app/data/preparation/p3-20261221-autopay-definition,/app/data/preparation/p3-20261221-expense-context,/app/data/preparation/p4-20261221-exit-load-definition
CMD ["python", "-m", "investorpulse.serve"]
