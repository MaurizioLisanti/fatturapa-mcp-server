"""
fatturapa_mcp.tools.validate
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
MCP tool: validate_invoice — validates a FatturaPA XML against the official XSD.
"""

import time
from datetime import date
from functools import cache
from pathlib import Path
from typing import Any

from lxml import etree
from mcp.server.fastmcp import Context
from typing_extensions import TypedDict

from fatturapa_mcp.utils.logging import ctx_log, elapsed_ms
from fatturapa_mcp.utils.roots import ensure_path_allowed

# FastMCP injects a Context[ServerSessionT, LifespanContextT, RequestT]; the type
# parameters are internal to the server session and not needed by tool implementations.
_Ctx = Context[Any, Any, Any]

_SCHEMAS_DIR = Path(__file__).parent.parent / "schemas"

# Every official 1.2.x schema shares this namespace. There is no "v1.3" one.
_NAMESPACE = "http://ivaservizi.agenziaentrate.gov.it/docs/xsd/fatture/v1.2"
_NAMESPACE_VERSION = "1.2"

# First day schema 1.2.4 is in force; the source is in schemas/SOURCES.md.
_SCHEMA_124_FROM = date(2027, 1, 11)
_VERSION_TO_XSD: dict[str, str] = {
    "1.2.3": "Schema_VFPR12_v1.2.3.xsd",
    "1.2.4": "Schema_VFPR12_v1.2.4.xsd",
}

_XMLDSIG_URL = (
    "http://www.w3.org/TR/2002/REC-xmldsig-core-20020212/xmldsig-core-schema.xsd"
)
_XMLDSIG_FILE = "xmldsig-core-schema.xsd"

# resolve_entities=False prevents XXE; no_network=True blocks external DTD fetch.
# encoding overrides the XML declaration: the text is already decoded, so obeying
# e.g. windows-1252 would garble accents and make the schema reject valid invoices.
_SAFE_PARSER: etree.XMLParser = etree.XMLParser(
    resolve_entities=False, no_network=True, encoding="utf-8"
)


# A broken file can produce one error per line; an AI client needs only the first.
_MAX_ERRORS = 50


class ValidateResult(TypedDict):
    """Structured result returned by validate_invoice."""

    valid: bool
    version: str
    schema_version: str
    errors: list[str]


class _LocalResolver(etree.Resolver):
    """Serve the XML Signature schema from disk instead of the network."""

    # lxml-stubs 0.5.1 declares resolve() without ``context`` and omits
    # resolve_filename(); the runtime API has both.
    def resolve(  # type: ignore[override]
        self, system_url: str | None, public_id: str | None, context: object
    ) -> object:
        """Return the bundled file for the XML Signature URL, None otherwise."""
        if system_url == _XMLDSIG_URL:
            return self.resolve_filename(  # type: ignore[attr-defined]
                str(_SCHEMAS_DIR / _XMLDSIG_FILE), context
            )
        return None


@cache
def _load_schema(xsd_path: Path) -> etree.XMLSchema:
    """Compile an official schema once; the bundled files never change at runtime."""
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    parser.resolvers.add(_LocalResolver())
    return etree.XMLSchema(etree.parse(str(xsd_path), parser))


def _schema_version_for(reference_date: date) -> str:
    """Return the version of the official schema in force on *reference_date*."""
    return "1.2.4" if reference_date >= _SCHEMA_124_FROM else "1.2.3"


def _failure(
    error: str, version: str = "unknown", schema_version: str = "unknown"
) -> ValidateResult:
    """Build the result for a document that could not be checked against a schema."""
    return {
        "valid": False,
        "version": version,
        "schema_version": schema_version,
        "errors": [error],
    }


def _parse(xml_content: str) -> etree._Element | ValidateResult:
    """Return the root of a FatturaPA document, or the failure that explains why not."""
    try:
        root = etree.fromstring(xml_content.encode("utf-8"), _SAFE_PARSER)
    except etree.XMLSyntaxError as exc:
        return _failure(str(exc))
    namespace = etree.QName(root).namespace or ""
    if namespace != _NAMESPACE:
        return _failure(f"Unrecognised FatturaPA namespace: {namespace!r}")
    # Entities stay unresolved for safety, and libxml2 cannot validate such nodes.
    if next(root.iter(etree.Entity), None) is not None:
        return _failure("Entity references are not allowed in a FatturaPA document.")
    return root


def _check(root: etree._Element, xsd_path: Path, schema_version: str) -> ValidateResult:
    """Validate *root* against one official schema."""
    # The cached schema holds the last error log, so validate() and the reading
    # below must stay in the same thread with no await in between.
    schema = _load_schema(xsd_path)
    valid = schema.validate(root)
    # lxml-stubs omits __iter__ on _ErrorLog; the runtime type is _ListErrorLog.
    errors = [
        f"line {e.line}: {e.message}"
        for e in schema.error_log  # type: ignore[attr-defined]
    ]
    hidden = len(errors) - _MAX_ERRORS
    if hidden > 0:
        errors = [*errors[:_MAX_ERRORS], f"... and {hidden} more errors"]
    return {
        "valid": valid,
        "version": _NAMESPACE_VERSION,
        "schema_version": schema_version,
        "errors": errors,
    }


async def _log_done(
    ctx: _Ctx | None, result: ValidateResult, start: float, level: str = "info"
) -> None:
    """Log the outcome using derived metadata only, never the error text."""
    await ctx_log(
        ctx,
        "validate_invoice.done",
        level=level,
        valid=result["valid"],
        version=result["version"],
        schema_version=result["schema_version"],
        error_count=len(result["errors"]),
        elapsed_ms=elapsed_ms(start),
    )


async def _progress(ctx: _Ctx | None, step: int) -> None:
    """Report one of the three validation steps when a context is available."""
    if ctx:
        await ctx.report_progress(step, 3)


async def validate_invoice(
    xml_content: str = "",
    ctx: _Ctx | None = None,
    file_path: str | None = None,
    reference_date: date | None = None,
) -> ValidateResult:
    """Validate a FatturaPA XML document against the official AdE XSD schema.

    Uses the schema in force on *reference_date*: 1.2.3 until 2027-01-10 and
    1.2.4 from 2027-01-11. Covers both FPR12 and FPA12 invoices. Never opens a
    network connection and never logs XML content.

    A valid result means the document respects the schema. The SDI runs further
    checks (e.g. duplicates, VAT numbers, totals) that no schema can express.

    When *file_path* is given the document is read from disk; the path is
    checked against the roots configured in ``FATTURAPA_ALLOWED_ROOTS`` before
    any read is attempted.  Pass *xml_content* directly to skip file I/O.

    Args:
        xml_content: Raw XML string of the FatturaPA document.
        ctx: Optional MCP context for structured log emission.
        file_path: Optional filesystem path to read the document from.
            Checked against allowed roots before reading.
        reference_date: Day the invoice is sent to the SDI, which decides the
            schema. Defaults to today.

    Returns:
        A ValidateResult with keys:
            valid (bool): Whether the document passed XSD validation.
            version (str): Namespace version ("1.2" or "unknown").
            schema_version (str): Official schema used ("1.2.3", "1.2.4", or
                "unknown" when the document was rejected before validation).
            errors (list[str]): The first 50 validation errors, empty if valid.

    Raises:
        PermissionError: If *file_path* is outside the configured allowed roots.
        ValueError: If neither *xml_content* nor *file_path* is provided.
    """
    if file_path is not None:
        ensure_path_allowed(file_path)
        xml_content = Path(file_path).read_text(encoding="utf-8")
    elif not xml_content:
        raise ValueError("Provide either xml_content or file_path.")

    start = time.monotonic()
    await ctx_log(ctx, "validate_invoice.start", xml_length=len(xml_content))
    await _progress(ctx, 1)
    root = _parse(xml_content)
    if isinstance(root, dict):
        await _log_done(ctx, root, start, level="error")
        return root

    schema_version = _schema_version_for(reference_date or date.today())
    xsd_path = _SCHEMAS_DIR / _VERSION_TO_XSD[schema_version]
    if not xsd_path.is_file():
        result = _failure(
            f"XSD schema not found: {xsd_path}. Reinstall the package.",
            _NAMESPACE_VERSION,
            schema_version,
        )
        await _log_done(ctx, result, start, level="warning")
        return result

    await _progress(ctx, 2)
    result = _check(root, xsd_path, schema_version)
    await _log_done(ctx, result, start)
    await _progress(ctx, 3)
    return result
