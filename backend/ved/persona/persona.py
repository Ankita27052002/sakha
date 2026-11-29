"""Persona presets: YAML files in <repo>/personas (spec section 3.5)."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

PERSONAS_DIR = Path(__file__).resolve().parents[3] / "personas"


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Personality(_Model):
    outside: list[str]
    inside: list[str]
    possessive_style: str


class Persona(_Model):
    id: str
    name: str
    age: int = Field(ge=18)  # personas are always adults
    role: str
    personality: Personality
    speaking_style: list[str]
    behaviors: dict[str, str]
    sample_lines: list[str]


def load_persona(persona_id: str, directory: Path = PERSONAS_DIR) -> Persona:
    path = directory / f"{persona_id}.yaml"
    return Persona.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
