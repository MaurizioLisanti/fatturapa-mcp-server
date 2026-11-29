"""Test di accettazione derivati dall'audit con fatture sintetiche (wave 5).

REGOLE DI QUESTO FILE
- Lo ha scritto il revisore, non chi implementa le correzioni.
- Ogni caso descrive il comportamento CORRETTO secondo le regole FatturaPA / SdI.
- I casi marcati ``xfail(strict=True)`` documentano un difetto noto della
  versione 0.3.2: oggi falliscono, e la suite resta verde.
- Quando un task corregge un difetto, il caso passa e ``strict=True`` fa fallire
  la suite: il task DEVE togliere il marcatore di quel caso, e solo quello.
- Nessun'altra modifica e' ammessa: niente casi rimossi, indeboliti o riscritti.

Tutti i dati sono sintetici: P.IVA con checksum valido ma inventate, nessun dato
reale di clienti o fornitori.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from fatturapa_mcp.tools.anomalies import find_invoice_anomalies
from fatturapa_mcp.tools.check_piva import check_piva
from fatturapa_mcp.tools.extract import extract_invoice_data
from fatturapa_mcp.tools.report import generate_invoice_report
from fatturapa_mcp.tools.sdi_errors import lookup_sdi_error
from fatturapa_mcp.tools.validate import validate_invoice

NS = "http://ivaservizi.agenziaentrate.gov.it/docs/xsd/fatture/v1.2"


# ---------------------------------------------------------------------------
# Costruttori di fatture sintetiche
# ---------------------------------------------------------------------------
def _header(supplier: str = "Fornitore Sintetico Srl") -> str:
    return f"""
  <FatturaElettronicaHeader>
    <DatiTrasmissione>
      <IdTrasmittente><IdPaese>IT</IdPaese><IdCodice>12345678903</IdCodice>
      </IdTrasmittente>
      <ProgressivoInvio>00001</ProgressivoInvio>
      <FormatoTrasmissione>FPR12</FormatoTrasmissione>
      <CodiceDestinatario>AAAAAAA</CodiceDestinatario>
    </DatiTrasmissione>
    <CedentePrestatore>
      <DatiAnagrafici>
        <IdFiscaleIVA><IdPaese>IT</IdPaese><IdCodice>12345678903</IdCodice>
        </IdFiscaleIVA>
        <Anagrafica><Denominazione>{supplier}</Denominazione></Anagrafica>
        <RegimeFiscale>RF01</RegimeFiscale>
      </DatiAnagrafici>
      <Sede><Indirizzo>Via Prova 1</Indirizzo><CAP>00100</CAP>
        <Comune>Roma</Comune><Nazione>IT</Nazione></Sede>
    </CedentePrestatore>
    <CessionarioCommittente>
      <DatiAnagrafici>
        <IdFiscaleIVA><IdPaese>IT</IdPaese><IdCodice>98765432103</IdCodice>
        </IdFiscaleIVA>
        <Anagrafica><Denominazione>Cliente Sintetico Spa</Denominazione>
        </Anagrafica>
      </DatiAnagrafici>
      <Sede><Indirizzo>Corso Prova 2</Indirizzo><CAP>10100</CAP>
        <Comune>Torino</Comune><Nazione>IT</Nazione></Sede>
    </CessionarioCommittente>
  </FatturaElettronicaHeader>"""


def _body(
    tipo: str = "TD01",
    divisa: str = "EUR",
    data: str = "2026-06-30",
    numero: str = "2026/001",
    totale: str = "244.00",
    imponibile: str = "200.00",
    imposta: str = "44.00",
) -> str:
    return f"""
  <FatturaElettronicaBody>
    <DatiGenerali>
      <DatiGeneraliDocumento>
        <TipoDocumento>{tipo}</TipoDocumento>
        <Divisa>{divisa}</Divisa>
        <Data>{data}</Data>
        <Numero>{numero}</Numero>
        <ImportoTotaleDocumento>{totale}</ImportoTotaleDocumento>
      </DatiGeneraliDocumento>
    </DatiGenerali>
    <DatiBeniServizi>
      <DettaglioLinee>
        <NumeroLinea>1</NumeroLinea><Descrizione>Servizio di prova</Descrizione>
        <Quantita>1.00</Quantita><PrezzoUnitario>{imponibile}</PrezzoUnitario>
        <PrezzoTotale>{imponibile}</PrezzoTotale><AliquotaIVA>22.00</AliquotaIVA>
      </DettaglioLinee>
      <DatiRiepilogo>
        <AliquotaIVA>22.00</AliquotaIVA>
        <ImponibileImporto>{imponibile}</ImponibileImporto>
        <Imposta>{imposta}</Imposta><EsigibilitaIVA>I</EsigibilitaIVA>
      </DatiRiepilogo>
    </DatiBeniServizi>
    <DatiPagamento>
      <CondizioniPagamento>TP02</CondizioniPagamento>
      <DettaglioPagamento><ModalitaPagamento>MP05</ModalitaPagamento>
        <ImportoPagamento>{totale}</ImportoPagamento></DettaglioPagamento>
    </DatiPagamento>
  </FatturaElettronicaBody>"""


def _invoice(
    header: str | None = None,
    bodies: list[str] | None = None,
    encoding: str = "UTF-8",
    doctype: str = "",
) -> str:
    header = _header() if header is None else header
    bodies = [_body()] if bodies is None else bodies
    return (
        f'<?xml version="1.0" encoding="{encoding}"?>\n{doctype}'
        f'<p:FatturaElettronica xmlns:p="{NS}" versione="FPR12">'
        f"{header}{''.join(bodies)}\n</p:FatturaElettronica>"
    )


def _without(xml: str, tag: str) -> str:
    """Rimuove il primo blocco <tag>...</tag>."""
    start = xml.index(f"<{tag}>")
    end = xml.index(f"</{tag}>") + len(f"</{tag}>")
    return xml[:start] + xml[end:]


def _defect(number: int, description: str) -> pytest.MarkDecorator:
    return pytest.mark.xfail(
        strict=True, reason=f"Difetto noto n. {number} (v0.3.2): {description}"
    )


# ---------------------------------------------------------------------------
# validate_invoice — difetto n. 1: validazione solo strutturale
# ---------------------------------------------------------------------------
async def test_v01_valid_invoice_is_valid() -> None:
    result = await validate_invoice(_invoice())
    assert result["valid"] is True


@pytest.mark.parametrize(
    "xml",
    [
        pytest.param(
            _invoice(bodies=[_body(tipo="TD99")]),
            id="V02-tipo-documento-TD99",
            marks=_defect(1, "TipoDocumento inesistente accettato"),
        ),
        pytest.param(
            _invoice(bodies=[_body(divisa="EURO")]),
            id="V03-divisa-EURO",
            marks=_defect(1, "Divisa non ISO 4217 accettata"),
        ),
        pytest.param(
            _without(_invoice(), "DatiTrasmissione"),
            id="V04-senza-DatiTrasmissione",
            marks=_defect(1, "blocco obbligatorio mancante accettato"),
        ),
        pytest.param(
            _without(_invoice(), "CedentePrestatore"),
            id="V05-senza-CedentePrestatore",
            marks=_defect(1, "blocco obbligatorio mancante accettato"),
        ),
        pytest.param(
            _invoice(bodies=[_body(data="2026-13-45")]),
            id="V06-data-impossibile",
            marks=_defect(1, "data impossibile accettata"),
        ),
        pytest.param(
            _invoice(bodies=[_body(totale="abc")]),
            id="V07-importo-non-numerico",
            marks=_defect(1, "importo non numerico accettato"),
        ),
        pytest.param(_invoice()[:-30], id="V08-xml-malformato"),
    ],
)
async def test_invalid_invoice_is_rejected(xml: str) -> None:
    result = await validate_invoice(xml)
    assert result["valid"] is False
    assert result["errors"], "una fattura scartata deve spiegare il motivo"


# ---------------------------------------------------------------------------
# lookup_sdi_error — difetto n. 6: descrizioni non allineate
# (altri codici verranno aggiunti dopo la verifica sull'Allegato A ufficiale)
# ---------------------------------------------------------------------------
@_defect(6, "00001 descritto come 'File gia ricevuto'")
async def test_s01_code_00001_is_invalid_file_name() -> None:
    result = await lookup_sdi_error("00001")
    description = result["description"].lower()
    assert "nome" in description
    assert "non valid" in description


# ---------------------------------------------------------------------------
# extract_invoice_data — difetto n. 5: codifica dichiarata ignorata
# ---------------------------------------------------------------------------
@_defect(5, "XML ISO-8859-1 decodificato come UTF-8")
async def test_e01_declared_latin1_encoding_is_respected() -> None:
    xml = _invoice(header=_header("Società Ùno Srl"), encoding="ISO-8859-1")
    result = await extract_invoice_data(xml)
    assert result["supplier_name"] == "Società Ùno Srl"


# ---------------------------------------------------------------------------
# generate_invoice_report — difetti n. 2, 3, 4
# ---------------------------------------------------------------------------
@_defect(2, "nota di credito TD04 sommata invece che sottratta")
async def test_r01_credit_note_is_subtracted() -> None:
    credit_note = _invoice(
        bodies=[
            _body(
                tipo="TD04",
                numero="NC/001",
                totale="122.00",
                imponibile="100.00",
                imposta="22.00",
            )
        ]
    )
    result = await generate_invoice_report([_invoice(), credit_note])
    assert result["total_amount"] == pytest.approx(122.0)


@_defect(3, "importi in valute diverse sommati in un unico totale")
async def test_r02_different_currencies_are_not_summed() -> None:
    usd = _invoice(bodies=[_body(divisa="USD", numero="2026/002")])
    result = await generate_invoice_report([_invoice(), usd])
    assert result["total_amount"] != pytest.approx(488.0)


@_defect(4, "di un lotto viene analizzata solo la prima fattura")
async def test_r03_all_invoices_of_a_batch_are_counted() -> None:
    batch = _invoice(bodies=[_body(), _body(numero="2026/002")])
    result = await generate_invoice_report([batch])
    assert result["total_invoices"] == 2
    assert result["total_amount"] == pytest.approx(488.0)


# ---------------------------------------------------------------------------
# Controlli che il README dichiara solidi: devono restare verdi
# ---------------------------------------------------------------------------
async def test_x01_xxe_does_not_read_local_files(tmp_path: Path) -> None:
    secret = tmp_path / "segreto.txt"
    secret.write_text("CONTENUTO-RISERVATO", encoding="utf-8")
    doctype = (
        f'<!DOCTYPE p:FatturaElettronica [<!ENTITY xxe SYSTEM "{secret.as_uri()}">]>\n'
    )
    xml = _invoice(header=_header("&xxe;"), doctype=doctype)
    try:
        result = await extract_invoice_data(xml)
    except Exception:  # noqa: BLE001 - un rifiuto esplicito e' un esito sicuro
        return
    assert "CONTENUTO-RISERVATO" not in str(result)


async def test_a01_total_mismatch_is_detected() -> None:
    result = await find_invoice_anomalies(_invoice(bodies=[_body(totale="999.00")]))
    codes = {anomaly["code"] for anomaly in result["anomalies"]}
    assert "TOTAL_MISMATCH" in codes


async def test_a02_valid_invoice_has_no_anomalies() -> None:
    result = await find_invoice_anomalies(_invoice())
    assert result["anomalies_found"] == 0


async def test_p01_valid_vat_checksum() -> None:
    result = await check_piva("12345678903")
    assert result["valid"] is True


async def test_p02_invalid_vat_checksum() -> None:
    result = await check_piva("12345678901")
    assert result["valid"] is False
