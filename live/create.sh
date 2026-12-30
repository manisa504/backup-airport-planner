#!/bin/bash
# Creates every part of the cloud test. Usage: PROJECT=<id> live/create.sh   Everything it makes is removed by live/delete.sh.
set -euo pipefail
: "${PROJECT:?set PROJECT}"; REGION=us-central1; NAME=backup-planner; export CLOUDSDK_CORE_DISABLE_PROMPTS=1 CLOUDSDK_CORE_PROJECT=$PROJECT
IMAGE=$REGION-docker.pkg.dev/$PROJECT/$NAME/live:1; BUCKET=$PROJECT-$NAME
RUNNER=$NAME-run@$PROJECT.iam.gserviceaccount.com; CLOCK=$NAME-clock@$PROJECT.iam.gserviceaccount.com
gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudscheduler.googleapis.com bigquery.googleapis.com storage.googleapis.com
gcloud iam service-accounts create $NAME-run --display-name="Backup Airport Planner test, jobs"
gcloud iam service-accounts create $NAME-clock --display-name="Backup Airport Planner test, schedules"
gcloud storage buckets create "gs://$BUCKET" --location=$REGION --uniform-bucket-level-access --public-access-prevention --soft-delete-duration=0
bq --project_id="$PROJECT" --location=$REGION mk --dataset "$PROJECT:backup_planner"
bq --project_id="$PROJECT" --location=$REGION query --use_legacy_sql=false < live/tables.sql
gcloud artifacts repositories create $NAME --repository-format=docker --location=$REGION
DOCKER_HOST=$(docker context inspect --format '{{.Endpoints.docker.Host}}'); export DOCKER_HOST
CONFIG=$(mktemp -d); trap 'rm -rf "$CONFIG"' EXIT  # the login is kept only while the image is sent
gcloud auth print-access-token | docker --config "$CONFIG" login -u oauth2accesstoken --password-stdin https://$REGION-docker.pkg.dev
docker tag $NAME-live:1 "$IMAGE"; docker --config "$CONFIG" push -q "$IMAGE"
sleep 20  # new accounts need a moment before they can receive a role
gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --member="serviceAccount:$RUNNER" --role=roles/storage.objectUser --format=none
bq --project_id="$PROJECT" --location=$REGION query --use_legacy_sql=false "GRANT \`roles/bigquery.dataEditor\` ON SCHEMA backup_planner TO 'serviceAccount:$RUNNER'"
# This role lets the jobs start BigQuery work. It gives no access to other data.
gcloud projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$RUNNER" --role=roles/bigquery.jobUser --condition=None --format=none
for TASK in collect decide; do
  gcloud run jobs create $NAME-$TASK --image="$IMAGE" --region=$REGION --service-account="$RUNNER" --args=$TASK --set-env-vars="BUCKET=$BUCKET,DATASET=$PROJECT.backup_planner" \
    --cpu=1 --memory=2Gi --task-timeout=600 --max-retries=2 --tasks=1
  gcloud run jobs add-iam-policy-binding $NAME-$TASK --region=$REGION --member="serviceAccount:$CLOCK" --role=roles/run.invoker --format=none
done
# The schedules start paused. The replays run first.
schedule() { gcloud scheduler jobs create http "$NAME-$1" --location=$REGION --schedule="$2" --time-zone=Etc/UTC --http-method=POST --oauth-service-account-email="$CLOCK" --max-retry-attempts=3 \
  --uri="https://run.googleapis.com/v2/projects/$PROJECT/locations/$REGION/jobs/$NAME-$1:run"; gcloud scheduler jobs pause "$NAME-$1" --location=$REGION; }
schedule collect "50 * * * *"
schedule decide "1 */3 * * *"
