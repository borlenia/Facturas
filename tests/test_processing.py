import importlib.machinery
import importlib.util
import sys
import types
from datetime import datetime
from pathlib import Path

import pytest


def _load_module():
    module_path = Path(__file__).resolve().parents[1] / "Lectura 01"

    if "pdfplumber" not in sys.modules:
        pdf_stub = types.SimpleNamespace()

        def _pdf_open(*_args, **_kwargs):  # pragma: no cover - sólo evita dependencias externas
            raise RuntimeError("pdfplumber no está disponible en el entorno de tests")

        pdf_stub.open = _pdf_open
        sys.modules["pdfplumber"] = pdf_stub

    if "openpyxl" not in sys.modules:
        openpyxl_stub = types.ModuleType("openpyxl")

        def _load_workbook(*_args, **_kwargs):  # pragma: no cover - las pruebas no tocan Excel
            raise RuntimeError("openpyxl no está disponible en el entorno de tests")

        openpyxl_stub.load_workbook = _load_workbook
        sys.modules["openpyxl"] = openpyxl_stub

    if "openpyxl.utils" not in sys.modules:
        utils_stub = types.ModuleType("openpyxl.utils")

        def _get_column_letter(idx):  # pragma: no cover - stub mínimo para importación
            return f"X{idx}"

        utils_stub.get_column_letter = _get_column_letter
        sys.modules["openpyxl.utils"] = utils_stub

    loader = importlib.machinery.SourceFileLoader("lectura", str(module_path))
    spec = importlib.util.spec_from_loader("lectura", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def factura_module():
    return _load_module()


def test_normalize_period_short_formats_dates(factura_module):
    func = factura_module._normalize_period_short
    assert func("05.01.2024 a 15.02.2024") == "05/01 a 15/02"


def test_normalize_period_short_returns_original_text(factura_module):
    text = "Periodo especial sin fechas"
    assert factura_module._normalize_period_short(text) == text


def test_extract_gas_treto_handles_thousands_separator(factura_module):
    sample_text = "\n".join(
        [
            "Encabezado",
            "Nº de factura: AAA Fecha límite de pago 15.02.2024",
            "Otros datos 01.02.2024 01.01.2024 31.01.2024 15.02.2024 1.234,56€",
            "Pie",
        ]
    )
    fe, fc, per, amt = factura_module.extract_gas_treto(sample_text)
    assert fe == datetime(2024, 2, 1)
    assert fc == datetime(2024, 2, 15)
    assert per == "01.01.2024 a 31.01.2024"
    assert amt == "1234.56"
    assert pytest.approx(float(amt), rel=1e-9) == 1234.56
