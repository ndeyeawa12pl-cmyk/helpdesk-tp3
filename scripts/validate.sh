#!/bin/bash
for i in {1..10}; do
  curl -fsS http://127.0.0.1/health && exit 0
  sleep 3
done
exit 1
