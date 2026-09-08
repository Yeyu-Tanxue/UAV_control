#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
python -m rail_uav_v1.cli mock-demo \
  --config config/sitl_mock_recognition_demo.json \
  --confirm-sitl
