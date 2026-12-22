"""Yapılandırılmış (JSON) log düzeni.

``ADAPT_LOG_FORMAT=json`` verilirse API ve ajan süreci her olayı tek satırlık JSON olarak
yazar (zaman, düzey, kaynak, mesaj ve ek alanlar). Böylece loglar merkezi bir toplayıcıya
(ör. Loki, Elasticsearch) olduğu gibi aktarılabilir. Varsayılan ``text``: davranış değişmez.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

# LogRecord'un kendi alanları; bunların dışındaki her şey (extra=...) JSON'a eklenir.
_RESERVED = set(vars(logging.LogRecord("", 0, "", 0, "", (), None))) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        body: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname.lower(),
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for key, value in vars(record).items():
            if key not in _RESERVED and not key.startswith("_"):
                body[key] = value
        if record.exc_info:
            body["exc"] = self.formatException(record.exc_info)
        return json.dumps(body, ensure_ascii=False, default=str)


def configure_logging(fmt: str = "text", level: int = logging.INFO) -> None:
    """Kök logger'ı ayarlar. Birden fazla çağrılırsa önceki adapt işleyicisini değiştirir."""
    root = logging.getLogger()
    for handler in list(root.handlers):
        if getattr(handler, "_adapt", False):
            root.removeHandler(handler)
    handler = logging.StreamHandler(sys.stdout)
    handler._adapt = True  # type: ignore[attr-defined]
    handler.setFormatter(JsonFormatter() if fmt == "json"
                         else logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root.addHandler(handler)
    root.setLevel(level)
