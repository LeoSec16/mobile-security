/**
 * Frida instrumentation for the standalone Android dynamic analyzer.
 *
 * This script hooks common Android runtime APIs and emits compact JSON events
 * via send(). The Python orchestrator collects the events and converts them
 * into a MobSF-compatible dynamic analysis report.
 *
 * Design goals:
 *  - Keep hooks lightweight so the app remains stable during the run.
 *  - Never crash the target process: every hook is wrapped in try/catch.
 *  - Emit one event per interesting call; deduplication happens on the host.
 *  - Work even when the Java bridge is unavailable (e.g. some x86_64 emulators)
 *    by falling back to native libc hooks for DNS and connect.
 */
'use strict';

function emit(type, data) {
    try {
        send(JSON.stringify({ t: type, d: data, ts: Date.now() }));
    } catch (e) {}
}

function safeStr(obj) {
    if (obj === undefined || obj === null) return '';
    try {
        return obj.toString();
    } catch (e) {
        try {
            return String(obj);
        } catch (e2) {
            return '<unprintable>';
        }
    }
}

function safeIntent(intent) {
    if (!intent) return '';
    try {
        var parts = [];
        var comp = intent.getComponent();
        if (comp) parts.push('cmp=' + safeStr(comp));
        var action = intent.getAction();
        if (action) parts.push('act=' + safeStr(action));
        var data = intent.getData();
        if (data) parts.push('data=' + safeStr(data));
        var extras = intent.getExtras();
        if (extras) parts.push('extras=' + safeStr(extras));
        return parts.join(' ');
    } catch (e) {
        return safeStr(intent);
    }
}

function hookAll(className, methodName, callback) {
    try {
        var cls = Java.use(className);
        var overloads = cls[methodName].overloads;
        overloads.forEach(function (overload) {
            overload.implementation = function () {
                var ret = overload.apply(this, arguments);
                try {
                    callback(ret, arguments, this);
                } catch (e) {}
                return ret;
            };
        });
    } catch (e) {}
}

function hookOne(overloadObj, callback) {
    try {
        overloadObj.implementation = function () {
            var ret = overloadObj.apply(this, arguments);
            try {
                callback(ret, arguments, this);
            } catch (e) {}
            return ret;
        };
    } catch (e) {}
}

function installJavaHooks() {
    Java.perform(function () {
        // =========================================================
        // Network / URLs
        // =========================================================
        try {
            var URL = Java.use('java.net.URL');
            URL.$init.overloads.forEach(function (ovl) {
                hookOne(ovl, function (ret, args, thiz) {
                    emit('url', { url: safeStr(thiz), source: 'java.net.URL.<init>' });
                });
            });
        } catch (e) {}

        try {
            var HttpURLConnection = Java.use('java.net.HttpURLConnection');
            hookAll('java.net.HttpURLConnection', 'connect', function (ret, args, thiz) {
                try {
                    emit('url', { url: safeStr(thiz.getURL()), source: 'HttpURLConnection.connect' });
                } catch (e) {}
            });
            hookAll('java.net.HttpURLConnection', 'getInputStream', function (ret, args, thiz) {
                try {
                    emit('url', { url: safeStr(thiz.getURL()), source: 'HttpURLConnection.getInputStream' });
                } catch (e) {}
            });
            hookAll('java.net.HttpURLConnection', 'getOutputStream', function (ret, args, thiz) {
                try {
                    emit('url', { url: safeStr(thiz.getURL()), source: 'HttpURLConnection.getOutputStream' });
                } catch (e) {}
            });
        } catch (e) {}

        try {
            var HttpsURLConnection = Java.use('javax.net.ssl.HttpsURLConnection');
            hookAll('javax.net.ssl.HttpsURLConnection', 'connect', function (ret, args, thiz) {
                try {
                    emit('url', { url: safeStr(thiz.getURL()), source: 'HttpsURLConnection.connect' });
                } catch (e) {}
            });
        } catch (e) {}

        try {
            var WebView = Java.use('android.webkit.WebView');
            hookAll('android.webkit.WebView', 'loadUrl', function (ret, args, thiz) {
                if (args.length > 0) emit('url', { url: safeStr(args[0]), source: 'WebView.loadUrl' });
            });
            hookAll('android.webkit.WebView', 'loadData', function (ret, args, thiz) {
                if (args.length > 0) emit('url', { url: safeStr(args[0]), source: 'WebView.loadData' });
            });
            hookAll('android.webkit.WebView', 'setJavaScriptEnabled', function (ret, args, thiz) {
                emit('apimon', { api: 'WebView.setJavaScriptEnabled', detail: safeStr(args[0]) });
            });
        } catch (e) {}

        // OkHttp is very common; hook at a high level if present.
        try {
            var RealCall = Java.use('okhttp3.internal.connection.RealCall');
            RealCall.execute.overloads.forEach(function (ovl) {
                hookOne(ovl, function (ret, args, thiz) {
                    try {
                        var req = thiz.request.value;
                        emit('url', { url: safeStr(req.url()), source: 'okhttp3.RealCall.execute' });
                    } catch (e) {}
                });
            });
        } catch (e) {}

        // =========================================================
        // TLS / Certificate handling
        // =========================================================
        hookAll('javax.net.ssl.SSLContext', 'init', function (ret, args, thiz) {
            var tm = 'null';
            try {
                if (args[1] && args[1].$className) tm = args[1].$className;
            } catch (e) {}
            emit('tls', { test: 'SSLContext.init TrustManager', result: tm });
        });

        hookAll('javax.net.ssl.HttpsURLConnection', 'setSSLSocketFactory', function (ret, args, thiz) {
            var name = 'null';
            try { name = args[0] ? args[0].$className : 'null'; } catch (e) {}
            emit('tls', { test: 'HttpsURLConnection.setSSLSocketFactory', result: name });
        });

        hookAll('javax.net.ssl.HttpsURLConnection', 'setHostnameVerifier', function (ret, args, thiz) {
            var name = 'null';
            try { name = args[0] ? args[0].$className : 'null'; } catch (e) {}
            emit('tls', { test: 'HttpsURLConnection.setHostnameVerifier', result: name });
        });

        // =========================================================
        // Crypto
        // =========================================================
        hookAll('javax.crypto.Cipher', 'getInstance', function (ret, args, thiz) {
            emit('apimon', { api: 'Cipher.getInstance', detail: safeStr(args[0]) });
        });
        hookAll('javax.crypto.Cipher', 'doFinal', function (ret, args, thiz) {
            try {
                var algo = thiz.getAlgorithm ? safeStr(thiz.getAlgorithm()) : '?';
                emit('apimon', { api: 'Cipher.doFinal', detail: algo });
            } catch (e) {}
        });
        hookAll('java.security.MessageDigest', 'getInstance', function (ret, args, thiz) {
            emit('apimon', { api: 'MessageDigest.getInstance', detail: safeStr(args[0]) });
        });
        hookAll('java.security.SecureRandom', '$init', function (ret, args, thiz) {
            emit('apimon', { api: 'SecureRandom.<init>', detail: '' });
        });

        // =========================================================
        // Storage / Files / Clipboard
        // =========================================================
        hookAll('android.content.Context', 'getSharedPreferences', function (ret, args, thiz) {
            emit('file', { type: 'shared_prefs', file: safeStr(args[0]) });
        });
        hookAll('android.content.SharedPreferences$Editor', 'putString', function (ret, args, thiz) {
            emit('file', { type: 'shared_prefs_write', file: safeStr(args[0]) });
        });
        hookAll('android.database.sqlite.SQLiteDatabase', 'execSQL', function (ret, args, thiz) {
            emit('file', { type: 'sqlite', file: safeStr(args[0]) });
        });
        hookAll('android.database.sqlite.SQLiteDatabase', 'query', function (ret, args, thiz) {
            try {
                var table = args.length > 0 ? safeStr(args[0]) : '?';
                emit('file', { type: 'sqlite', file: 'query:' + table });
            } catch (e) {}
        });
        hookAll('android.content.ClipboardManager', 'setPrimaryClip', function (ret, args, thiz) {
            emit('file', { type: 'clipboard', file: 'ClipboardManager.setPrimaryClip' });
        });
        hookAll('java.io.FileOutputStream', '$init', function (ret, args, thiz) {
            try {
                var path = args.length > 0 ? safeStr(args[0]) : '?';
                emit('file', { type: 'file_output', file: path });
            } catch (e) {}
        });

        // =========================================================
        // IPC / Intents
        // =========================================================
        try {
            var Activity = Java.use('android.app.Activity');
            Activity.startActivity.overloads.forEach(function (ovl) {
                hookOne(ovl, function (ret, args, thiz) {
                    if (args.length > 0) {
                        emit('apimon', { api: 'Activity.startActivity', detail: safeIntent(args[0]) });
                    }
                });
            });
            Activity.startActivityForIntentSender.overloads.forEach(function (ovl) {
                hookOne(ovl, function (ret, args, thiz) {
                    if (args.length > 0) {
                        emit('apimon', { api: 'Activity.startActivityForIntentSender', detail: safeIntent(args[0]) });
                    }
                });
            });
            Activity.startService.overloads.forEach(function (ovl) {
                hookOne(ovl, function (ret, args, thiz) {
                    if (args.length > 0) {
                        emit('apimon', { api: 'Activity.startService', detail: safeIntent(args[0]) });
                    }
                });
            });
            Activity.sendBroadcast.overloads.forEach(function (ovl) {
                hookOne(ovl, function (ret, args, thiz) {
                    if (args.length > 0) {
                        emit('apimon', { api: 'Activity.sendBroadcast', detail: safeIntent(args[0]) });
                    }
                });
            });
        } catch (e) {}

        try {
            var Context = Java.use('android.content.Context');
            Context.startActivity.overload('android.content.Intent').implementation = function (intent) {
                emit('apimon', { api: 'Context.startActivity', detail: safeIntent(intent) });
                return this.startActivity(intent);
            };
            Context.startService.overload('android.content.Intent').implementation = function (intent) {
                emit('apimon', { api: 'Context.startService', detail: safeIntent(intent) });
                return this.startService(intent);
            };
            Context.sendBroadcast.overload('android.content.Intent').implementation = function (intent) {
                emit('apimon', { api: 'Context.sendBroadcast', detail: safeIntent(intent) });
                return this.sendBroadcast(intent);
            };
        } catch (e) {}

        // =========================================================
        // Root / anti-debug / behavior indicators
        // =========================================================
        hookAll('java.io.File', 'exists', function (ret, args, thiz) {
            try {
                var path = safeStr(thiz);
                if (/\/(su|magisk|xposed|Superuser|Cydia|busybox|rooted|sbin\/su|system\/su|system\/bin\/su)/i.test(path)) {
                    emit('droidmon', { category: 'root', key: 'File.exists(' + path + ')=' + ret });
                }
            } catch (e) {}
        });
        hookAll('android.os.Debug', 'isDebuggerConnected', function (ret, args, thiz) {
            emit('droidmon', { category: 'debug', key: 'Debug.isDebuggerConnected()=' + ret });
        });
        hookAll('java.lang.Runtime', 'exec', function (ret, args, thiz) {
            try {
                emit('droidmon', { category: 'behavior', key: 'Runtime.exec(' + safeStr(args[0]) + ')' });
            } catch (e) {}
        });
        hookAll('java.lang.ProcessBuilder', '$init', function (ret, args, thiz) {
            try {
                emit('droidmon', { category: 'behavior', key: 'ProcessBuilder(' + safeStr(args[0]) + ')' });
            } catch (e) {}
        });
    });
}

function parseIPv4MappedIPv6(addrPtr) {
    // sockaddr_in6 layout: family(2) + port(2) + flowinfo(4) + addr(16) + scope_id(4)
    var bytes = [];
    for (var i = 0; i < 16; i++) {
        bytes.push(addrPtr.add(8 + i).readU8());
    }

    // Check for IPv4-mapped IPv6 (::ffff:x.x.x.x): 10 zero bytes, then 0xff 0xff
    var isV4Mapped = true;
    for (var i = 0; i < 10; i++) {
        if (bytes[i] !== 0) { isV4Mapped = false; break; }
    }
    if (isV4Mapped && bytes[10] === 0xff && bytes[11] === 0xff) {
        return bytes[12] + '.' + bytes[13] + '.' + bytes[14] + '.' + bytes[15];
    }

    // Check for IPv4-compatible IPv6 (::x.x.x.x): 12 zero bytes
    var isV4Compat = true;
    for (var i = 0; i < 12; i++) {
        if (bytes[i] !== 0) { isV4Compat = false; break; }
    }
    if (isV4Compat) {
        return bytes[12] + '.' + bytes[13] + '.' + bytes[14] + '.' + bytes[15];
    }

    // Build a compact IPv6 string.
    var parts = [];
    for (var i = 0; i < 16; i += 2) {
        var word = (bytes[i] << 8) | bytes[i + 1];
        parts.push(word.toString(16));
    }
    return '[' + parts.join(':') + ']';
}

function isLoopbackOrZeroIp(ip) {
    if (!ip || ip === '0.0.0.0') return true;
    if (ip === '127.0.0.1') return true;
    if (ip === '[0000:0000:0000:0000:0000:0000:0000:0000]') return true;
    if (ip === '[0000:0000:0000:0000:0000:0000:0000:0001]') return true;
    if (ip === '[::]') return true;
    if (ip === '[::1]') return true;
    if (ip === '[::ffff:127.0.0.1]') return true;
    return false;
}

function installNativeHooks() {
    var libc = null;
    try {
        libc = Process.findModuleByName('libc.so');
    } catch (e) {}
    if (!libc) {
        emit('frida_logs', { message: 'Native hooks skipped: libc.so not found' });
        return;
    }

    try {
        var getaddrinfo = libc.findExportByName('getaddrinfo');
        if (getaddrinfo && !getaddrinfo.isNull()) {
            Interceptor.attach(getaddrinfo, {
                onEnter: function (args) {
                    try {
                        var node = args[0].readUtf8String();
                        if (node && node.length > 0 && node.indexOf('localhost') !== 0 && !node.match(/^\d/)) {
                            emit('native_net', { type: 'dns', host: node });
                        }
                    } catch (e) {}
                }
            });
        }
    } catch (e) {}

    try {
        var connect = libc.findExportByName('connect');
        if (connect && !connect.isNull()) {
            Interceptor.attach(connect, {
                onEnter: function (args) {
                    try {
                        var sock = args[0].toInt32();
                        var addr = args[1];
                        var family = addr.readU16();
                        var port = -1;
                        var ip = null;
                        if (family === 2) { // AF_INET
                            port = (addr.add(2).readU8() << 8) | addr.add(2).add(1).readU8();
                            ip = [];
                            for (var i = 0; i < 4; i++) {
                                ip.push(addr.add(4).add(i).readU8());
                            }
                            ip = ip.join('.');
                        } else if (family === 10) { // AF_INET6
                            port = (addr.add(2).readU8() << 8) | addr.add(2).add(1).readU8();
                            ip = parseIPv4MappedIPv6(addr);
                        }
                        if (ip && !isLoopbackOrZeroIp(ip)) {
                            emit('native_net', { type: 'connect', family: family, ip: ip, port: port, sock: sock });
                        }
                    } catch (e) {}
                }
            });
        }
    } catch (e) {}
}

function getDiagnostics() {
    var diag = {};
    try { diag.platform = Process.platform; } catch (e) {}
    try { diag.arch = Process.arch; } catch (e) {}
    try { diag.pointerSize = Process.pointerSize; } catch (e) {}
    try { diag.fridaVersion = Frida.version; } catch (e) {}
    try { diag.pid = Process.id; } catch (e) {}
    return diag;
}

(function main() {
    var diagnostics = getDiagnostics();
    emit('frida_logs', { message: 'Hook loader started: ' + JSON.stringify(diagnostics) });

    var javaAvailable = false;
    var javaError = null;
    var javaUndefined = (typeof Java === 'undefined');
    try {
        if (!javaUndefined) {
            javaAvailable = Java.available;
            // Some x86_64 emulator images report Java.available=false initially,
            // but Java.perform is still usable. Try a lightweight probe to confirm.
            if (!javaAvailable) {
                Java.perform(function () {});
                javaAvailable = true;
            }
        }
    } catch (e) {
        javaError = safeStr(e);
        javaAvailable = false;
    }

    diagnostics.javaUndefined = javaUndefined;
    diagnostics.javaAvailable = javaAvailable;
    diagnostics.javaError = javaError;
    emit('java_status', diagnostics);

    if (javaAvailable) {
        try {
            installJavaHooks();
        } catch (e) {
            emit('frida_logs', { message: 'Java hook installation failed: ' + e });
        }
    } else {
        var reason = javaUndefined ? 'Java object is undefined' : 'Java.available is false';
        emit('frida_logs', {
            message: 'Java bridge unavailable on ' + diagnostics.arch +
                ' (' + reason + '); falling back to native hooks. ' +
                'Consider an ARM system image or physical device.'
        });
    }

    try {
        installNativeHooks();
    } catch (e) {
        emit('frida_logs', { message: 'Native hook installation failed: ' + e });
    }

    emit('frida_logs', { message: 'Standalone dynamic hooks loaded (Java=' + javaAvailable + ')' });
})();
