# Android Dynamic SSL Pinning Bypass — Field Guide

Practical notes for bypassing TLS certificate pinning on Android with Frida, and
for getting a pinned app to actually run while you capture traffic with Burp or
mitmproxy. Everything here came out of a real engagement; the failure modes are
the ones that cost the most time.

Companion automation:

| Item | Path |
|---|---|
| Bypass hook module | `tools/ssl_pinning_bypass.js` |
| Standalone analyzer flag | `tools/android_dynamic_analyzer.py --ssl-bypass` |
| Pipeline flag | `tools/mobile_assessment_pipeline.py --standalone-dynamic-ssl-bypass` |

---

## 1. Frida 17 broke every legacy unpinning script

Frida 17 removed the built-in `Java` and `ObjC` runtime bridges. A script that
worked fine on Frida 16 now fails immediately with:

```
ReferenceError: 'Java' is not defined
    at <anonymous> (/script1.js:10)
```

The script usually *looks* like it ran, because the surrounding `setTimeout`
swallowed the failure. Do not trust the console banner — check for `Java is not
defined` in the agent's error channel.

**Three ways to get `Java` back:**

| Approach | Command | Notes |
|---|---|---|
| Compile the bridge in (recommended) | `frida-compile entry.js -o bundle.js` with `import Java from 'frida-java-bridge'` | Self-contained bundle, works from both CLI and Python API |
| Python API + frida-tools bridge | `import frida_tools; ... bridges/java.js` | What `agent/build_agent.py` does |
| Downgrade | `pip install frida==16.7.19` | Works, but loses bug fixes; avoid for new work |

This skill uses approach 1/2. `tools/ssl_pinning_bypass.js` never assumes `Java`
is a global — see §5.

---

## 2. `Java.use()` throws for absent classes — always guard

Most unpinning scripts are a long list of `Java.use('okhttp3.CertificatePinner')`
calls. In any given app, most of those classes do not exist, and `Java.use()`
throws. Wrap **every** class access in `try/catch`, and record "not present" so
the report shows what the app actually uses instead of a wall of silence.

The module emits `status: 'not_present'` for each missing library, which becomes
the "Libraries not present" line in the report.

---

## 3. Hard-coded overload signatures drift between Android releases

Two signatures break repeatedly:

**`SSLContext.init`** — the 3-arg overload `(KeyManager[], TrustManager[],
SecureRandom)` is what you want, but resolving it by string is brittle.

**`TrustManagerImpl.verifyChain`** — gained parameters over time, and
`checkTrustedRecursive` no longer takes six arguments.

Never hook a single signature. Iterate the overload set:

```js
SSLContext.init.overloads.forEach(function (o) {
    o.implementation = function (km, tms, sr) {
        return o.call(this, km, permissiveTrustManagers, sr);
    };
});

TrustManagerImpl.checkTrustedRecursive.overloads.forEach(function (o) {
    o.implementation = function () {
        return ArrayList.$new();
    };
});
```

---

## 4. Return the right type or you crash the app

Frida throws inside the app's thread if a hook returns an incompatible type. Real
example from this engagement:

```js
// ExoPlayer's supportsFormat returns an INT bitmask, not a boolean.
VR.supportsFormat.implementation = function (fmt) { return false; };
// -> Error: Implementation for supportsFormat expected return value compatible with int
```

And the resulting crash looks like an app bug, not a hook bug:

```
_Fatal signal 11 (SIGSEGV), code 2 (SEGV_ACCERR)_
  #02 libstagefright.so  VideoRenderQualityTracker::Configuration::Configuration()+186
```

Before overriding a method, read `overload.returnType.type` and return a
matching value (`0` for `int`, `true` for `boolean`, `null` for objects).

---

## 5. Bundled modules see an undefined `Java` (ordering bug)

When the bypass module is bundled *before* the agent that defines the bridge, the
module's IIFE runs first and `globalThis.Java` is still `undefined`. Symptom: the
analyzer reports `Java.available=True` while the bypass reports
`java_bridge_unavailable`.

Fix — resolve the bridge lazily with a short poll:

```js
function whenJavaReady(cb, attempt) {
    attempt = attempt || 0;
    var bridge = root.Java;             // root === globalThis
    if (bridge && bridge.available) { cb(bridge); return; }
    if (attempt >= 100) { /* emit unavailable */ return; }
    setTimeout(function () { whenJavaReady(cb, attempt + 1); }, 100);
}
whenJavaReady(function (Java) { Java.perform(installHooks); });
```

Related: `agent.ts` declares `declare const Java` (a compile-time binding), so
`globalThis.Java` and the agent's `Java` are the same object only because
`bridge.js` does `globalThis.Java = bridge`. Do not assume ordering.

---

## 6. Do not string-concatenate two compiled bundles

Glueing `ssl_pinning_bypass.js` onto the prebuilt `_agent.js` produces:

```
frida.InvalidArgumentError: script(line 313): SyntaxError: unexpected character
```

The prebuilt bundle is minified, ends with a source-map pragma, and contains
emoji comments that the TypeScript parser rejects when re-imported as a module.
Bundle from **source** instead:

```python
entry.write_text("import './ssl_pinning_bypass.js';\nimport './agent.ts';\n")
source = frida.Compiler().build(str(entry))
```

`android_dynamic_analyzer.py::_load_agent_source()` does exactly this.

---

## 7. The bypass is not the crash — prove it

An app that dies right after the hooks install looks like a Frida problem. It is
usually not. Before blaming the script, run the app **with Frida detached**:

```powershell
adb shell am force-stop <pkg>
adb logcat -c
adb shell monkey -p <pkg> -c android.intent.category.LAUNCHER 1
# wait, then inspect
adb logcat -d | Select-String "Fatal signal|libstagefright|SIGSEGV"
```

If it crashes identically, the fault is in the app/ASO/emulator, not the bypass.

### Known emulator crash: `VideoRenderQualityTracker`

On Android 36/37 x86_64 emulator images, any app that plays video via
ExoPlayer/Media3 can segfault while constructing a `MediaCodec`:

```
#02 libstagefright.so  VideoRenderQualityTracker::Configuration::Configuration()+186
#03 libstagefright.so  getFromServerConfigurableFlags+135
#04 libstagefright.so  MediaCodec::MediaCodec(...)
```

`VideoRenderQualityTracker` is a metrics-only component. None of the following
fixed it (all were tried):

| Attempt | Result |
|---|---|
| `setprop debug.stagefright.ccodec 2` | No effect |
| Force synchronous MediaCodec adapter | No effect |
| Disable `MediaCodecVideoRenderer.supportsFormat` | ExoPlayer fell back and crashed anyway |
| `Interceptor.replace` on `getFromServerConfigurableFlags` | Crash persisted in the ctor |
| Symbol lookup for `Configuration()` | Not in the dynamic symbol table |

**Working fix: use an older system image.** Android 11 (API 30) lacks this code
path entirely. Keep an API 30 x86_64 AVD for dynamic work:

```powershell
$sdk = "$env:LOCALAPPDATA\Android\Sdk"
& "$sdk\cmdline-tools\latest\bin\avdmanager.bat" create avd `
  -n Pixel_API30_Test `
  -k "system-images;android-30;google_apis;x86_64" -d pixel_7 --force
& "$sdk\emulator\emulator.exe" -avd Pixel_API30_Test -no-snapshot -gpu swiftshader_indirect
```

---

## 8. Frida `spawn` fails on API 36/37 emulators

```
Failed to spawn: unable to locate android.os.Process.setArgV0() slot; please file a bug
```

The method exists (`android.os.Process.setArgV0(String)` is present in
`framework.jar`), but Frida cannot locate its slot on these ART builds. Observed
on 17.9.1 *and* 17.23.3, so it is not fixed by upgrading.

Workarounds:

* Use an API 30 image (spawn works).
* Attach to an already-running process instead (`--standalone-dynamic-no-spawn`).

The analyzer defaults to `--spawn`; pass `--standalone-dynamic-no-spawn` on
affected images.

---

## 9. Match the client and `frida-server` versions

A host CLI of 17.9.1 against a device server of 17.23.3 fails in confusing ways.
Always transfer the matching server build (`frida-server-<ver>-android-<abi>`)
and verify:

```powershell
frida --version
adb shell /data/local/tmp/frida-server --version
```

Push the correct ABI (x86_64 for the stock emulator, arm64-v8a for ARM images).

---

## 10. Emulator hygiene

* `adb root` on a `userdebug` image, then start the server detached:
  `adb shell "nohup /data/local/tmp/frida-server >/dev/null 2>&1 &"`
* Kill leftovers before restarting:
  `adb shell pkill -f frida-server`
* `adb emu kill` leaves `emulator.exe`/`qemu-system-x86_64` processes behind on
  Windows — `Stop-Process` them before booting a new AVD or the port stays busy.
* Chrome's first-run screen steals focus on a fresh AVD and hides the app under
  test. `adb shell am force-stop com.android.chrome` before launching.

---

## 11. Hook coverage that matters

Ordered by real-world payoff:

| Target | Why | Report label |
|---|---|---|
| `com.android.org.conscrypt.TrustManagerImpl` | Defeats `network_security_config` pinning on Android 7+; catches the most apps | `TrustManagerImpl.checkTrustedRecursive` |
| `javax.net.ssl.SSLContext.init` | Replaces app-supplied TrustManagers | `SSLContext.init` |
| `okhttp3.CertificatePinner` (+ `check$okhttp`) | Most common modern pinning API | `okhttp3.CertificatePinner.check` |
| `HttpsURLConnection.setHostnameVerifier` | Hostname pinning | `HttpsURLConnection.setHostnameVerifier` |
| `SSLPeerUnverifiedException` auto-patcher | Obfuscated/DexGuard pinning you cannot name | `auto_patch:<class>.<method>` |
| `android.webkit.WebViewClient.onReceivedSslError` | WebView traffic | `WebViewClient.onReceivedSslError` |

The **auto-patcher** is the highest-value hook for packed apps. It catches the
exception, walks the stack to find the throwing method, and neuters it. Seen
working against Google Play Services traffic:

```
Thrown by com.google.android.gms.org.conscrypt.ActiveSession->checkPeerCertificatesPresent
[+] automatic exception patch
```

---

## 12. Reading the result

`tools/android_dynamic_analyzer.py --ssl-bypass` writes an `ssl_bypass` key:

```json
{
  "enabled": true,
  "bridge_unavailable": false,
  "verdict": "bypass_effective",
  "fired": [
    "HttpsURLConnection.setDefaultHostnameVerifier(ignored)",
    "TrustManagerImpl.checkTrustedRecursive(conscrypt)"
  ],
  "installed": ["all hook groups"],
  "not_present": ["okhttp3.CertificatePinner", "..."]
}
```

| Verdict | Meaning | Next step |
|---|---|---|
| `bypass_effective` | At least one pinning hook fired on live traffic | Capture with Burp/mitmproxy; test the pinned endpoints |
| `hooks_installed_no_traffic` | Hooks loaded but never triggered | Generate traffic (log in, browse); increase `--duration` |
| `no_pinning_observed` | No pinning class present and nothing fired | The app likely does not pin; verify with the proxy anyway |
| `java_bridge_unavailable` | Bypass could not attach | Check the Frida version/ABI match; see §1, §9 |
| `not_run` | `--ssl-bypass` not passed | Enable it |

---

## 13. Proxy setup checklist

The bypass only defeats *pinning*. Certificate trust is separate:

1. Install your proxy CA as a **system** certificate (rooted device):
   `/system/etc/security/cacerts/<hash>.0`, mode `644`, then reboot.
   On Android 14+ use an APEX/Conscrypt override or a Magisk module.
2. Set the device proxy to your Burp listener and confirm connectivity.
3. Export traffic and confirm the URL shows up under `urls` in the report.

If `urls` stays empty while `bypass_effective` is true, the problem is trust or
proxy configuration, not pinning.

---

## 14. Minimal commands

```powershell
# Bypass + full dynamic instrumentation on an emulator
python skills/mobile-security/tools/android_dynamic_analyzer.py `
  -f "app.apk" --ssl-bypass --spawn --duration 60 `
  --frida-server "frida-server-17.23.3-android-x86_64"

# API 36/37 images where spawn is broken: attach instead
python skills/mobile-security/tools/android_dynamic_analyzer.py `
  -f "app.apk" --ssl-bypass --no-install --duration 60

# Through the pipeline
python skills/mobile-security/tools/mobile_assessment_pipeline.py `
  -f "app.apk" --standalone-dynamic --standalone-dynamic-ssl-bypass `
  --checklist "Mobile_App_Security_Checklist.xlsx"
```
