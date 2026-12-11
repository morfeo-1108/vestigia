"""Carga de los manifiestos agent.yaml incluidos en el paquete."""

from __future__ import annotations

from importlib import resources

import yaml


def load_manifests() -> dict[str, dict]:
    manifests: dict[str, dict] = {}
    for entry in resources.files("forense.agents").iterdir():
        manifest = entry / "agent.yaml"
        if entry.is_dir() and manifest.is_file():
            data = yaml.safe_load(manifest.read_text(encoding="utf-8"))
            manifests[data["nombre"]] = data
    return manifests
