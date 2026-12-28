# Security Policy

## Supported versions

Security fixes go into the latest version published on
[PyPI](https://pypi.org/project/fatturapa-mcp-server/). Older versions are not
patched: please upgrade.

## Reporting a vulnerability

Please do not open a public issue for security problems. Use GitHub's private
reporting: [Report a vulnerability](https://github.com/MaurizioLisanti/fatturapa-mcp-server/security/advisories/new).

Include the version, the steps to reproduce and the impact you expect. Use
synthetic invoices only: never attach real ones, which contain personal and
business data.

This project is maintained by one person in their spare time, so there is no
guaranteed response time. Reports are handled before any other work.

## Scope

The server reads documents that may be hostile, on behalf of an AI agent. These
are the protections it aims to provide; a way around any of them is a
vulnerability:

- files are read only inside the folders listed in `FATTURAPA_ALLOWED_ROOTS`,
  unless the operator disables the guard with `FATTURAPA_ALLOW_ALL_PATHS=1`;
- XML external entities are not resolved and parsing never uses the network;
- the XML of an invoice is never written to the logs (VAT numbers may be).

Wrong validation results or missing SDI codes are ordinary bugs: please
[open an issue](https://github.com/MaurizioLisanti/fatturapa-mcp-server/issues).

---

**In italiano:** per segnalare un problema di sicurezza non aprire una issue
pubblica, usa il link "Report a vulnerability" qui sopra. Non allegare mai
fatture reali. Puoi scrivere in italiano o in inglese.
