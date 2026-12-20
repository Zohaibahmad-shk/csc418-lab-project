#!/bin/bash
# LabNotes load generator (CSC418 Lab Project).
#
# Hammers a URL with parallel curl requests for a fixed duration.
# Used by the Jenkins pipeline to drive the notes-api HPA scaling demo.
#
# Usage: load-generate.sh <url> [duration_seconds] [concurrency]
set -e

URL="${1:?Usage: load-generate.sh <url> [duration_seconds] [concurrency]}"
DURATION="${2:-120}"
CONCURRENCY="${3:-10}"

echo "Generating load against $URL for ${DURATION}s with ${CONCURRENCY} parallel clients..."
END=$((SECONDS + DURATION))
TOTAL=0
while [ "$SECONDS" -lt "$END" ]; do
  seq 1 "$CONCURRENCY" \
    | xargs -n 1 -P "$CONCURRENCY" -I{} curl -s -o /dev/null -w "%{http_code}\n" "$URL" \
    > /tmp/labnotes-load-codes.txt || true
  TOTAL=$((TOTAL + CONCURRENCY))
done
echo "Load generation finished: about $TOTAL requests sent."
echo "HTTP status codes seen (last batch):"
sort /tmp/labnotes-load-codes.txt | uniq -c
