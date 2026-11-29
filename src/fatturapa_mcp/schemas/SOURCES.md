# Official schema sources

These files are bundled **unmodified**, exactly as published. Do not edit them:
replace them only with a newer official release, and update this table.

| File | Version | In force | Official source | SHA-256 |
|------|---------|----------|-----------------|---------|
| `Schema_VFPR12_v1.2.3.xsd` | FatturaPA 1.2.3 | from 2025-04-01 to 2027-01-10 | https://www.fatturapa.gov.it/export/documenti/fatturapa/v1.4/Schema_VFPR12_v1.2.3.xsd | `152944f6eef9f5d69ef6e955ee173b32142b00a8c1c5222fc97dfab5910e8a8c` |
| `Schema_VFPR12_v1.2.4.xsd` | FatturaPA 1.2.4 | from 2027-01-11 | https://www.fatturapa.gov.it/export/documenti/fatturapa/v1.5/Schema_VFPR12_v1.2.4.xsd | `0b238434b0ad24c4cfc543afd6d1adcabc5978cdeab0b4235b0bc72f748e7b31` |
| `xmldsig-core-schema.xsd` | XML Signature (W3C REC 2002-02-12) | imported by both schemas | http://www.w3.org/TR/2002/REC-xmldsig-core-20020212/xmldsig-core-schema.xsd | `35cf8197da812c85e40d57891b35c94187569ed474a2dac813ce5090dafcd35c` |

Notes

- The VFPA12 schema published with the same version number (invoices to public
  administrations) is **byte-for-byte identical** to VFPR12 (same SHA-256): one
  schema per version covers both `FPA12` and `FPR12` invoices.
- 1.2.3 → 1.2.4: the only rule change is the new tax regime `RF21`; the other
  differences are documentation updates (references to D.Lgs. 10/2026).
- All official schemas use the namespace
  `http://ivaservizi.agenziaentrate.gov.it/docs/xsd/fatture/v1.2`.
  There is no official `v1.3` namespace: the `v1.4` / `v1.5` in the download
  paths are versions of the *documentation*, not of the namespace.
- The signature schema is resolved locally: validation never opens a network
  connection.
- The two FatturaPA schemas start with a UTF-8 BOM (bytes `EF BB BF`), as
  published: the hashes above include it.
- Downloaded and verified on 2026-11-29.
