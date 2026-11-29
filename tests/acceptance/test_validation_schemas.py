"""Test di accettazione per la validazione con gli schemi ufficiali (wave 5, task 1).

Stesse regole di ``test_audit.py``: file scritto dal revisore prima della
correzione; i task possono solo rimuovere i marcatori ``xfail`` dei casi che
risolvono.

Contratto che questi test fissano per ``validate_invoice``:
- parametro facoltativo ``reference_date: datetime.date | None`` (default: oggi);
- schema 1.2.3 fino al 10 gennaio 2027, schema 1.2.4 dall'11 gennaio 2027;
- il risultato riporta lo schema usato in ``result["schema_version"]``;
- la validazione non usa mai la rete;
- esiste solo il namespace ufficiale ``.../fatture/v1.2``.

Fonti: schemi pubblicati su fatturapa.gov.it, sezioni "Documentazione valida
dal 1 aprile 2025" (1.2.3) e "Documentazione valida dal 11 gennaio 2027" (1.2.4).
"""

from __future__ import annotations

import socket
from datetime import date
from typing import Any

import pytest

from fatturapa_mcp.tools.validate import validate_invoice
from tests.acceptance.test_audit import _body, _invoice

SWITCH_DATE = date(2027, 1, 11)
BEFORE_SWITCH = date(2027, 1, 10)

_task1 = pytest.mark.xfail(
    strict=True,
    reason="Task 1 (wave 5): validazione con gli schemi ufficiali non ancora attiva",
)


def _with_regime(regime: str) -> str:
    return _invoice().replace("<RegimeFiscale>RF01", f"<RegimeFiscale>{regime}")


def _pa_invoice() -> str:
    """Fattura verso la PA: versione FPA12 e codice ufficio di 6 caratteri."""
    return (
        _invoice()
        .replace('versione="FPR12"', 'versione="FPA12"')
        .replace(
            "<FormatoTrasmissione>FPR12</FormatoTrasmissione>",
            "<FormatoTrasmissione>FPA12</FormatoTrasmissione>",
        )
        .replace(
            "<CodiceDestinatario>AAAAAAA</CodiceDestinatario>",
            "<CodiceDestinatario>AAAAAA</CodiceDestinatario>",
        )
    )


# ---------------------------------------------------------------------------
# Scelta dello schema in base alla data
# ---------------------------------------------------------------------------
@_task1
async def test_schema_123_is_used_until_10_january_2027() -> None:
    result = await validate_invoice(_invoice(), reference_date=BEFORE_SWITCH)
    assert result["valid"] is True
    assert result["schema_version"] == "1.2.3"


@_task1
async def test_schema_124_is_used_from_11_january_2027() -> None:
    result = await validate_invoice(_invoice(), reference_date=SWITCH_DATE)
    assert result["valid"] is True
    assert result["schema_version"] == "1.2.4"


@_task1
async def test_default_reference_date_is_today() -> None:
    expected = "1.2.4" if date.today() >= SWITCH_DATE else "1.2.3"
    result = await validate_invoice(_invoice())
    assert result["schema_version"] == expected


@_task1
async def test_regime_rf21_is_rejected_before_the_switch() -> None:
    result = await validate_invoice(_with_regime("RF21"), reference_date=BEFORE_SWITCH)
    assert result["valid"] is False


@_task1
async def test_regime_rf21_is_accepted_from_the_switch() -> None:
    result = await validate_invoice(_with_regime("RF21"), reference_date=SWITCH_DATE)
    assert result["valid"] is True


# ---------------------------------------------------------------------------
# Contenuto dei risultati
# ---------------------------------------------------------------------------
@_task1
async def test_errors_name_the_wrong_field() -> None:
    xml = _invoice(bodies=[_body(tipo="TD99")])
    result = await validate_invoice(xml, reference_date=BEFORE_SWITCH)
    assert result["valid"] is False
    assert any("TipoDocumento" in error for error in result["errors"])


@_task1
async def test_invoice_to_public_administration_is_valid() -> None:
    result = await validate_invoice(_pa_invoice(), reference_date=BEFORE_SWITCH)
    assert result["valid"] is True


@_task1
async def test_nonexistent_v13_namespace_is_rejected() -> None:
    xml = _invoice().replace("/fatture/v1.2", "/fatture/v1.3")
    result = await validate_invoice(xml, reference_date=BEFORE_SWITCH)
    assert result["valid"] is False


# ---------------------------------------------------------------------------
# Sicurezza: nessuna connessione di rete durante la validazione
# ---------------------------------------------------------------------------
async def test_validation_never_opens_network_connections(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _no_network(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("validate_invoice ha tentato una connessione di rete")

    monkeypatch.setattr(socket, "socket", _no_network)
    monkeypatch.setattr(socket, "create_connection", _no_network)
    result = await validate_invoice(_invoice())
    assert result["valid"] is True
