from pathlib import Path

import pytest

from conftest import IMAGE
from forense.agents.manifests import load_manifests
from forense.core.catalog import ToolCatalog, ToolEntry
from forense.domain.errors import ToolNotValidatedError
from forense.domain.models import ValidationStatus

PROD: dict = {}
DEV = {"FORENSE_MODO": "desarrollo"}

EXPECTED_AGENTS = 23
LOCK = Path(__file__).resolve().parents[1] / "containers" / "tools.lock.yaml"

GOOD = dict(nombre="sleuthkit", tipo="contenedor", version="4.12", imagen=IMAGE,
            validada=True, informe_validacion="validation/informes/sleuthkit.md")


# M-11
def test_se_cargan_todos_los_manifiestos():
    manifests = load_manifests()
    assert len(manifests) == EXPECTED_AGENTS
    assert all({"tareas", "herramientas", "reglas"} <= set(m) for m in manifests.values())


# M-09
def test_toda_herramienta_de_los_manifiestos_esta_en_el_catalogo():
    catalog = ToolCatalog.load(LOCK)
    declared = {tool for m in load_manifests().values() for tool in m["herramientas"]}
    assert declared and declared <= catalog.names()


def test_el_catalogo_entregado_no_permite_ejecutar_nada():
    catalog = ToolCatalog.load(LOCK)
    for name in catalog.names():
        with pytest.raises(ToolNotValidatedError):
            catalog.resolve(name, PROD)
        with pytest.raises(ToolNotValidatedError):
            catalog.resolve(name, DEV)  # sin digest no corre ni en desarrollo


@pytest.mark.parametrize(
    "overrides",
    [{"validada": False}, {"informe_validacion": ""}, {"version": ""}, {"imagen": ""},
     {"imagen": "sleuthkit:latest"}, {"imagen": "sleuthkit@sha256:basura"}, {"tipo": "remota"}],
)
def test_resolucion_cerrada(overrides):
    catalog = ToolCatalog([ToolEntry(**{**GOOD, **overrides})])
    with pytest.raises(ToolNotValidatedError):
        catalog.resolve("sleuthkit", PROD)
    with pytest.raises(ToolNotValidatedError):
        catalog.resolve("no-existe", PROD)


def test_herramienta_validada_produce_un_toolspec():
    spec = ToolCatalog([ToolEntry(**GOOD)]).spec("sleuthkit", ("mmls", "/evidence/0"), environ=PROD)
    assert (spec.image_ref, spec.tool_version) == (IMAGE, "4.12")
    assert spec.validation_status is ValidationStatus.VALIDADA


# Modo desarrollo: se puede ejecutar sin validar, pero nunca sin digest ni sin marca
UNVALIDATED = {**GOOD, "validada": False, "informe_validacion": ""}


def test_en_desarrollo_corre_sin_validar_y_queda_marcada():
    catalog = ToolCatalog([ToolEntry(**UNVALIDATED)])
    with pytest.raises(ToolNotValidatedError):
        catalog.spec("sleuthkit", ("mmls",), environ=PROD)
    spec = catalog.spec("sleuthkit", ("mmls",), environ=DEV)
    assert spec.validation_status is ValidationStatus.SIN_VALIDAR


@pytest.mark.parametrize(
    "overrides", [{"imagen": ""}, {"imagen": "sleuthkit:latest"}, {"version": ""}, {"tipo": "remota"}]
)
def test_ni_en_desarrollo_se_ejecuta_sin_digest_o_version(overrides):
    catalog = ToolCatalog([ToolEntry(**{**UNVALIDATED, **overrides})])
    with pytest.raises(ToolNotValidatedError):
        catalog.resolve("sleuthkit", DEV)
