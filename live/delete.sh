#!/bin/bash
# Deletes every part that live/create.sh made, and nothing else. Usage: PROJECT=<id> live/delete.sh
set -uo pipefail
: "${PROJECT:?set PROJECT}"; REGION=us-central1; NAME=backup-planner; export CLOUDSDK_CORE_DISABLE_PROMPTS=1 CLOUDSDK_CORE_PROJECT=$PROJECT
RUNNER=$NAME-run@$PROJECT.iam.gserviceaccount.com; CLOCK=$NAME-clock@$PROJECT.iam.gserviceaccount.com
for TASK in collect decide; do
  gcloud scheduler jobs delete $NAME-$TASK --location=$REGION
  gcloud run jobs delete $NAME-$TASK --region=$REGION
done
gcloud artifacts repositories delete $NAME --location=$REGION
bq --project_id="$PROJECT" --location=$REGION rm -r -f --dataset "$PROJECT:backup_planner"
gcloud storage rm --recursive "gs://$PROJECT-$NAME"
gcloud projects remove-iam-policy-binding "$PROJECT" --member="serviceAccount:$RUNNER" --role=roles/bigquery.jobUser --condition=None --format=none
gcloud iam service-accounts delete "$RUNNER"
gcloud iam service-accounts delete "$CLOCK"
