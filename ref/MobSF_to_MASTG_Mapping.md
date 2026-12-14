# MobSF Findings → OWASP MASTG Mapping

Use this reference to cross-reference MobSF static-analysis findings with the relevant OWASP MASTG test cases for Android. The mapping is also implemented in `tools/mobsf_mastg_mapper.py`, which reads a MobSF JSON report and produces a Markdown triage document.

## Mapping table

| MobSF rule / category | Typical MobSF section | MASTG test IDs | Notes |
|---|---|---|---|
| `android_logging` | `code_analysis` | MSTG-STORAGE-3 | Logcat leakage of sensitive data. |
| `android_sql_raw_query`, `android_sqlite` | `code_analysis` | MSTG-PLATFORM-2, MSTG-CODE-2 | Raw SQL / SQL injection risk. |
| `android_hardcoded_api_keys`, `hardcoded_secrets`, `secrets` | `code_analysis`, `secrets` | MSTG-STORAGE-4, MSTG-AUTH-1 | Keys/tokens shipped in binary. |
| `android_write_external_storage`, `android_external_storage`, `android_world_readable`, `android_world_writable` | `code_analysis` | MSTG-STORAGE-1, MSTG-STORAGE-2 | Insecure local storage. |
| `android_weak_crypto`, `android_crypto_prng`, `android_insecure_random` | `code_analysis`, `binary_analysis` | MSTG-CRYPTO-1, MSTG-CRYPTO-2, MSTG-CRYPTO-3, MSTG-CRYPTO-4, MSTG-CRYPTO-5, MSTG-CRYPTO-6 | Weak/insecure cryptography. |
| `android_ssl_pinning`, `android_tls_pinning` | `code_analysis`, `network_security` | MSTG-NETWORK-3, MSTG-NETWORK-4 | Certificate pinning. |
| `android_cleartext_traffic`, `uses_cleartext_traffic`, `android_http` | `code_analysis`, `manifest_analysis`, `network_security` | MSTG-NETWORK-1 | Cleartext traffic permitted. |
| `android_network_security_config`, `has_network_security` | `manifest_analysis`, `network_security` | MSTG-NETWORK-3, MSTG-NETWORK-4 | Custom trust / pinning config. |
| `android_certificate_transparency` | `code_analysis`, `network_security` | MSTG-NETWORK-4 | CT enforcement. |
| `android_exported_activity`, `android_exported_service`, `android_exported_receiver`, `android_exported_provider`, `exported_protected_permission_not_defined` | `manifest_analysis` | MSTG-PLATFORM-1, MSTG-PLATFORM-2 | Exported components / IPC. |
| `android_webview`, `android_webview_javascript_bridge`, `android_javascript_enabled`, `android_dynamic_code_loading`, `android_reflection` | `code_analysis` | MSTG-PLATFORM-5, MSTG-PLATFORM-6 | WebView / dynamic code risks. |
| `android_clipboard` | `code_analysis` | MSTG-PLATFORM-4 | Clipboard access to sensitive data. |
| `android_root_detection`, `root_detection`, `android_emulator_detection` | `code_analysis`, `binary_analysis` | MSTG-RESILIENCE-1 | Root / emulator detection. |
| `android_debug_detection`, `android_debug_enabled` | `code_analysis`, `manifest_analysis` | MSTG-RESILIENCE-2 | Debug mode / anti-debug. |
| `android_obfuscation` | `code_analysis`, `binary_analysis` | MSTG-RESILIENCE-3 | Code obfuscation. |
| `android_tamper_detection` | `code_analysis`, `binary_analysis` | MSTG-RESILIENCE-4 | Tamper detection. |
| `allowBackup` / `android_allow_backup` | `manifest_analysis` | MSTG-STORAGE-2 | Backup exposure. |
| `usesCleartextTraffic` | `manifest_analysis` | MSTG-NETWORK-1 | Cleartext traffic. |
| `custom_permissions`, `dangerous_permissions` | `manifest_analysis`, `permissions` | MSTG-PLATFORM-1, MSTG-PLATFORM-2 | Permission model issues. |
| `privacy_trackers`, `advertising_id`, `tracker` | `code_analysis`, `binary_analysis`, `trackers` | MASTG-TEST-0254, MASTG-TEST-0318, MSTG-STORAGE-4 | Privacy-related SDKs, advertising identifiers, and tracking domains. |

## Workflow

1. **Scan** with `tools/mobsf_scanner.py` to obtain `report.json`.
2. **Decompile** with `tools/jadx_decompile.py` to get readable Java/XML sources, or reuse MobSF's own decompiled sources from `~/.MobSF/uploads/<md5>/java_source`.
3. **Map** with `tools/mobsf_mastg_mapper.py -r report.json -d <decompiled-dir>`.
4. **Triage** the resulting Markdown report:
   - Open the mapped Java/XML files in the decompiled output.
   - Verify the MobSF finding at the reported line numbers.
   - Run the MASTG test-case commands from `ref/OWASP_MASTG_Android_APK_Static_Pentest_Guide_Windows.md` for each mapped ID.

## Notes

- Binary/native analysis findings are excluded by default because they are numerous and often duplicate code-level findings. Add `--include-binary` to include them.
- Secure/good findings are included by default to show positive controls (e.g., certificate pinning, cleartext disabled). Use `--exclude-secure` to hide them and focus only on issues.
- The mapper falls back to keyword matching when MobSF does not provide an explicit rule name (common for `appsec` and `network_security` items).

## Tips

- MobSF file references are relative to the decompiled `sources/` directory produced by jadx (e.g., `com/example/App.java` → `sources/com/example/App.java`).
- Some findings reference framework classes or third-party libraries. Focus on files under the application's package namespace first.
- For `secrets`, validate each hit manually; many are false positives such as build IDs or public metadata.
- Use the scorecard (`security_score`) as a quick risk gauge, but never rely on it alone for a final assessment.
