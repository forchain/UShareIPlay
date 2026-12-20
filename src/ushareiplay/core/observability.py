from __future__ import annotations

import json
import logging
import os
import queue
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from ushareiplay.core.paths import artifacts_paths


EVENTS_SCHEMA_VERSION = 1
STATUS_SCHEMA_VERSION = 1


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def new_run_id() -> str:
    # short, filesystem-friendly
    return datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]


@dataclass
class Observability:
    run_id: str
    artifacts_root_rel: str = "artifacts"
    _lines: queue.Queue = field(default_factory=queue.Queue, init=False, repr=False, compare=False)
    _writer_lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False, compare=False)
    _writer: Optional[threading.Thread] = field(default=None, init=False, repr=False, compare=False)

    def paths(self):
        return artifacts_paths(self.run_id, root_rel=self.artifacts_root_rel)

    def emit(
        self,
        event: str,
        *,
        level: str = "INFO",
        ctx: Optional[Dict[str, Any]] = None,
        trace_id: Optional[str] = None,
    ) -> None:
        payload: Dict[str, Any] = {
            "schema_version": EVENTS_SCHEMA_VERSION,
            "ts": _now_iso(),
            "level": level,
            "event": event,
            "run_id": self.run_id,
            "ctx": ctx or {},
        }
        if trace_id:
            payload["trace_id"] = trace_id

        line = json.dumps(payload, ensure_ascii=False) + "\n"
        self._ensure_writer()
        self._lines.put(line)

    def flush(self) -> None:
        if self._writer is not None:
            self._lines.join()

    def _ensure_writer(self) -> None:
        if self._writer is not None:
            return
        with self._writer_lock:
            if self._writer is not None:
                return
            writer = threading.Thread(
                target=self._write_loop,
                name=f"observability-writer-{self.run_id}",
                daemon=True,
            )
            self._writer = writer
            writer.start()

    def _write_loop(self) -> None:
        while True:
            line = self._lines.get()
            try:
                self._append_line(line)
            except Exception:
                logging.getLogger(__name__).exception("Failed to write observability event")
            finally:
                self._lines.task_done()

    def _append_line(self, line: str) -> None:
        p = self.paths().events_jsonl
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as f:
            f.write(line)

    def write_status(self, status: Dict[str, Any]) -> Path:
        p = self.paths().status_json
        p.parent.mkdir(parents=True, exist_ok=True)
        body = dict(status)
        body.setdefault("schema_version", STATUS_SCHEMA_VERSION)
        body.setdefault("run_id", self.run_id)
        body.setdefault("ts", _now_iso())
        payload = json.dumps(body, ensure_ascii=False, indent=2) + "\n"
        # Write via a temp file + atomic replace so readers never see a truncated file.
        tmp = p.with_suffix(p.suffix + ".tmp")
        tmp.write_text(payload, encoding="utf-8")
        os.replace(tmp, p)
        return p

