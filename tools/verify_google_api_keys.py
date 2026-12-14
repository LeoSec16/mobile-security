#!/usr/bin/env python3
"""Verify hardcoded Google API keys found in an APK/IPA against live endpoints.

Reads a MobSF JSON report (or an explicit list of keys), extracts every
``AIza...`` key, and probes it against a small set of public Google endpoints
with **one request per key per API** to classify the key as:

  * ``live_unrestricted``  -- returns ``OK`` without any app/site restriction
  * ``live_restricted``    -- returns ``OK`` only when an app/site header is spoofed
  * ``app_restricted``     -- ``REQUEST_DENIED`` with "not authorized" message
  * ``api_not_enabled``    -- ``REQUEST_DENIED`` with "API not activated / legacy"
  * ``revoked``            -- ``API_KEY_INVALID`` / ``keyInvalid``
  * ``unknown``            -- server error / timeout

Output is two files in the chosen output directory:

  * ``api_key_verification.json``  -- structured results (machine-readable)
  * ``api_key_verification.md``    -- human-readable matrix
  * ``api_key_evidence.json``      -- drop-in to ``generate_checklist_report.py
                                      --secrets-evidence / --custom-findings``

Ethics / operational guidance
-----------------------------
The verifier issues a deterministic, **bounded** set of probes (max ``--max-probes``
per key, default 4) and never exceeds the free tier. Use ``--dry-run`` to print the
requests without sending them. Use ``--no-network`` to just extract the keys.

Examples
--------
    # Verify keys found in a MobSF report
    python skills/mobile-security/tools/verify_google_api_keys.py \
      -r tmp/mobsf-reports/sample_report.json \
      -o tmp/mobsf-reports/apikeys

    # Only extract the keys (no network)
    python skills/mobile-security/tools/verify_google_api_keys.py \
      -r tmp/mobsf-reports/sample_report.json --no-network

    # Extra key provided by a pentester (e.g. from a manual grep)
    python skills/mobile-security/tools/verify_google_api_keys.py \
      -r tmp/mobsf-reports/sample_report.json \
      --key AIzaSyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX --bundle-id com.example.sampleapp

    # Directly from a raw key list (one per line)
    python skills/mobile-security/tools/verify_google_api_keys.py \
      -k keys.txt --bundle-id com.example.app

Environment variables
---------------------
  * ``API_KEY_VERIFY_TIMEOUT``     -- per-request timeout (seconds, default 10)
  * ``API_KEY_VERIFY_BUNDLE_ID``   -- default bundle id used for the iOS header
  * ``API_KEY_VERIFY_PACKAGE``     -- default Android package used for the header
  * ``API_KEY_VERIFY_SHA1``        -- default Android signing cert SHA1 (no colons)
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Iterable, Optional

LOGGER = logging.getLogger('verify_google_api_keys')

API_KEY_RE = re.compile(rb'AIza[0-9A-Za-z_\-]{35}')

# Probe definitions. Each probe = (id, url_template).
# Keep the URL to a single fixed query and pass the key as ``{key}``.
PROBES = [
    (
        'directions',
        'https://maps.googleapis.com/maps/api/directions/json'
        '?origin=Origin+Street&destination=Destination+Street&key={key}',
    ),
    (
        'geocode',
        'https://maps.googleapis.com/maps/api/geocode/json'
        '?address=1+Example+Street&key={key}',
    ),
    (
        'places_textsearch',
        'https://maps.googleapis.com/maps/api/place/textsearch/json'
        '?query=coffee+shop+near+me&key={key}',
    ),
    (
        'identitytoolkit',
        'https://www.googleapis.com/identitytoolkit/v3/relyingparty/getProjectConfig'
        '?key={key}',
    ),
]

# Status-to-bucket mapping for the Maps API family.
MAPS_OK = {'OK', 'ZERO_RESULTS'}

DEFAULT_TIMEOUT = int(os.environ.get('API_KEY_VERIFY_TIMEOUT', '10'))


# ---------------------------------------------------------------------------
# Key extraction


def extract_keys_from_mobsf(report: Path) -> dict[str, list[str]]:
    """Return ``{key: [file_path_hint, ...]}`` extracted from a MobSF JSON report."""
    data = json.loads(report.read_text(encoding='utf-8'))
    by_key: dict[str, set[str]] = {}

    def _bump(k: str, hint: str) -> None:
        if not k:
            return
        by_key.setdefault(k, set()).add(hint)

    for sec in ('secrets',):
        for value in data.get(sec, []) or []:
            if isinstance(value, str) and API_KEY_RE.match(value.encode()):
                _bump(value, 'mobsf:secrets')

    for url_entry in data.get('urls', []) or []:
        if not isinstance(url_entry, dict):
            continue
        path_hint = url_entry.get('path', '')
        for u in url_entry.get('urls', []) or []:
            for m in API_KEY_RE.finditer(u.encode() if isinstance(u, str) else u):
                _bump(m.group().decode(), path_hint or 'mobsf:urls')

    for sec, hint in (('strings', 'mobsf:strings'), ('domains', 'mobsf:domains')):
        for value in data.get(sec, []) or []:
            if isinstance(value, str):
                for m in API_KEY_RE.finditer(value.encode()):
                    _bump(m.group().decode(), hint)

    # MobSF commonly stores named keys (google_api_key, google_maps_key,
    # google_crash_reporting_api_key) as "key : value" strings inside the
    # `appsec` and `secrets`/`strings` sections rather than as bare AIza tokens.
    # Scan every string found anywhere in those sections (and in a values dict)
    # so those keys are not missed.
    def _scan_value(v, hint: str) -> None:
        if isinstance(v, str):
            for m in API_KEY_RE.finditer(v.encode()):
                _bump(m.group().decode(), hint)
        elif isinstance(v, dict):
            for kk, vv in v.items():
                _scan_value(vv, f'{hint}:{kk}')
        elif isinstance(v, (list, tuple)):
            for vv in v:
                _scan_value(vv, hint)

    for sec in ('appsec', 'strings', 'firebase_urls', 'secrets', 'urls', 'domains'):
        if sec in data:
            _scan_value(data.get(sec), f'mobsf:{sec}')

    return {k: sorted(v) for k, v in by_key.items()}


def extract_keys_from_file_listing(paths: Iterable[Path], base: Optional[Path] = None) -> dict[str, list[str]]:
    """Bytes-scan every file under ``paths`` for ``AIza...`` and record the path."""
    out: dict[str, set[str]] = {}
    for p in paths:
        if not p.is_file():
            continue
        try:
            raw = p.read_bytes()
        except Exception:
            continue
        for m in API_KEY_RE.finditer(raw):
            key = m.group().decode()
            hint = str(p.relative_to(base)) if base else str(p)
            out.setdefault(key, set()).add(hint)
    return {k: sorted(v) for k, v in out.items()}


# ---------------------------------------------------------------------------
# HTTP probe


@dataclass
class ProbeResult:
    probe: str
    http_code: int
    api_status: str
    error_message: str
    live: bool


@dataclass
class KeyResult:
    key: str
    hints: list[str]
    probes: dict[str, ProbeResult] = field(default_factory=dict)
    classification: str = 'unknown'
    details: str = ''

    @property
    def severity(self) -> str:
        return {
            'live_unrestricted': 'High',
            'live_restricted': 'High',
            'api_not_enabled': 'Info',
            'app_restricted': 'Info',
            'revoked': 'Info',
            'unknown': 'Low',
        }.get(self.classification, 'Low')


def _http_probe(probe_id: str, url: str, headers: dict[str, str], timeout: int) -> ProbeResult:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode('utf-8', errors='replace')
            code = r.status
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', errors='replace')
        code = e.code
    except Exception as e:
        return ProbeResult(probe_id, 0, 'NETWORK_ERROR', str(e)[:200], False)

    status = ''
    error_message = ''
    try:
        j = json.loads(body)
    except Exception:
        j = {}
    if isinstance(j, dict):
        status = str(j.get('status') or '')
        err = j.get('error_message') or (j.get('error') or {}).get('message', '')
        error_message = _normalize_unicode(str(err or ''))[:250]
    return ProbeResult(probe_id, code, status, error_message, status in MAPS_OK)


def _normalize_unicode(text: str) -> str:
    """Fold typographic characters Google sometimes returns (curly apostrophe,
    U+FFFD replacement) to ASCII so substring checks stay reliable across
    locale / encoding quirks."""
    if not text:
        return text
    replacements = {
        '\u2019': "'", '\u2018': "'",
        '\u201c': '"', '\u201d': '"',
        '\ufffd': "'",  # replacement char inserted when a curly quote is mis-decoded
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    return text


def verify_key(
    key: str,
    hints: list[str],
    *,
    bundle_id: Optional[str] = None,
    package: Optional[str] = None,
    sha1: Optional[str] = None,
    timeout: int = DEFAULT_TIMEOUT,
    max_probes: int = 4,
    dry_run: bool = False,
) -> KeyResult:
    kr = KeyResult(key=key, hints=hints)
    headers: dict[str, str] = {}
    if bundle_id:
        headers['X-iOS-Bundle-Id'] = bundle_id
    if package:
        headers['X-Android-Package'] = package
    if sha1:
        headers['X-Android-Cert'] = sha1

    # Baseline: no headers. A successful call means the key is usable by anyone.
    baseline_ok = False
    for probe_id, tpl in PROBES[:max_probes]:
        url = tpl.format(key=key)
        if dry_run:
            LOGGER.info('[dry-run] GET %s (headers=%s)', url, headers)
            continue
        res = _http_probe(probe_id, url, {}, timeout)
        kr.probes[probe_id] = res
        if res.live:
            baseline_ok = True
        # Respect servers with rate limits / transient 5xx by sleeping briefly.
        time.sleep(0.2)

    if dry_run:
        kr.classification = 'unknown'
        kr.details = 'dry-run: no request sent'
        return kr

    # Classify from baseline results.
    statuses = {p: r for p, r in kr.probes.items()}
    if baseline_ok:
        kr.classification = 'live_unrestricted'
        ok_probes = [p for p, r in statuses.items() if r.live]
        kr.details = f'Unrestricted: may be abused for {", ".join(ok_probes)}'
        return kr

    invalid_msgs = (
        'api_key_invalid',
        'keyinvalid',
        'request denied because the provided api key is invalid',
        'the provided api key is invalid',
        'api key not valid',
    )
    invalid = any(any(m in r.error_message.lower() for m in invalid_msgs) for r in statuses.values())
    if invalid:
        kr.classification = 'revoked'
        kr.details = 'Key rejected as invalid / revoked'
        return kr

    not_authorized = any(
        'not authorized to use this api key' in r.error_message.lower()
        or 'not authorized to use this api' in r.error_message.lower()
        for r in statuses.values()
    )
    not_enabled = any(
        any(m in r.error_message.lower() for m in (
            'not activated on your api project',
            'legacy api',
            'is not enabled for your project',
        ))
        for r in statuses.values()
    )

    if not_authorized:
        # Some keys are only restricted by *app fingerprint* (bundle id /
        # package / SHA1). Try the restriction headers and check whether the
        # key accepts them — those are still exploitable if the fingerprint can
        # be obtained (it's usually public: bundle ids and cert SHA1s leak).
        any_header_ok = False
        if headers:
            for probe_id, tpl in PROBES[:max_probes]:
                res = _http_probe(probe_id, tpl.format(key=key), headers, timeout)
                kr.probes[f'{probe_id}__with_headers'] = res
                if res.live:
                    any_header_ok = True
                time.sleep(0.2)
        if any_header_ok:
            kr.classification = 'live_restricted'
            kr.details = (
                'Restricted; the key accepts spoofed ' +
                ', '.join(sorted(headers)) +
                ' headers. Bundle/package/cert restrictions are weak if those values leak.'
            )
            return kr
        kr.classification = 'app_restricted'
        kr.details = 'Rejected; correctly locked to the app bundle / site / cert'
        return kr

    if not_enabled:
        kr.classification = 'api_not_enabled'
        kr.details = 'Key exists but the tested APIs are not enabled for this project'
        return kr

    kr.classification = 'unknown'
    kr.details = 'No conclusive result; inspect raw probes'
    return kr


# ---------------------------------------------------------------------------
# Reporting


def write_reports(results: list[KeyResult], out_dir: Path) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / 'api_key_verification.json'
    md_path = out_dir / 'api_key_verification.md'
    evidence_path = out_dir / 'api_key_evidence.json'

    json_path.write_text(
        json.dumps([asdict(r) for r in results], indent=2), encoding='utf-8'
    )

    lines = ['# Google API Key Verification', '']
    lines.append(f'- Generated: {time.strftime("%Y-%m-%d %H:%M:%S")}')
    lines.append(f'- Keys verified: {len(results)}')
    lines.append('')
    lines.append('| Key | Classification | Severity | Hints |')
    lines.append('|---|---|---|---|')
    for r in results:
        hints = ', '.join(r.hints)[:120]
        lines.append(f'| `{r.key[:12]}…{r.key[-4:]}` | {r.classification} | {r.severity} | {hints} |')
    lines.append('')
    lines.append('## Per-key probes')
    for r in results:
        lines.append('')
        lines.append(f'### {r.key}')
        lines.append(f'- Classification: **{r.classification}** ({r.severity})')
        lines.append(f'- Details: {r.details}')
        lines.append(f'- Locations: {", ".join(r.hints)}')
        lines.append('')
        lines.append('| Probe | HTTP | status | live? | error |')
        lines.append('|---|---|---|---|---|')
        for pid, p in r.probes.items():
            lines.append(f'| {pid} | {p.http_code} | {p.api_status} | {"yes" if p.live else "no"} | {p.error_message[:120]} |')
    md_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')

    # Evidence JSON: schema is accepted by generate_checklist_report.py
    # (both --secrets-evidence and --custom-findings).
    secret_findings: list[dict] = []
    custom_findings: list[dict] = []
    for r in results:
        if r.classification == 'live_unrestricted':
            label = 'Google API Key (UNRESTRICTED - LIVE)'
            confidence = 'high'
        elif r.classification == 'live_restricted':
            label = 'Google API Key (header-spoofable restriction)'
            confidence = 'high'
        elif r.classification == 'app_restricted':
            label = 'Google API Key (app-restricted)'
            confidence = 'medium'
        elif r.classification == 'api_not_enabled':
            label = 'Google API Key (API not enabled)'
            confidence = 'medium'
        elif r.classification == 'revoked':
            label = 'Google API Key (revoked)'
            confidence = 'low'
        else:
            label = 'Google API Key (unknown)'
            confidence = 'low'
        evidence = '; '.join(
            f'{pid}={p.api_status or p.http_code}'
            for pid, p in r.probes.items() if p.probe.endswith('__with_headers') is False
        )
        secret_findings.append({
            'pattern': label,
            'file': r.hints[0] if r.hints else 'extracted',
            'line': None,
            'match': r.key,
            'snippet': f'{r.details} | {evidence}',
            'confidence': confidence,
        })

    live = [r for r in results if r.classification in ('live_unrestricted', 'live_restricted')]
    if live:
        evidence_lines = []
        paths: list[str] = []
        probes_seen: set[str] = set()
        for r in sorted(live, key=lambda x: (x.classification != 'live_unrestricted', x.key)):
            evidence_lines.append(f'Value: {r.key}\nLocation: {", ".join(r.hints)}')
            paths.extend(r.hints)
            for pid, p in r.probes.items():
                if pid.endswith('__with_headers'):
                    continue
                if p.live:
                    probes_seen.add(pid)
        n_unr = sum(1 for r in live if r.classification == 'live_unrestricted')
        custom_findings.append({
            'mastg_id': 'MSTG-CRYPTO-1',
            'category': 'Cryptography',
            'title': f'{n_unr} live hardcoded Google API key(s) usable without authentication',
            'severity': 'High' if n_unr else 'Medium',
            'sources': ['API key verifier'],
            'description': (
                f'{len(live)} API key(s) extracted from the binary responded to unauthenticated '
                f'requests; the working service(s) were: {", ".join(sorted(probes_seen)) or "none"}. '
                'Each live key is a billing-abuse vector for the owning Google Cloud project and '
                'may also expose project metadata (projectId/authorizedDomains through identitytoolkit).'
            ),
            'paths': sorted(set(paths)),
            'snippet': '\n---\n'.join(evidence_lines),
            'recommendation': (
                'Revoke every live key and reissue a restricted build. In Google Cloud Console: '
                'APIs & Services -> Credentials -> key -> Application restrictions -> iOS apps -> '
                'the app bundle id (or Android apps -> package + SHA1); API restrictions -> only '
                'the minimum required APIs. Add a billing budget alert (Billing -> Budgets & alerts). '
                'If react-native-config bundled the key from a committed .env file, remove it and '
                'add a build-time CI guard that greps for any "AIzaSy" string in the built app.'
            ),
        })

    evidence_path.write_text(
        json.dumps({
            'secret_findings': secret_findings,
            'custom_findings': custom_findings,
            '_meta': {
                'generator': 'verify_google_api_keys.py',
                'generated': time.strftime('%Y-%m-%dT%H:%M:%S'),
                'keys_verified': len(results),
                'live_unrestricted': sum(1 for r in results if r.classification == 'live_unrestricted'),
            },
        }, indent=2),
        encoding='utf-8',
    )

    return {
        'json': json_path,
        'markdown': md_path,
        'evidence': evidence_path,
    }


# ---------------------------------------------------------------------------
# CLI


def _parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description='Verify hardcoded Google API keys against live endpoints (bounded probes).',
    )
    parser.add_argument('-r', '--mobsf-report', type=Path, default=None,
                        help='MobSF static JSON report to extract keys from.')
    parser.add_argument('-k', '--key-file', type=Path, default=None,
                        help='Plain-text file with one API key per line.')
    parser.add_argument('--key', action='append', default=[],
                        help='Explicit API key to verify (repeatable).')
    parser.add_argument('-o', '--out-dir', type=Path,
                        default=Path('apikeys'),
                        help='Output directory for reports. Default: ./apikeys')
    parser.add_argument('--bundle-id', default=os.environ.get('API_KEY_VERIFY_BUNDLE_ID'),
                        help='iOS bundle id for the X-iOS-Bundle-Id header (default: env API_KEY_VERIFY_BUNDLE_ID)')
    parser.add_argument('--package', default=os.environ.get('API_KEY_VERIFY_PACKAGE'),
                        help='Android package for the X-Android-Package header')
    parser.add_argument('--sha1', default=os.environ.get('API_KEY_VERIFY_SHA1'),
                        help='Android signing cert SHA1 without colons for X-Android-Cert')
    parser.add_argument('--max-probes', type=int, default=4,
                        help='Max probes per key (default 4). Avoid raising above 4.')
    parser.add_argument('--timeout', type=int, default=DEFAULT_TIMEOUT,
                        help='Per-request timeout (default 10s).')
    parser.add_argument('--no-network', action='store_true',
                        help='Only extract keys; do not send any HTTP request.')
    parser.add_argument('--dry-run', action='store_true',
                        help='Print requests that would be sent; send nothing.')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Verbose logging.')
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    logging.basicConfig(
        level=logging.DEBUG if '-v' in (argv or sys.argv) else logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    )
    args = _parse_args(argv)

    by_key: dict[str, list[str]] = {}
    if args.mobsf_report:
        if not args.mobsf_report.exists():
            LOGGER.error('MobSF report not found: %s', args.mobsf_report)
            return 2
        by_key.update(extract_keys_from_mobsf(args.mobsf_report))
    if args.key_file:
        if not args.key_file.exists():
            LOGGER.error('Key file not found: %s', args.key_file)
            return 2
        for raw in args.key_file.read_text(encoding='utf-8').splitlines():
            raw = raw.strip()
            if raw and API_KEY_RE.fullmatch(raw.encode()):
                by_key.setdefault(raw, []).append(str(args.key_file))
    for k in args.key:
        if not API_KEY_RE.fullmatch(k.encode()):
            LOGGER.warning('Ignoring malformed key: %s', k[:20])
            continue
        by_key.setdefault(k, []).append('cli:--key')

    if not by_key:
        # No AIza keys is a valid, non-error outcome (many apps have none). Exit
        # 0 so callers/pipeline do not treat this as a failed stage.
        LOGGER.info('No AIza... keys found in the supplied input; nothing to verify.')
        return 0

    LOGGER.info('Found %d unique key(s)', len(by_key))
    for k, hints in by_key.items():
        LOGGER.info('  %s  (%s)', k, ', '.join(hints))

    if args.no_network:
        LOGGER.info('--no-network: not verifying. Writing key list only.')
        args.out_dir.mkdir(parents=True, exist_ok=True)
        (args.out_dir / 'api_keys_extracted.json').write_text(
            json.dumps(by_key, indent=2), encoding='utf-8',
        )
        return 0

    results: list[KeyResult] = []
    for k, hints in by_key.items():
        kr = verify_key(
            k, hints,
            bundle_id=args.bundle_id,
            package=args.package,
            sha1=args.sha1,
            timeout=args.timeout,
            max_probes=args.max_probes,
            dry_run=args.dry_run,
        )
        results.append(kr)
        live_marker = '  <<< LIVE' if kr.classification.startswith('live') else ''
        LOGGER.info('  %-30s -> %-18s %s%s', k[:30] + '...', kr.classification, kr.details[:80], live_marker)

    paths = write_reports(results, args.out_dir)
    LOGGER.info('JSON:     %s', paths['json'])
    LOGGER.info('Markdown: %s', paths['markdown'])
    LOGGER.info('Evidence: %s', paths['evidence'])
    live = sum(1 for r in results if r.classification in ('live_unrestricted', 'live_restricted'))
    if live:
        LOGGER.warning('%d key(s) are LIVE and exploitable - see report.', live)
        return 0
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
