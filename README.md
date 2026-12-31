# apumia-verify

> Not a standard. Fast exact checks, permanent proof.

Zero-PII local file sealer, W3C `Ed25519` proof verifier, and GitHub README badge generator powered by [APUMIA Deterministic Verifier](https://apumia.space).

## Quick Start (No Installation Needed)

Seal any build artifact, contract, or dataset locally (the file never leaves your machine):

```bash
npx github:apumiaaifund/apumia-verify seal ./release.zip
```

Verify an existing file or `SHA-256` digest:

```bash
npx github:apumiaaifund/apumia-verify verify ./release.zip
```

Get the 4-line MCP configuration for Claude Desktop / Cursor:

```bash
npx github:apumiaaifund/apumia-verify mcp
```

## License

MIT
