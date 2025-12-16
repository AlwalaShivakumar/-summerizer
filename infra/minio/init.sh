#!/bin/sh
set -e

echo "Configuring MinIO at $S3_ENDPOINT; bucket=$S3_BUCKET"

mc alias set local "$S3_ENDPOINT" "$S3_ACCESS_KEY_ID" "$S3_SECRET_ACCESS_KEY"

mc mb --ignore-existing "local/$S3_BUCKET" || true

mc anonymous set none "local/$S3_BUCKET" || true

echo "MinIO init complete."
