#!/usr/bin/env python3
import hashlib, json, os, re, subprocess, sys
from pathlib import Path

def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def is_exact_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)

def check_ledger(path: Path) -> tuple[bool, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, f"invalid_json:{type(exc).__name__}"
    if not isinstance(data, dict):
        return False, "root_not_object"
    if "total_cents" in data or "splits_cents" in data:
        total = data.get("total_cents")
        splits = data.get("splits_cents")
        if not is_exact_int(total) or not isinstance(splits, list) or not splits or not all(is_exact_int(x) for x in splits):
            return False, "non_integer_cents"
        if sum(splits) != total:
            return False, f"conservation_drift:sum={sum(splits)}!=total={total}"
    if "noi_cents" in data or "debt_service_cents" in data:
        noi = data.get("noi_cents")
        ds = data.get("debt_service_cents")
        min_bps = data.get("min_dscr_bps", 12500)
        if not (is_exact_int(noi) and is_exact_int(ds) and is_exact_int(min_bps)) or ds <= 0:
            return False, "invalid_dscr_inputs"
        if noi * 10000 < ds * min_bps:
            return False, f"dscr_below_covenant:{noi * 10000}<{ds * min_bps}"
    return True, "ledger_ok"

def check_space(path: Path) -> tuple[bool, str]:
    try:
        d = json.loads(path.read_text(encoding='utf-8'))
    except Exception as exc:
        return False, f'space_invalid_json:{type(exc).__name__}'
    if not isinstance(d, dict):
        return False, 'space_root_not_object'
    fh = d.get('raw_frame_sha256', '')
    if not isinstance(fh, str) or len(fh) != 64 or any(c not in '0123456789abcdef' for c in fh.lower()):
        return False, 'space_invalid_frame_sha256'
    for k in ('dry_mass_g', 'prop_mass_g', 'payload_mass_g', 'total_mass_g'):
        if not is_exact_int(d.get(k)) or d[k] < 0:
            return False, f'space_invalid_mass:{k}'
    mass_sum = d['dry_mass_g'] + d['prop_mass_g'] + d['payload_mass_g']
    if mass_sum != d['total_mass_g']:
        return False, f'space_mass_drift:{mass_sum}!={d["total_mass_g"]}'
    stages = d.get('stage_dv_mmps')
    req_dv = d.get('required_dv_mmps')
    mar_dv = d.get('margin_dv_mmps', 0)
    if not isinstance(stages, list) or not stages or not all(is_exact_int(x) and x >= 0 for x in stages):
        return False, 'space_invalid_stage_dv'
    if not (is_exact_int(req_dv) and is_exact_int(mar_dv)) or req_dv < 0 or mar_dv < 0:
        return False, 'space_invalid_dv_budget'
    if sum(stages) < req_dv + mar_dv:
        return False, f'space_dv_shortfall:{sum(stages)}<{req_dv + mar_dv}'
    link_keys = ('eirp_cdb', 'rx_gain_cdb', 'path_loss_cdb', 'atm_loss_cdb', 'required_snr_cdb', 'min_margin_cdb')
    if not all(is_exact_int(d.get(k)) for k in link_keys):
        return False, 'space_invalid_link_units'
    margin_cdb = d['eirp_cdb'] + d['rx_gain_cdb'] - d['path_loss_cdb'] - d['atm_loss_cdb'] - d['required_snr_cdb']
    if margin_cdb < d['min_margin_cdb']:
        return False, f'space_link_margin_low:{margin_cdb}<{d["min_margin_cdb"]}'
    return True, 'space_ok'

def check_fact(path: Path) -> tuple[bool, str]:
    sys.path.insert(0, '/opt/radar_space')
    from fact_quorum import evaluate_fact
    try:
        d = json.loads(path.read_text(encoding='utf-8'))
    except Exception as exc:
        return False, f'fact_invalid_json:{type(exc).__name__}'
    if not isinstance(d, dict) or not isinstance(d.get('condition'), dict) or not isinstance(d.get('observations'), list):
        return False, 'fact_invalid_payload'
    res = evaluate_fact(d['condition'], d['observations'], int(d.get('now_utc', 0)))
    if res.get('outcome') != 'satisfied':
        return False, f"fact_{res.get('outcome')}:{res.get('reason')}"
    return True, 'fact_ok'

def main() -> int:
    args = sys.argv[1:]
    ledger_path = None
    fact_path = None
    if '--fact' in args:
        fidx = args.index('--fact')
        if fidx + 1 >= len(args):
            print('GATE_REJECT missing_fact_arg', file=sys.stderr)
            return 2
        fact_path = Path(args[fidx + 1])
        args = args[:fidx] + args[fidx + 2:]
    space_path = None
    if '--space' in args:
        sidx = args.index('--space')
        if sidx + 1 >= len(args):
            print('GATE_REJECT missing_space_arg', file=sys.stderr)
            return 2
        space_path = Path(args[sidx + 1])
        args = args[:sidx] + args[sidx + 2:]
    if "--ledger" in args:
        idx = args.index("--ledger")
        if idx + 1 >= len(args):
            print("GATE_REJECT missing_ledger_arg", file=sys.stderr)
            return 2
        ledger_path = Path(args[idx + 1])
        args = args[:idx] + args[idx + 2:]

    if len(args) < 2:
        print("Usage: gate_accept.py <artifact> <anchor_dir> [tsa_certs_dir] [--ledger calc.json]", file=sys.stderr)
        return 2

    artifact = Path(args[0])
    anchor_dir = Path(args[1])
    ca_dir = Path(args[2]) if len(args) >= 3 else anchor_dir.parent / "tsa_certs"

    man = anchor_dir / "manifest.sha256"
    tsr = anchor_dir / "manifest.tsr"
    ca = ca_dir / "cacert.pem"
    crt = ca_dir / "tsa.crt"
    for req in (artifact, man, tsr, ca, crt):
        if not req.is_file():
            print(f"GATE_REJECT missing={req}", file=sys.stderr)
            return 1

    env = dict(os.environ, OPENSSL_CONF="/dev/null")
    tsq = anchor_dir / "manifest.tsq"
    man_digest = bytes.fromhex(sha256_file(man))
    if not tsq.is_file() or man_digest not in tsq.read_bytes():
        print("GATE_REJECT manifest_digest_mismatch", file=sys.stderr)
        return 1
    ver = subprocess.run(
        ["openssl", "ts", "-verify", "-in", str(tsr), "-queryfile", str(tsq), "-CAfile", str(ca), "-untrusted", str(crt)],
        env=env, capture_output=True, text=True,
    )
    if ver.returncode != 0 or "Verification: OK" not in (ver.stdout + ver.stderr):
        print(f"GATE_REJECT rfc3161_verify_failed:{(ver.stderr or ver.stdout).strip()[:160]}", file=sys.stderr)
        return 1

    art_hash = sha256_file(artifact)
    matched = any(
        len(parts) == 2 and parts[0] == art_hash
        for parts in (ln.strip().split(None, 1) for ln in man.read_text(encoding="utf-8").splitlines())
    )
    if not matched:
        print(f"GATE_REJECT hash_not_in_manifest sha256={art_hash}", file=sys.stderr)
        return 1

    if ledger_path is not None:
        ok, reason = check_ledger(ledger_path)
        if not ok:
            print(f"GATE_REJECT {reason}", file=sys.stderr)
            return 1

    if space_path is not None:
        ok_s, reason_s = check_space(space_path)
        if not ok_s:
            print(f'GATE_REJECT {reason_s}', file=sys.stderr)
            return 1
    if fact_path is not None:
        ok_f, reason_f = check_fact(fact_path)
        if not ok_f:
            print(f'GATE_REJECT {reason_f}', file=sys.stderr)
            return 1
    print(f"GATE_ACCEPT artifact={artifact.name} sha256={art_hash} anchor={anchor_dir.name}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
