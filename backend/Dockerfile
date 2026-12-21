FROM python:3.13-slim@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534 AS runtime-base
WORKDIR /app
COPY backend/requirements.txt backend/requirements.lock /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt -c /tmp/requirements.lock

# A Git checkout needs no pre-existing candidate.json or application secrets.
FROM runtime-base AS prepare
WORKDIR /source
COPY backend/Dockerfile backend/requirements.txt backend/requirements.lock /source/backend/
COPY backend/src /source/backend/src
COPY scripts/prepare_deployment.py /source/scripts/prepare_deployment.py
COPY deploy/assets.json /source/deploy/assets.json
COPY railway.json .dockerignore /source/
COPY frontend /source/frontend
COPY data /source/data
RUN python scripts/prepare_deployment.py --output-name image-build

# Only the prepared public context enters the runtime image. Private state lives on /data.
FROM runtime-base AS runtime
COPY --from=prepare /source/.local/deployment/image-build/context/backend/src /app/backend/src
COPY --from=prepare /source/.local/deployment/image-build/context/data /app/data
COPY --from=prepare /source/.local/deployment/image-build/context/deploy/candidate.json /app/deploy/candidate.json
ENV PYTHONPATH=/app/backend/src INVESTORPULSE_DB_PATH=/data/investorpulse/app.sqlite INVESTORPULSE_CHECKPOINT_PATH=/data/investorpulse/checkpoints.sqlite INVESTORPULSE_QUOTA_PATH=/data/investorpulse/provider-usage.sqlite INVESTORPULSE_CANDIDATE_PATH=/app/deploy/candidate.json
ENV INVESTORPULSE_EXTRA_PREPARATION_PATHS=/app/data/preparation/p3-20261221-autopay-definition,/app/data/preparation/p3-20261221-expense-context,/app/data/preparation/p4-20261221-exit-load-definition,/app/data/preparation/pd01-20261221-reviewed,/app/data/preparation/pd01-20261221-liquid-location,/app/data/preparation/pd02-20261221-groww-terms-final
CMD ["python", "-m", "investorpulse.serve"]
