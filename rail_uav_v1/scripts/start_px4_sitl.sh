#!/usr/bin/env bash
set -euo pipefail

PX4_DIR="${PX4_DIR:-/home/uav/PX4-Autopilot}"

if [[ ! -x "$PX4_DIR/build/px4_sitl_default/bin/px4" ]]; then
  echo "未找到PX4 SITL编译产物，请先执行："
  echo "  cd $PX4_DIR && make px4_sitl_default -j8"
  exit 1
fi

cd "$PX4_DIR"
export HEADLESS="${HEADLESS:-1}"
exec make px4_sitl gz_x500

