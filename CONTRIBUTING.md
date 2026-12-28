# Contributing

Contributions are welcome, in English or Italian.

## Reporting a bug or proposing a change

[Open an issue](https://github.com/MaurizioLisanti/fatturapa-mcp-server/issues)
with the version, what you did, what you expected and what happened. For anything
larger than a small fix, please open the issue before writing code.

Security problems follow [SECURITY.md](SECURITY.md) instead.

**Never share real invoices**, not even partially anonymised: they contain
personal and business data. Reproduce the problem with invented data.

## Setting up

You need Python 3.11 or later.

```bash
git clone https://github.com/MaurizioLisanti/fatturapa-mcp-server
cd fatturapa-mcp-server
make install    # package and development tools
make check      # lint, types, tests, security
```

## Pull requests

1. Work on a branch and open the pull request against `main`.
2. Add a test that fails without your change.
3. Make sure `make check` passes. CI runs the same checks on Python 3.11, 3.12
   and 3.13.
4. Add a line under `[Unreleased]` in [CHANGELOG.md](CHANGELOG.md) if users will
   notice the change.

Code standards are in [AGENTS.md](AGENTS.md); they apply to people and AI agents
alike. Tests in `tests/acceptance/` define the expected behaviour: a change may
remove the `xfail` marker of a case it fixes, but must not weaken a case.

The maintainer reviews and merges every pull request.

## Licence

By contributing you agree that your work is released under the
[MIT licence](LICENSE).
