#!/usr/bin/env python3
"""Unit tests for the pure (offline) helper layer of the mobile-security tools.

Covers the parts that are deterministic and need no MobSF/Beetle/jadx/network:
  * beetle_mastg_mapper: _map_masvs_to_mastg, _map_by_keywords, _map_finding, _severity_sort_key
  * mobsf_mastg_mapper:  _map_to_mastg, _severity_sort_key
  * compare_mobsf_beetle: _severity_sort_key
  * verify_google_api_keys: _normalize_unicode, KeyResult.severity, extract_keys_from_mobsf,
                            verify_key(dry_run=True)

Only stdlib. No third-party imports, no live infra.

Run:  python skills/mobile-security/tools/test_mobile_tools.py
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import beetle_mastg_mapper as bm  # noqa: E402
import mobsf_mastg_mapper as mm  # noqa: E402
import compare_mobsf_beetle as cm  # noqa: E402
import verify_google_api_keys as vgk  # noqa: E402
import mastg_ids  # noqa: E402
import android_apk_static_scanner as asc  # noqa: E402
import output_validator as ov  # noqa: E402
import pipeline_discovery as pd  # noqa: E402
import adb_helpers as ah  # noqa: E402
import checklist_text as ct  # noqa: E402


class BeetleMapper(unittest.TestCase):
    def test_masvs_tag_hit(self):
        # MASVS-CRYPTO must resolve to at least one MASTG id.
        tag = next(iter(bm.MASVS_TO_MASTG))
        self.assertEqual(bm._map_masvs_to_mastg(tag), bm.MASVS_TO_MASTG[tag])
        self.assertEqual(bm._map_masvs_to_mastg(tag.lower()), bm.MASVS_TO_MASTG[tag])

    def test_masvs_missing_or_unknown(self):
        self.assertEqual(bm._map_masvs_to_mastg(None), [])
        self.assertEqual(bm._map_masvs_to_mastg('MASVS-NOT-A-REAL-TAG'), [])

    def test_keyword_sqlite_maps_to_code(self):
        ids = bm._map_by_keywords('Raw SQLite query', 'code', 'raw sql used')
        self.assertIn('MSTG-CODE-2', ids)

    def test_keyword_no_match_returns_empty(self):
        self.assertEqual(bm._map_by_keywords('zzz', 'yyy', 'xxx'), [])

    def test_finding_prefers_masvs_over_keywords(self):
        tag = next(iter(bm.MASVS_TO_MASTG))
        finding = {'masvs': tag, 'title': 'sqlite raw', 'category': 'code', 'description': 'raw sql'}
        # _map_finding migrates legacy ids to v2 (MASVS-*).
        self.assertEqual(bm._map_finding(finding),
                         [mastg_ids.legacy_to_masvs(x) for x in bm.MASVS_TO_MASTG[tag]])

    def test_finding_falls_back_to_keyword(self):
        finding = {'title': 'Raw SQLite query', 'category': 'code', 'description': 'raw sql'}
        self.assertIn('MASVS-CODE-2', bm._map_finding(finding))

    def test_finding_unknown_default(self):
        self.assertEqual(bm._map_finding({'title': 'zzz', 'category': 'yyy', 'description': 'xxx'}),
                         ['MSTG-UNKNOWN'])

    def test_severity_sort_key(self):
        self.assertGreater(bm._severity_sort_key('CRITICAL'), bm._severity_sort_key('high'))
        self.assertGreater(bm._severity_sort_key('High'), bm._severity_sort_key('medium'))
        self.assertGreater(bm._severity_sort_key('low'), bm._severity_sort_key('info'))
        self.assertEqual(bm._severity_sort_key('bogus'), 0)


class MobsfMapper(unittest.TestCase):
    def test_explicit_rule_hit(self):
        key = next(iter(mm.RULE_TO_MASTG))
        # _map_to_mastg migrates legacy ids to v2 (MASVS-*).
        expected = [mastg_ids.legacy_to_masvs(x) for x in mm.RULE_TO_MASTG[key]]
        self.assertEqual(mm._map_to_mastg(key, '', ''), expected)

    def test_keyword_fallback(self):
        ids = mm._map_to_mastg('', 'Raw SQLite query', 'raw sql')
        self.assertIn('MASVS-CODE-2', ids)

    def test_unknown_default(self):
        self.assertEqual(mm._map_to_mastg('', 'zzz', 'yyy'), ['MSTG-UNKNOWN'])

    def test_severity_sort_key(self):
        # MobSF uses high/hotspot/warning/info/secure/good (no "critical").
        self.assertGreater(mm._severity_sort_key('high'), mm._severity_sort_key('warning'))
        self.assertGreater(mm._severity_sort_key('warning'), mm._severity_sort_key('info'))
        self.assertEqual(mm._severity_sort_key('bogus'), 0)


class CompareSeverity(unittest.TestCase):
    def test_severity_sort_key(self):
        self.assertGreater(cm._severity_sort_key('critical'), cm._severity_sort_key('medium'))
        self.assertEqual(cm._severity_sort_key('bogus'), 0)


class MastgIds(unittest.TestCase):
    def test_normalize_category_all_formats(self):
        self.assertEqual(mastg_ids.normalize_category('MSTG-NETWORK-1'), 'NETWORK')
        self.assertEqual(mastg_ids.normalize_category('MASVS-NETWORK-1'), 'NETWORK')
        self.assertEqual(mastg_ids.normalize_category('MASTG-TEST-0208'), 'CRYPTO')
        self.assertEqual(mastg_ids.normalize_category('MASTG-TEST-0399'), 'CODE')
        self.assertEqual(mastg_ids.normalize_category('MSTG-UNKNOWN'), 'OTHER')

    def test_legacy_to_masvs(self):
        self.assertEqual(mastg_ids.legacy_to_masvs('MSTG-STORAGE-4'), 'MASVS-STORAGE-4')
        self.assertEqual(mastg_ids.legacy_to_masvs('MSTG-ARCH-2'), 'MASVS-CODE-2')
        self.assertEqual(mastg_ids.legacy_to_masvs('MASVS-CODE-1'), 'MASVS-CODE-1')
        self.assertEqual(mastg_ids.legacy_to_masvs('MSTG-UNKNOWN'), 'MSTG-UNKNOWN')

    def test_category_title(self):
        self.assertEqual(mastg_ids.category_title('MASTG-TEST-0362'), 'Privacy')

    def test_no_legacy_mstg_ids_survive_conversion(self):
        # C2 guarantee: every MSTG id in the mapper rule tables must convert to
        # a MASVS v2 id (no bare 'MSTG-<CAT>-N' leaks into emitted output).
        import re
        legacy = re.compile(r'^MSTG-(?!UNKNOWN)[A-Z]+-\d+$')
        pool = []
        for vals in bm.MASVS_TO_MASTG.values():
            pool.extend(vals)
        for vals in mm.RULE_TO_MASTG.values():
            pool.extend(vals)
        self.assertTrue(pool)
        for old in pool:
            new = mastg_ids.legacy_to_masvs(old)
            self.assertFalse(legacy.match(new),
                             f'{old} -> {new} still looks legacy')


class ApiKeyVerifier(unittest.TestCase):
    VALID_KEY = 'AIza' + 'A' * 35  # matches API_KEY_RE shape

    def test_normalize_unicode_folds_curly_apostrophe(self):
        folded = vgk._normalize_unicode('wasn\u2019t valid')
        self.assertIn("wasn't valid", folded)

    def test_severity_mapping(self):
        kr = vgk.KeyResult(key=self.VALID_KEY, hints=[])
        for classification, severity in (
            ('live_unrestricted', 'High'),
            ('live_restricted', 'High'),
            ('app_restricted', 'Info'),
            ('api_not_enabled', 'Info'),
            ('revoked', 'Info'),
            ('unknown', 'Low'),
        ):
            kr.classification = classification
            self.assertEqual(kr.severity, severity, classification)

    def test_extract_keys_from_mobsf_secrets(self):
        report = {'secrets': [self.VALID_KEY, 'not-a-key']}
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'report.json'
            p.write_text(json.dumps(report), encoding='utf-8')
            keys = vgk.extract_keys_from_mobsf(p)
        self.assertIn(self.VALID_KEY, keys)
        self.assertEqual(keys[self.VALID_KEY], ['mobsf:secrets'])

    def test_extract_keys_from_mobsf_urls(self):
        report = {'urls': [{'path': 'app.js', 'urls': [
            f'https://maps.googleapis.com/maps/api/js?key={self.VALID_KEY}']}]}
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'report.json'
            p.write_text(json.dumps(report), encoding='utf-8')
            keys = vgk.extract_keys_from_mobsf(p)
        self.assertIn(self.VALID_KEY, keys)
        self.assertIn('app.js', keys[self.VALID_KEY])

    def test_extract_keys_from_mobsf_named_fields(self):
        # MobSF stores google_api_key / google_maps_key inside appsec as
        # 'key : value' strings, not bare AIza tokens. Must still be found.
        report = {'appsec': {
            'google_api_key': f'google_api_key : {self.VALID_KEY}',
            'google_maps_key': f'google_maps_key : {"AIza" + "B"*35}',
        }}
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'report.json'
            p.write_text(json.dumps(report), encoding='utf-8')
            keys = vgk.extract_keys_from_mobsf(p)
        self.assertIn(self.VALID_KEY, keys)
        self.assertTrue(any('appsec' in h for h in keys[self.VALID_KEY]))

    def test_main_returns_zero_when_no_keys(self):
        # No AIza keys is a valid outcome -> exit 0, not 3.
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'report.json'
            p.write_text(json.dumps({'code_analysis': {}}), encoding='utf-8')
            rc = vgk.main(['-r', str(p), '-o', td, '--no-network'])
        self.assertEqual(rc, 0)

    def test_verify_key_dry_run_sends_nothing(self):
        kr = vgk.verify_key(self.VALID_KEY, [], dry_run=True)
        self.assertEqual(kr.classification, 'unknown')
        self.assertEqual(kr.probes, {})
        self.assertIn('dry-run', kr.details)


class AndroidScannerFixture(unittest.TestCase):
    """Fixture-based check that the Android static scanner's V2 rules fire.

    Builds a tiny synthetic apktool-style tree in a temp dir and drives the
    scanner's functions directly. Asserts a couple of deterministic V2 findings
    appear and that every finding carries a confidence field.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name) / 'fake_apk'
        (root / 'smali' / 'com' / 'example').mkdir(parents=True)
        (root / 'AndroidManifest.xml').write_text(
            '<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
            'package="com.example.app"><uses-sdk android:minSdkVersion="21"/>'
            '<application><provider android:name=".P" android:exported="true"/>'
            '</application></manifest>',
            encoding='utf-8')
        (root / 'smali' / 'com' / 'example' / 'Main.smali').write_text(
            '.class public Lcom/example/Main;\n'
            'const-string v0, "DES"\n'
            'invoke-static {v0}, Ljavax/crypto/Cipher;->getInstance(Ljava/lang/String;)Ljavax/crypto/Cipher;\n'
            'invoke-virtual {v9, v10}, Landroid/webkit/WebView;->setWebContentsDebuggingEnabled(Z)V\n'
            'const-string v1, "AppUpdateManager"\n',
            encoding='utf-8')
        self._old_root = asc.ROOT
        asc.ROOT = root
        asc.findings.clear()

    def tearDown(self):
        asc.ROOT = self._old_root
        asc.findings.clear()
        self._tmp.cleanup()

    def test_v2_rules_fire_and_have_confidence(self):
        collected = asc.scan_smali_app_only()
        asc.scan_mastg_v2_android(collected)
        ids = {f['id'] for f in asc.findings}
        # Single-pass collection produced smali text for the V2 pass.
        self.assertTrue(collected)
        self.assertIn('V2-A01', ids)   # weak crypto (DES)
        self.assertIn('V2-A09', ids)   # WebView debugging
        self.assertIn('V2-A23', ids)   # low minSdkVersion (manifest)
        # Every finding must carry a confidence tier.
        self.assertTrue(all('confidence' in f for f in asc.findings))


class OutputValidator(unittest.TestCase):
    def test_mobsf_good_report_no_warnings(self):
        rep = {'code_analysis': {'findings': {}}, 'manifest_analysis': {}}
        self.assertEqual(ov.validate_mobsf_report(rep), [])

    def test_mobsf_non_dict_flagged(self):
        self.assertTrue(ov.validate_mobsf_report([1, 2, 3]))

    def test_mobsf_wrong_file_flagged(self):
        self.assertTrue(ov.validate_mobsf_report({'foo': 'bar'}))

    def test_mobsf_bad_type_flagged(self):
        w = ov.validate_mobsf_report({'code_analysis': [], 'manifest_analysis': {}})
        self.assertTrue(any('code_analysis' in x for x in w))

    def test_mobsf_ios_shapes_accepted(self):
        # iOS MobSF: info_plist is str, binary_analysis is dict -> no warnings.
        rep = {'info_plist': '<?xml', 'binary_analysis': {}, 'ats_analysis': {}}
        self.assertEqual(ov.validate_mobsf_report(rep), [])

    def test_beetle_good(self):
        self.assertEqual(ov.validate_beetle_report({'findings': [{'title': 'x'}]}), [])

    def test_beetle_wrong_file(self):
        self.assertTrue(ov.validate_beetle_report({'nope': 1}))

    def test_dynamic_good(self):
        self.assertEqual(ov.validate_dynamic_report({'droidmon': {}, 'apimon': {}}), [])

    def test_dynamic_wrong_file(self):
        self.assertTrue(ov.validate_dynamic_report({'unrelated': True}))

    def test_warn_or_log_returns_clean_flag(self):
        import logging
        lg = logging.getLogger('t')
        self.assertTrue(ov.warn_or_log([], lg))
        self.assertFalse(ov.warn_or_log(['w1'], lg))


class PipelineDiscovery(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _write(self, name, obj):
        import json as _json
        (self.dir / name).write_text(_json.dumps(obj), encoding='utf-8')
        return self.dir / name

    def test_extract_md5(self):
        p = self._write('r.json', {'md5': '0123456789abcdef0123456789abcdef'})
        self.assertEqual(pd._extract_md5_from_report(p), '0123456789abcdef0123456789abcdef')
        p2 = self._write('bad.json', {'md5': 'nothex'})
        self.assertIsNone(pd._extract_md5_from_report(p2))

    def test_extract_bundle_id_android_and_ios(self):
        p = self._write('a.json', {'package_name': 'com.example.testapp'})
        self.assertEqual(pd._extract_bundle_id(p), 'com.example.testapp')
        ios = self._write('i.json', {'info_plist': '<key>CFBundleIdentifier</key><string>com.x.y</string>'})
        self.assertEqual(pd._extract_bundle_id(ios), 'com.x.y')

    def test_find_mobsf_report_by_hash(self):
        target = self._write('sample_scan.json', {'md5': 'abcdef0123456789abcdef0123456789'})
        self._write('other.json', {'md5': 'ffffffffffffffffffffffffffffffff'})
        hit = pd._find_mobsf_report_by_hash(self.dir, 'abcdef0123456789abcdef0123456789')
        self.assertEqual(hit, target)

    def test_find_beetle_findings_by_scan(self):
        p = self._write('scan_abc123_findings.json', {'findings': []})
        self.assertEqual(pd._find_beetle_findings_by_scan(self.dir, 'abc123'), p)

    def test_extract_beetle_scan_id(self):
        out = 'Upload accepted, scan ID: 12345678-1234-1234-1234-123456789abc'
        self.assertEqual(pd._extract_beetle_scan_id(out), '12345678-1234-1234-1234-123456789abc')
        self.assertIsNone(pd._extract_beetle_scan_id('no id here'))


class ChecklistText(unittest.TestCase):
    def test_clean_title_strips_brackets_and_html(self):
        self.assertEqual(ct._clean_title('[HIGH] SQL Injection <b>x</b>'), 'SQL Injection x')
        self.assertEqual(ct._clean_title(''), 'Untitled finding')

    def test_sanitize_cell_text(self):
        self.assertEqual(ct._sanitize_cell_text('a\x00b\x07c'), 'abc')
        self.assertEqual(ct._sanitize_cell_text(None), '')

    def test_normalize_title_for_dedup(self):
        self.assertEqual(ct._normalize_title('SQL Injection!'), 'sqlinjection')

    def test_derive_severity_for_dynamic(self):
        self.assertEqual(ct._derive_severity_for_dynamic('cleartext http://x'), 'High')
        self.assertEqual(ct._derive_severity_for_dynamic('sqlite database'), 'Medium')
        self.assertEqual(ct._derive_severity_for_dynamic('something else'), 'Low')


class AdbHelpers(unittest.TestCase):
    def test_which_python_resolves(self):
        self.assertIsNotNone(ah._which(sys.executable if Path(sys.executable).name == 'python.exe' else 'python') or ah._which('python'))

    def test_which_missing_is_none(self):
        self.assertIsNone(ah._which('definitely-not-real-xyz'))

    def test_run_captures_stdout(self):
        cp = ah._run([sys.executable, '-c', 'print("hi")'])
        self.assertEqual(cp.stdout.strip(), 'hi')


if __name__ == '__main__':
    unittest.main(verbosity=2)