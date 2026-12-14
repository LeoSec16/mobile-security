# Google API Key Verification

Companion guide to `tools/verify_google_api_keys.py`. Use it whenever a static scan surfaces `AIza...` keys in an APK or IPA. The verifier turns "hardcoded secret" noise into actionable results: *which* key, *where* it lives, and *whether it can be abused right now*.

## Why this exists

MobSF (and any signature-based scanner) flags hardcoded secrets but cannot tell you if they work. A binary can contain:

* **An unrestricted key** — anyone who downloads the app can lift it and burn the owner's Google Cloud budget.
* **A restricted key** — it returns `REQUEST_DENIED` unless you spoof the app fingerprint, which for iOS/Android is a bundle id or signing cert SHA1 that is itself extractable.
* **A dead / placeholder key** — no impact, but worth removing for clarity.

Without verification, every finding becomes a "possible secret" and the report loses credibility. With verification, a finding becomes "Key `AIza...QrLI` returns live Google Directions results — revoke now".

## Quick start

```powershell
# From a MobSF report (IPA or APK)
python skills/mobile-security/tools/verify_google_api_keys.py `
  -r "tmp\mobsf-reports\app_hash.json" `
  -o "tmp\api-key-verification" `
  --bundle-id "com.example.app"
```

Outputs in `-o`:

| File | Contents |
|---|---|
| `api_key_verification.json` | Structured results (per key per probe) |
| `api_key_verification.md` | Human-readable matrix |
| `api_key_evidence.json` | Drop-in for `generate_checklist_report.py` |

## How verification works

For each key, the verifier sends **at most four** probes (one per API):

| Probe | Endpoint | Cost when live |
|---|---|---|
| `directions` | `maps/api/directions/json` | ~$5 / 1000 calls |
| `geocode` | `maps/api/geocode/json` | ~$5 / 1000 calls |
| `places_textsearch` | `maps/api/place/textsearch/json` | ~$17–32 / 1000 calls |
| `identitytoolkit` | `identitytoolkit/v3/relyingparty/getProjectConfig` | Free, but leaks `projectId` / `authorizedDomains` |

Probe policy:

1. **No headers first.** Any `status: OK` → `live_unrestricted`.
2. **If "not authorized"**, retry with `X-iOS-Bundle-Id` (IPA) or `X-Android-Package` + `X-Android-Cert` (APK). A success here → `live_restricted` (the fingerprint is spoofable / extractable).
3. If both fail with "not authorized" → `app_restricted`.
4. "API not activated" / "legacy API not enabled" → `api_not_enabled`.
5. "API key invalid" → `revoked`.

## Classification table

| Classification | Meaning | Severity | Action |
|---|---|---|---|
| `live_unrestricted` | Returns data with an unauthenticated request | High | Revoke key, rotate, ship restricted build |
| `live_restricted` | Works only with spoofed headers | High | Treat as unrestricted; bundle ids and certs are public |
| `app_restricted` | Rejected even with headers | Info | Correctly locked — keep, but rotate on next release |
| `api_not_enabled` | Key exists but tested APIs not enabled | Info | No impact for these APIs; verify manually for the ones it uses |
| `revoked` | Key invalid / revoked | Info | Remove the string from the binary for hygiene |
| `unknown` | No conclusive result (5xx / network) | Low | Retry manually with curl |

## Manual curl fall-backs

The `SKILL.md` "Google API key verification" section links the verifier. When you want to confirm a single key by hand — or when the CLI is unavailable — see `ref/Hardcoded_API_Key_Exploitation_Tests.md` for the full curl reference. Short form:

```bash
# Unrestricted?
curl -s "https://maps.googleapis.com/maps/api/directions/json?origin=Dubai&destination=Sharjah&key=$KEY"

# With iOS restriction header
curl -s -H "X-iOS-Bundle-Id: com.example.app" \
  "https://maps.googleapis.com/maps/api/directions/json?origin=Dubai&destination=Sharjah&key=$KEY"

# Identity Toolkit (project metadata)
curl -s "https://www.googleapis.com/identitytoolkit/v3/relyingparty/getProjectConfig?key=$KEY"
```

## Integrating with the pipeline

The verifier runs automatically inside `mobile_assessment_pipeline.py` immediately after the MobSF static scan. It auto-detects the iOS bundle id (or Android package) from the MobSF report and writes `api-key-verification/api_key_evidence.json`. That evidence is then attached to the checklist report via `--secrets-evidence` and `--custom-findings`.

Pipeline flags:

| Flag | Effect |
|---|---|
| (default) | Verify keys with live probes |
| `--no-api-key-verify` | Skip the stage |
| `--no-api-key-network` | Extract keys only, no HTTP requests (`--no-network`) |
| `--api-key-bundle-id <id>` | Override the iOS bundle id used in `X-iOS-Bundle-Id` |
| `--api-key-package <pkg>` / `--api-key-sha1 <sha1>` | Android restriction headers |

Environment variables (used when the corresponding CLI flag is missing):

* `API_KEY_VERIFY_BUNDLE_ID`
* `API_KEY_VERIFY_PACKAGE`
* `API_KEY_VERIFY_SHA1`
* `API_KEY_VERIFY_TIMEOUT` (default 10s)

## Feeding the checklist report

The evidence file has two arrays:

* `secret_findings[]` — one entry per key with `confidence` set from the classification. Suitable for `--secrets-evidence` (MSTG-CRYPTO-1 row).
* `custom_findings[]` — a single aggregated finding for all live keys, suitable for `--custom-findings`.

```powershell
python skills/mobile-security/tools/generate_checklist_report.py `
  -c "C:\path\to\Mobile_App_Security_Checklist.xlsx" `
  -m "tmp\mobsf-reports\app_hash.json" `
  --no-beetle `
  --secrets-evidence "tmp\api-key-verification\api_key_evidence.json" `
  --custom-findings "tmp\api-key-verification\api_key_evidence.json" `
  -t "MyApp"
```

## Custom findings format

If you triage a finding manually (e.g. a national-ID field written to `sessionStorage`, a WebView allow-list trusting internal IPs), write a JSON file:

```json
{
  "custom_findings": [
    {
      "mastg_id": "MSTG-STORAGE-1",
      "title": "Customer identifier written to sessionStorage",
      "severity": "High",
      "sources": ["Manual triage"],
      "description": "…",
      "paths": ["Payload/App.app/App"],
      "snippet": "sessionStorage.setItem('customerGovernmentId', …)",
      "recommendation": "…"
    }
  ]
}
```

Then pass it with `--custom-findings <file>`. The generator fills in `category`, `sno`, and `requirement` from the matching checklist row.

## Worked example — synthetic sample app 1.0.0 (`SampleApp_protected.ipa`)

> **Note:** every identifier in this walkthrough is fabricated for teaching purposes. The keys, package name, report filename and hash are synthetic and do not correspond to any real application.

Report: `sample_00000000.json` (MobSF static, MD5 `00000000000000000000000000000000`).

```
python tools/verify_google_api_keys.py -r tmp/mobsf-reports/sample_00000000.json `
  -o tmp/apikeys --bundle-id com.example.sampleapp
```

Result (illustrative):

| Key | Source | Directions | Geocode | Places | Classification |
|---|---|---|---|---|---|
| `AIzaSyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX` | `react_native_config.framework` | OK | OK | OK (20) | **live_unrestricted** |
| `AIzaSyYYYYYYYYYYYYYYYYYYYYYYYYYYYYYYYYY` | `react_native_config.framework` | OK | OK | OK (20) | **live_unrestricted** |
| `AIzaSyZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZ` | `SampleApp` (Maps SDK section) | — | DENIED | — | api_not_enabled |
| `AIzaSyAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA` | `SampleApp` (Auth SDK) | — | DENIED | — | app_restricted |
| `AIzaSyBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB` | `SampleApp` (VAS) | — | DENIED | — | app_restricted |
| `AIzaSyCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC` | `config.json` | INVALID | INVALID | INVALID | revoked |

The two `react_native_config` keys were the only High findings. They were bundled from what is likely an uncommitted `.env` reference in `react-native-config`, which is a well-known source of accidental key leakage.

## Google Cloud remediation checklist

1. **Rotate** each `live_unrestricted` key: Google Cloud Console → APIs & Services → Credentials → select key → Regenerate. Ship a new build.
2. **Restrict** the new key: Application restrictions → iOS apps → bundle id (or Android apps → package + SHA1); API restrictions → only the APIs the app actually uses.
3. **Billing guard**: Billing → Budgets & alerts, set a hard USD cap (e.g. $50) with alert thresholds at 50% / 90% / 100%.
4. **Pre-commit guard**: add `AIzaSy[0-9A-Za-z_-]\{35\}` to the CI secret scanner on the mobile repo so it blocks commits.
5. **Build-time guard**: add a script that fails if `strings Payload/App.app/App | grep AIzaSy` returns anything. Also scan every `Frameworks/*.framework` binary.

## Ethical / operational notes

* `live_unrestricted` proves exploitability; it is still the *owner's* billing you are touching. One probe per key per API is the ceiling. Do not hammer an API.
* Some regulations forbid outbound traffic to Google from an engagement network. Use `--no-network` there; the report will classify every key as `unknown` with a note.
* If the engagement prohibits contacting third-party services at all, run with `--dry-run` and paste the printed payload into the report as "would-test" evidence.
