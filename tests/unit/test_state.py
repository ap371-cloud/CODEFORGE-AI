from pathlib import Path

import pytest

from codeforge.state import StateCorruptError, StateStore, default_state


def test_store_creates_default_state(tmp_path: Path) -> None:
    store = StateStore(tmp_path / "nested" / "pipeline.json")
    state = store.load()
    assert state == default_state()
    assert store.path.exists()


def test_update_persists_changes(tmp_path: Path) -> None:
    store = StateStore(tmp_path / "pipeline.json")

    def add_repository(state: dict) -> None:
        state["repositories"].append({"id": "click", "name": "pallets/click"})

    store.update(add_repository)
    reloaded = StateStore(store.path).load()
    assert reloaded["repositories"] == [{"id": "click", "name": "pallets/click"}]
    assert not store.path.with_suffix(".json.tmp").exists()


def test_corrupt_state_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "pipeline.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(StateCorruptError, match="not valid JSON"):
        StateStore(path).load()


def test_non_object_state_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "pipeline.json"
    path.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(StateCorruptError, match="root is not an object"):
        StateStore(path).load()


def test_missing_keys_are_backfilled(tmp_path: Path) -> None:
    path = tmp_path / "pipeline.json"
    path.write_text('{"schema_version": 1}', encoding="utf-8")
    state = StateStore(path).load()
    assert state["tasks"] == []
    assert state["tests"] == {}
    assert state["references"] == {}
