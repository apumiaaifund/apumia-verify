#!/usr/bin/env node
const fs = require("fs");
const crypto = require("crypto");

const API_BASE = "https://apumia.space";
const args = process.argv.slice(2);
const cmd = (args[0] || "help").toLowerCase();
const target = args[1];

function sha256Buffer(buf) {
  return crypto.createHash("sha256").update(buf).digest("hex");
}

function resolveHash(input) {
  if (!input) return null;
  if (/^[a-f0-9]{64}$/i.test(input.trim())) return input.trim().toLowerCase();
  if (fs.existsSync(input) && fs.statSync(input).isFile()) {
    return sha256Buffer(fs.readFileSync(input));
  }
  return sha256Buffer(Buffer.from(input, "utf8"));
}

async function main() {
  if (cmd === "mcp") {
    console.log(JSON.stringify({
      mcpServers: {
        apumia: { url: API_BASE + "/mcp" }
      }
    }, null, 2));
    return;
  }

  if (cmd === "verify") {
    const h = resolveHash(target);
    if (!h) {
      console.error("Usage: apumia-verify verify <file-path | sha256-hash>");
      process.exit(1);
    }
    const res = await fetch(API_BASE + "/api/verify?hash=" + h, {
      headers: { "User-Agent": "apumia-verify-cli/1.0.0" }
    });
    const data = await res.json();
    console.log(JSON.stringify(data, null, 2));
    process.exit(res.ok ? 0 : 1);
  }

  if (cmd === "seal") {
    if (!target) {
      console.error("Usage: apumia-verify seal <file-path | text>");
      process.exit(1);
    }
    const h = resolveHash(target);
    let nonce = 0;
    while (true) {
      const p = sha256Buffer(Buffer.from(h + ":" + nonce, "utf8"));
      if (p.startsWith("0000")) break;
      nonce++;
    }
    const res = await fetch(API_BASE + "/api/seal", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "User-Agent": "apumia-verify-cli/1.0.0"
      },
      body: JSON.stringify({ hash: h, pow_nonce: String(nonce), module: "blinded" })
    });
    const data = await res.json();
    if (!res.ok) {
      console.error("Seal error:", JSON.stringify(data));
      process.exit(1);
    }
    const proofUrl = API_BASE + "/proof/" + h;
    const badgeUrl = API_BASE + "/badge/" + h + ".svg";
    console.log("\n✅ APUMIA W3C Ed25519 Proof Sealed (Zero-PII)\n");
    console.log("SHA-256:    ", h);
    console.log("Proof URL:  ", proofUrl);
    console.log("GitHub Badge:\n[![APUMIA Notary Proof](" + badgeUrl + ")](" + proofUrl + ")\n");
    return;
  }

  console.log(`apumia-verify v1.0.0 — Zero-PII Cryptographic Notary CLI

Commands:
  apumia-verify seal <file>             Hash locally, seal with Ed25519 & get GitHub badge
  apumia-verify verify <file | sha256>  Verify existing proof against APUMIA D1 ledger
  apumia-verify mcp                     Print MCP config for Claude Desktop / Cursor
`);
}

main().catch((err) => {
  console.error("Error:", err.message);
  process.exit(1);
});
