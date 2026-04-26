import json
from dataclasses import asdict

from mcp_secure.core.models import AuditRecord


class AuditLogger:
    def __init__(self, log_path: str = "mcp_secure_audit.ndjson") -> None:
        self._log_path = log_path

    def append(self, record: AuditRecord) -> None:
        payload = asdict(record)
        with open(self._log_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, default=str) + "\n")
