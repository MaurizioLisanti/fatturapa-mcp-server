"""Tests for the validate_invoice tool."""

from pathlib import Path

import pytest

from fatturapa_mcp.tools.validate import validate_invoice
from tests.conftest import MockCtx

# Well-formed XML that fails XSD because the required `versione` attribute is
# absent — used to test structural (non-parse) validation failure.
_MISSING_VERSIONE = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    "<p:FatturaElettronica"
    ' xmlns:p="http://ivaservizi.agenziaentrate.gov.it/docs/xsd/fatture/v1.2">'
    "<FatturaElettronicaHeader/>"
    "<FatturaElettronicaBody/>"
    "</p:FatturaElettronica>"
)

# Well-formed XML whose namespace is not a recognised FatturaPA namespace.
_UNKNOWN_NAMESPACE = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<ns:FatturaElettronica xmlns:ns="http://example.com/unknown" versione="FPR12">'
    "<FatturaElettronicaHeader/>"
    "<FatturaElettronicaBody/>"
    "</ns:FatturaElettronica>"
)


class TestValidateInvoice:
    """Contract tests for validate_invoice."""

    async def test_v13_namespace_is_rejected(self, valid_v13_xml: str) -> None:
        """The v1.3 namespace was never published by AdE, so it is not accepted."""
        result = await validate_invoice(valid_v13_xml)
        assert result["valid"] is False
        assert result["version"] == "unknown"
        assert result["schema_version"] == "unknown"

    async def test_valid_v12_passes(self, valid_v12_xml: str) -> None:
        """Valid v1.2 invoice returns valid=True with correct version."""
        result = await validate_invoice(valid_v12_xml)
        assert result["valid"] is True
        assert result["version"] == "1.2"
        assert result["errors"] == []

    async def test_malformed_xml_fails(self, invalid_xml: str) -> None:
        """Malformed (unparseable) XML returns valid=False with a parse error."""
        result = await validate_invoice(invalid_xml)
        assert result["valid"] is False
        assert result["version"] == "unknown"
        assert len(result["errors"]) > 0

    async def test_unknown_namespace_fails(self) -> None:
        """XML with an unrecognised namespace returns valid=False, version unknown."""
        result = await validate_invoice(_UNKNOWN_NAMESPACE)
        assert result["valid"] is False
        assert result["version"] == "unknown"
        assert "Unrecognised FatturaPA namespace" in result["errors"][0]

    async def test_xsd_structural_violation_fails(self) -> None:
        """Well-formed XML violating the XSD (missing versione) returns valid=False."""
        result = await validate_invoice(_MISSING_VERSIONE)
        assert result["valid"] is False
        assert result["version"] == "1.2"
        assert len(result["errors"]) > 0

    @pytest.mark.parametrize("encoding", ["ISO-8859-1", "windows-1252"])
    async def test_declared_encoding_does_not_garble_accents(
        self, valid_v12_xml: str, encoding: str
    ) -> None:
        """Accents in already decoded text survive a non-UTF-8 XML declaration."""
        xml = valid_v12_xml.replace("UTF-8", encoding).replace("Test F", "È F")
        result = await validate_invoice(xml)
        assert result["errors"] == []
        assert result["valid"] is True

    async def test_signature_is_checked_with_the_bundled_schema(
        self, valid_v12_xml: str
    ) -> None:
        """An incomplete signature is reported using the local xmldsig schema."""
        signature = '<ds:Signature xmlns:ds="http://www.w3.org/2000/09/xmldsig#"/>'
        closing = "</p:FatturaElettronica>"
        xml = valid_v12_xml.replace(closing, signature + closing)
        result = await validate_invoice(xml)
        assert result["valid"] is False
        assert "Signature" in result["errors"][0]

    async def test_entity_reference_is_reported(self, valid_v12_xml: str) -> None:
        """A document using entities gets a result, not an internal error."""
        doctype = '<!DOCTYPE p:FatturaElettronica [<!ENTITY a "Acme">]>\n'
        xml = valid_v12_xml.replace("<p:Fatt", doctype + "<p:Fatt", 1)
        result = await validate_invoice(xml.replace("Test Fornitore", "&a;"))
        assert result["valid"] is False
        assert "Entity references" in result["errors"][0]

    async def test_error_list_is_capped(self, valid_v12_xml: str) -> None:
        """A document with many errors does not flood the client."""
        start = valid_v12_xml.index("<DettaglioLinee>")
        end = valid_v12_xml.index("<DatiRiepilogo>")
        line = valid_v12_xml[start:end].replace("22.00", "abc")
        xml = valid_v12_xml[:start] + line * 80 + valid_v12_xml[end:]
        result = await validate_invoice(xml)
        assert len(result["errors"]) == 51
        assert result["errors"][-1].endswith("more errors")

    async def test_xsd_not_found(
        self, valid_v12_xml: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Missing XSD file produces a clear error message instead of an exception."""
        import fatturapa_mcp.tools.validate as mod

        monkeypatch.setattr(mod, "_SCHEMAS_DIR", Path("/nonexistent/schemas"))
        result = await validate_invoice(valid_v12_xml)
        assert result["valid"] is False
        assert result["version"] == "1.2"
        assert "XSD schema not found" in result["errors"][0]


class TestValidateInvoiceCtxLogging:
    """Verify ctx log calls are emitted with correct structure."""

    async def test_valid_invoice_emits_start_and_done(self, valid_v12_xml: str) -> None:
        """A valid invoice produces exactly two info log entries."""
        ctx = MockCtx()
        await validate_invoice(valid_v12_xml, ctx=ctx)  # type: ignore[arg-type]
        assert len(ctx.infos) == 2
        assert len(ctx.errors) == 0

    async def test_malformed_xml_emits_error_log(self, invalid_xml: str) -> None:
        """A parse error routes the done log to ctx.error."""
        ctx = MockCtx()
        await validate_invoice(invalid_xml, ctx=ctx)  # type: ignore[arg-type]
        assert len(ctx.errors) == 1

    async def test_unknown_namespace_emits_error_log(self) -> None:
        """Unknown namespace routes the done log to ctx.error."""
        ctx = MockCtx()
        await validate_invoice(_UNKNOWN_NAMESPACE, ctx=ctx)  # type: ignore[arg-type]
        assert len(ctx.errors) == 1

    async def test_missing_xsd_emits_warning_log(
        self, valid_v12_xml: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Missing XSD file routes the done log to ctx.warning."""
        import fatturapa_mcp.tools.validate as mod

        ctx = MockCtx()
        monkeypatch.setattr(mod, "_SCHEMAS_DIR", Path("/nonexistent/schemas"))
        await validate_invoice(valid_v12_xml, ctx=ctx)  # type: ignore[arg-type]
        assert len(ctx.warnings) == 1


class TestValidateInvoiceFilePath:
    """Tests for the file_path / roots-check integration."""

    async def test_file_path_reads_and_validates(
        self, valid_v12_xml: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Providing a file_path within allowed roots reads and validates the file."""
        invoice = tmp_path / "invoice.xml"
        invoice.write_text(valid_v12_xml, encoding="utf-8")
        monkeypatch.setenv("FATTURAPA_ALLOWED_ROOTS", str(tmp_path))
        result = await validate_invoice(file_path=str(invoice))
        assert result["valid"] is True

    async def test_file_path_outside_roots_raises(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A file_path outside the allowed roots raises PermissionError."""
        allowed = tmp_path / "allowed"
        allowed.mkdir()
        outside = tmp_path / "outside" / "inv.xml"
        outside.parent.mkdir()
        outside.write_text("<x/>", encoding="utf-8")
        monkeypatch.setenv("FATTURAPA_ALLOWED_ROOTS", str(allowed))
        with pytest.raises(PermissionError):
            await validate_invoice(file_path=str(outside))

    async def test_neither_xml_nor_file_path_raises(self) -> None:
        """Passing neither xml_content nor file_path raises ValueError."""
        with pytest.raises(ValueError):
            await validate_invoice()


class TestValidateInvoiceProgress:
    """Verify progress notifications are emitted in the correct order."""

    async def test_valid_invoice_emits_three_steps(self, valid_v12_xml: str) -> None:
        """Happy path reports steps 1/3, 2/3, 3/3 in order."""
        ctx = MockCtx()
        await validate_invoice(valid_v12_xml, ctx=ctx)  # type: ignore[arg-type]
        assert ctx.progress == [(1, 3), (2, 3), (3, 3)]

    async def test_malformed_xml_emits_only_first_step(self, invalid_xml: str) -> None:
        """Parse failure stops after step 1 — no further progress reported."""
        ctx = MockCtx()
        await validate_invoice(invalid_xml, ctx=ctx)  # type: ignore[arg-type]
        assert ctx.progress == [(1, 3)]

    async def test_no_ctx_does_not_raise(self, valid_v12_xml: str) -> None:
        """Calling without ctx must not raise."""
        result = await validate_invoice(valid_v12_xml, ctx=None)
        assert result["valid"] is True
