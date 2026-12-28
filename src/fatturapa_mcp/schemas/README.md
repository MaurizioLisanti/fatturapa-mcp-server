# FatturaPA XSD Schemas

The official schemas published by the Agenzia delle Entrate, bundled unmodified
and used by `validate_invoice`. Origin, validity dates and SHA-256 hashes are in
[SOURCES.md](SOURCES.md).

| File | Used for invoices sent |
|------|------------------------|
| `Schema_VFPR12_v1.2.3.xsd` | until 2027-01-10 |
| `Schema_VFPR12_v1.2.4.xsd` | from 2027-01-11 |
| `xmldsig-core-schema.xsd` | imported by both, resolved locally |

Both schemas share the namespace
`http://ivaservizi.agenziaentrate.gov.it/docs/xsd/fatture/v1.2` and cover FPR12
and FPA12 invoices.

## Adding a new official version

1. Download the file from
   https://www.fatturapa.gov.it/it/norme-e-regole/documentazione-fattura-elettronica/formato-fatturapa/
   and add it here unmodified.
2. Add its source, validity dates and hash to `SOURCES.md`.
3. Update the version table and the switch date in `tools/validate.py`, with
   tests for the last day of the old schema and the first day of the new one.
