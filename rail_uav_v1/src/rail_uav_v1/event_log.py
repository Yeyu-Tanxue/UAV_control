from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
from typing import TextIO

from .demo import RecognitionResult


class DemoEventLogger:
    """将 Demo 状态迁移和识别结果写入 CSV。"""

    _fieldnames = (
        "timestamp_utc",
        "state",
        "cycle",
        "label",
        "confidence",
        "recognition_elapsed_s",
        "detail",
    )

    def __init__(self, output_path: str | Path) -> None:
        self.output_path = Path(output_path)
        self._stream: TextIO | None = None
        self._writer: csv.DictWriter[str] | None = None

    def start(self) -> None:
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self._stream = self.output_path.open("w", newline="", encoding="utf-8-sig")
        self._writer = csv.DictWriter(self._stream, fieldnames=self._fieldnames)
        self._writer.writeheader()
        self._stream.flush()

    def record(
        self,
        state: str,
        cycle: int | None = None,
        result: RecognitionResult | None = None,
        detail: str = "",
    ) -> None:
        if self._writer is None or self._stream is None:
            raise RuntimeError("事件记录器尚未启动")
        self._writer.writerow(
            {
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "state": state,
                "cycle": "" if cycle is None else cycle,
                "label": "" if result is None else result.label,
                "confidence": "" if result is None else f"{result.confidence:.3f}",
                "recognition_elapsed_s": (
                    "" if result is None else f"{result.elapsed_s:.3f}"
                ),
                "detail": detail,
            }
        )
        self._stream.flush()

    def close(self) -> None:
        if self._stream is not None:
            self._stream.close()
            self._stream = None
        self._writer = None
