#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
python -m rail_uav_v1.cli takeoff-land \
  --config config/sitl_takeoff_land.json \
  --confirm-sitl

