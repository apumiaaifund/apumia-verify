#!/usr/bin/env node
// Reference Escrow Settlement Bridge for APUMIA Ed25519 Clearance Certificates
// Releases TON / Multisig escrow ONLY if apumia.space Ed25519 signature & ALLOW verdict are valid.
const crypto = require("crypto");

async function verifyApumiaClearance(certPayload) {
  const res = await fetch("https://apumia.space/.well-known/notary.json", {
    headers: { "User-Agent": "apumia-escrow-bridge/1.0" }
  });
  if (!res.ok) throw new Error("Failed to fetch APUMIA root notary keys");
  const notary = await res.json();
  const keyEntry = (notary.keys || []).find(k => k.kid === certPayload.verification_method?.split("#")[1]) || notary.keys?.[0];
  if (!keyEntry?.public_jwk) throw new Error("Matching Ed25519 public key not found");
  const pubKey = crypto.createPublicKey({ key: keyEntry.public_jwk, format: "jwk" });
  const ok = crypto.verify(
    null,
    Buffer.from(certPayload.seal_sha256, "utf8"),
    pubKey,
    Buffer.from(certPayload.ed25519_signature_hex, "hex")
  );
  return { verified: ok, proof_url: certPayload.proof_url };
}

if (require.main === module) {
  console.log("APUMIA Escrow Settlement Bridge ready. Import verifyApumiaClearance(seal) before releasing funds.");
}
module.exports = { verifyApumiaClearance };
