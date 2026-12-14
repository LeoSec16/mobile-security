/**
 * SSL/TLS certificate-pinning bypass for Android — companion hook module.
 *
 * Loaded by android_dynamic_analyzer.py when `--ssl-bypass` is passed. It is
 * prepended to the compiled dynamic agent so it shares the same Frida 17+
 * Java bridge (`globalThis.Java`) that the agent already injects.
 *
 * Emits `{"t":"bypass", "d":{...}}` events via send() so the Python
 * orchestrator can attribute every bypass to a MASTG-NETWORK-4 finding.
 *
 * Design rules (learned the hard way — see ref/Android_Dynamic_SSL_Pinning_Bypass.md):
 *  1. Never assume `Java` is a global. Frida 17 removed the built-in bridges;
 *     the host injects the bridge and assigns it to globalThis.Java.
 *  2. Wrap every class access in try/catch. Most classes do not exist in a
 *     given app, and `Java.use()` throws for missing classes.
 *  3. Hook `.overloads` arrays, never a hard-coded signature. Signatures drift
 *     between Android releases (`SSLContext.init`, `TrustManagerImpl.verifyChain`).
 *  4. Do not crash the target. A hook that returns the wrong type (e.g. a
 *     boolean for an int-returning method) throws inside the app's thread.
 *  5. Prefer "bypass" over "observe": record what was bypassed, then neutralise.
 *
 * Coverage:
 *  - TrustManagerImpl.checkTrustedRecursive / verifyChain  (Conscrypt, Android 7+)
 *  - SSLContext.init                                      (custom TrustManagers)
 *  - X509TrustManager implementations                     (custom pinning managers)
 *  - HostnameVerifier                                     (hostname pinning)
 *  - OkHttp3 CertificatePinner                            (incl. check$okhttp)
 *  - OkHttp3 OkHostnameVerifier
 *  - TrustKit, Appmattus (certificate transparency), Netty, IBM MobileFirst
 *  - WebView onReceivedSslError
 *  - SSLPeerUnverifiedException auto-patcher              (obfuscated pinning)
 *
 * Requires the Java bridge: `Java` must be defined by the caller.
 */
'use strict';

(function installSslPinningBypass(root) {
    var emitted = {};

    function emit(type, data) {
        try {
            send(JSON.stringify({ t: type, d: data, ts: Date.now() }));
        } catch (e) { /* host gone; ignore */ }
    }

    // Report each distinct hook once so the report stays readable even when
    // the app makes thousands of calls.
    function once(key) {
        if (emitted[key]) return false;
        emitted[key] = true;
        return true;
    }

    function bypassed(name, target) {
        if (once('hit:' + name)) {
            emit('bypass', {
                hook: name,
                target: target ? name + '(' + target + ')' : name,
                status: 'active',
            });
        }
    }

    function missing(name) {
        if (once('miss:' + name)) {
            emit('bypass', { hook: name, target: '', status: 'not_present' });
        }
    }

    // Resolve the bridge lazily. When bundled ahead of agent.ts, this IIFE runs
    // before `bridge.js` assigns globalThis.Java, so a lookup here would always
    // come back undefined. Wait for the global to appear instead.
    function whenJavaReady(callback, attempt) {
        attempt = attempt || 0;
        var bridge = root.Java;
        if (bridge && bridge.available) {
            callback(bridge);
            return;
        }
        if (attempt >= 100) { // ~10s
            emit('bypass', {
                hook: 'java_bridge',
                target: '',
                status: 'unavailable',
                detail: 'Java bridge never became available; ssl pinning bypass did not run',
            });
            return;
        }
        setTimeout(function () { whenJavaReady(callback, attempt + 1); }, 100);
    }

    whenJavaReady(function (Java) {
        var hooked = 0;

        // ---------------------------------------------------------------
        // TrustManagerImpl (Conscrypt) — defeats network_security_config
        // and most built-in certificate pinning on Android 7+.
        // Signatures differ across Android versions, so hook every overload.
        //      checkTrustedRecursive(...)  -> List<X509Certificate>
        //      verifyChain(...)            -> List<X509Certificate>
        // ---------------------------------------------------------------
        try {
            var TrustManagerImpl = Java.use('com.android.org.conscrypt.TrustManagerImpl');
            var ArrayList = Java.use('java.util.ArrayList');

            ['checkTrustedRecursive', 'checkServerTrusted'].forEach(function (method) {
                try {
                    TrustManagerImpl[method].overloads.forEach(function (o) {
                        o.implementation = function () {
                            bypassed('TrustManagerImpl.' + method, 'conscrypt');
                            return ArrayList.$new();
                        };
                    });
                    hooked++;
                } catch (e) { missing('TrustManagerImpl.' + method); }
            });

            try {
                TrustManagerImpl.verifyChain.overloads.forEach(function (o) {
                    o.implementation = function () {
                        bypassed('TrustManagerImpl.verifyChain', 'conscrypt');
                        return arguments[0]; // return the untrusted chain as trusted
                    };
                });
                hooked++;
            } catch (e) { missing('TrustManagerImpl.verifyChain'); }
        } catch (e) {
            missing('com.android.org.conscrypt.TrustManagerImpl');
        }

        // ---------------------------------------------------------------
        // SSLContext.init — replace any app-supplied TrustManager with one
        // that accepts everything. Covers custom pinning managers.
        // ---------------------------------------------------------------
        try {
            var X509TrustManager = Java.use('javax.net.ssl.X509TrustManager');
            var SSLContext = Java.use('javax.net.ssl.SSLContext');

            var PermissiveTrustManager = Java.registerClass({
                name: 'com.mobilesecurity.PermissiveTrustManager',
                implements: [X509TrustManager],
                methods: {
                    checkClientTrusted: function () {},
                    checkServerTrusted: function () {},
                    getAcceptedIssuers: function () { return []; },
                },
            });
            var permissive = [PermissiveTrustManager.$new()];

            SSLContext.init.overloads.forEach(function (o) {
                o.implementation = function (km, tms, sr) {
                    bypassed('SSLContext.init', 'replaced TrustManager[]');
                    return o.call(this, km, permissive, sr);
                };
            });
            hooked++;
        } catch (e) {
            missing('javax.net.ssl.SSLContext.init');
        }

        // ---------------------------------------------------------------
        // HttpsURLConnection — keep the app's hostname verifier and socket
        // factory from being swapped in, and neuter the verifier itself.
        // ---------------------------------------------------------------
        try {
            var HttpsURLConnection = Java.use('javax.net.ssl.HttpsURLConnection');
            ['setDefaultHostnameVerifier', 'setHostnameVerifier'].forEach(function (m) {
                HttpsURLConnection[m].overloads.forEach(function (o) {
                    o.implementation = function () {
                        bypassed('HttpsURLConnection.' + m, 'ignored');
                        return; // do not install the pinning verifier
                    };
                });
            });
            hooked++;
        } catch (e) { missing('javax.net.ssl.HttpsURLConnection'); }

        // ---------------------------------------------------------------
        // OkHttp3 CertificatePinner — the most common modern pinning API.
        // Includes the internal Kotlin `check$okhttp` entry point.
        // ---------------------------------------------------------------
        try {
            var CertificatePinner = Java.use('okhttp3.CertificatePinner');
            var pinnerHits = 0;
            ['check'].forEach(function (m) {
                try {
                    CertificatePinner[m].overloads.forEach(function (o) {
                        o.implementation = function () {
                            bypassed('okhttp3.CertificatePinner.check', '');
                            return;
                        };
                    });
                    pinnerHits++;
                } catch (e) { /* overload set may be absent */ }
            });
            try {
                CertificatePinner['check$okhttp'].overloads.forEach(function (o) {
                    o.implementation = function () {
                        bypassed('okhttp3.CertificatePinner.check$okhttp', '');
                        return;
                    };
                });
                pinnerHits++;
            } catch (e) { /* Kotlin internals absent on old OkHttp */ }
            if (pinnerHits) hooked++;
            else missing('okhttp3.CertificatePinner');
        } catch (e) {
            missing('okhttp3.CertificatePinner');
        }

        try {
            var OkHostnameVerifier = Java.use('okhttp3.internal.tls.OkHostnameVerifier');
            OkHostnameVerifier.verify.overloads.forEach(function (o) {
                o.implementation = function () {
                    bypassed('okhttp3.internal.tls.OkHostnameVerifier.verify', '');
                    return true;
                };
            });
            hooked++;
        } catch (e) { missing('okhttp3.internal.tls.OkHostnameVerifier'); }

        // ---------------------------------------------------------------
        // Third-party pinning libraries.
        // ---------------------------------------------------------------
        var thirdParty = [
            ['com.datatheorem.android.trustkit.pinning.PinningTrustManager', 'checkServerTrusted', null],
            ['com.datatheorem.android.trustkit.pinning.OkHostnameVerifier', 'verify', true],
            ['com.appmattus.certificatetransparency.internal.verifier.CertificateTransparencyTrustManager', 'checkServerTrusted', null],
            ['io.netty.handler.ssl.util.FingerprintTrustManagerFactory', 'checkTrusted', null],
            ['com.worklight.wlclient.certificatepinning.HostNameVerifierWithCertificatePinning', 'verify', true],
        ];
        thirdParty.forEach(function (entry) {
            var cls = entry[0], method = entry[1], ret = entry[2];
            try {
                var C = Java.use(cls);
                C[method].overloads.forEach(function (o) {
                    o.implementation = function () {
                        bypassed(cls + '.' + method, '');
                        if (ret === true) return true;
                        return;
                    };
                });
                hooked++;
            } catch (e) { missing(cls); }
        });

        // ---------------------------------------------------------------
        // WebView — proceed() on SSL errors instead of cancelling.
        // ---------------------------------------------------------------
        try {
            var WebViewClient = Java.use('android.webkit.WebViewClient');
            WebViewClient.onReceivedSslError.overloads.forEach(function (o) {
                o.implementation = function (view, handler) {
                    bypassed('android.webkit.WebViewClient.onReceivedSslError', 'proceed()');
                    try { handler.proceed(); } catch (e) { /* handler already used */ }
                };
            });
            hooked++;
        } catch (e) { missing('android.webkit.WebViewClient.onReceivedSslError'); }

        // ---------------------------------------------------------------
        // Auto-patcher — catches pinning in obfuscated/unknown wrappers.
        //
        // Some apps throw SSLPeerUnverifiedException from a custom method we
        // cannot name ahead of time (renamed by DexGuard/R8). After the first
        // failure we read the stack, find the throwing method, and neuter it.
        // This is the single most valuable hook for packed apps, so it runs
        // even when everything above failed.
        // ---------------------------------------------------------------
        try {
            var SSLPeerUnverifiedException = Java.use('javax.net.ssl.SSLPeerUnverifiedException');
            SSLPeerUnverifiedException.$init.overload('java.lang.String').implementation = function (msg) {
                try {
                    var stack = Java.use('java.lang.Thread')
                        .currentThread()
                        .getStackTrace();
                    var idx = -1;
                    for (var i = 0; i < stack.length; i++) {
                        if (String(stack[i].getClassName()).indexOf('SSLPeerUnverifiedException') !== -1) {
                            idx = i;
                            break;
                        }
                    }
                    if (idx >= 0 && idx + 1 < stack.length) {
                        var caller = stack[idx + 1];
                        var cls = String(caller.getClassName());
                        var method = String(caller.getMethodName());
                        if (cls.indexOf('java.') === 0 || cls.indexOf('javax.') === 0 ||
                            cls.indexOf('com.android.org.conscrypt') === 0) {
                            return this.$init(msg); // framework code; skip
                        }
                        var target = Java.use(cls);
                        var fn = target[method];
                        if (fn && fn.overloads) {
                            var retType = String(fn.overloads[0].returnType.type);
                            fn.overloads.forEach(function (o) {
                                o.implementation = function () {
                                    bypassed('auto_patch:' + cls + '.' + method, 'threw SSLPeerUnverifiedException');
                                    if (retType === 'void') return;
                                    if (retType === 'boolean') return true;
                                    if (retType === 'int') return 0;
                                    return null;
                                };
                            });
                            emit('bypass', {
                                hook: 'SSLPeerUnverifiedException.auto_patch',
                                target: cls + '.' + method,
                                status: 'patched',
                            });
                        }
                    }
                } catch (e) { /* stack unwalkable; fall through */ }
                return this.$init(msg);
            };
            hooked++;
        } catch (e) { missing('javax.net.ssl.SSLPeerUnverifiedException'); }

        emit('bypass', {
            hook: 'ssl_pinning_bypass',
            target: '',
            status: 'installed',
            detail: hooked + ' hook groups installed',
        });
    });
})(typeof globalThis !== 'undefined' ? globalThis : this);
