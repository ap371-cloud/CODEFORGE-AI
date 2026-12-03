import json
import logging

from codeforge.logging import JsonFormatter


def test_json_formatter_emits_structured_record() -> None:
    record = logging.LogRecord(
        name="codeforge.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="check complete",
        args=(),
        exc_info=None,
    )
    record.context = {"task_id": "task_001"}
    payload = json.loads(JsonFormatter().format(record))
    assert payload["message"] == "check complete"
    assert payload["level"] == "INFO"
    assert payload["context"] == {"task_id": "task_001"}
    assert "timestamp" in payload
