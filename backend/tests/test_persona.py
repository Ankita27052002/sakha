from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from ved.persona.persona import PERSONAS_DIR, load_persona


def test_default_persona_loads() -> None:
    ved = load_persona("default_boyfriend")
    assert ved.name == "Ved"
    assert ved.age >= 18
    assert "greeting" in ved.behaviors


def write_persona(tmp_path: Path, **changes: object) -> None:
    data = yaml.safe_load((PERSONAS_DIR / "default_boyfriend.yaml").read_text(encoding="utf-8"))
    data.update(changes)
    (tmp_path / "p.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")


def test_minor_persona_is_rejected(tmp_path: Path) -> None:
    write_persona(tmp_path, age=17)
    with pytest.raises(ValidationError):
        load_persona("p", tmp_path)


def test_unknown_field_is_rejected(tmp_path: Path) -> None:
    write_persona(tmp_path, nsfw=True)
    with pytest.raises(ValidationError):
        load_persona("p", tmp_path)


def test_missing_persona_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_persona("nope", tmp_path)
