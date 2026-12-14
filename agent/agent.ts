/**
 * Compiled Frida agent for the standalone Android dynamic analyzer.
 *
 * This agent is built with frida.Compiler. The build step injects the Frida
 * CLI's bundled Java bridge (`frida_tools/bridges/java.js`) as `bridge.js`
 * and exposes it as the global `Java` object. This makes Java-level hooks work
 * in scripts injected through Frida's Python API, where Frida 17+ no longer
 * loads the Java bridge automatically.
 *
 * Build:
 *     python build_agent.py
 *
 * Output:
 *     _agent.js
 */
import "./bridge.js";
declare const Java: any;

// Common tracker / analytics domains used to flag privacy-relevant traffic.
const TRACKER_DOMAINS = [
    'google-analytics.com', 'googletagmanager.com', 'firebase.google.com',
    'firebaseio.com', 'crashlytics.com', 'crashlyticsreports-pa.googleapis.com',
    'firebaselogging-pa.googleapis.com', 'adjust.com', 'appsflyer.com',
    'mixpanel.com', 'segment.io', 'segment.com', 'branch.io', 'app-measurement.com',
    'facebook.com', 'graph.facebook.com', 'webengage.com', 'urbairship.com',
    'amplitude.com', 'count.ly', 'mopub.com', 'flurry.com', 'telemetry',
    'analytics', 'tracker', 'metrics',
];

function emit(type: string, data: any): void {
    try {
        send(JSON.stringify({ t: type, d: data, ts: Date.now() }));
    } catch (e) {}
}

function safeStr(obj: any): string {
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

function safeIntent(intent: any): string {
    if (!intent) return '';
    try {
        const parts: string[] = [];
        const comp = intent.getComponent();
        if (comp) parts.push('cmp=' + safeStr(comp));
        const action = intent.getAction();
        if (action) parts.push('act=' + safeStr(action));
        const data = intent.getData();
        if (data) parts.push('data=' + safeStr(data));
        const extras = intent.getExtras();
        if (extras) parts.push('extras=' + safeStr(extras));
        return parts.join(' ');
    } catch (e) {
        return safeStr(intent);
    }
}

type HookCallback = (ret: any, args: any, thiz: any) => void;

function hookAll(className: string, methodName: string, callback: HookCallback): void {
    try {
        const cls = Java.use(className);
        const overloads = (cls as any)[methodName].overloads;
        overloads.forEach((overload: any) => {
            overload.implementation = function (this: any) {
                const ret = overload.apply(this, arguments);
                try {
                    callback(ret, arguments, this);
                } catch (e) {}
                return ret;
            };
        });
    } catch (e) {}
}

function hookOne(overloadObj: any, callback: HookCallback): void {
    try {
        overloadObj.implementation = function (this: any) {
            const ret = overloadObj.apply(this, arguments);
            try {
                callback(ret, arguments, this);
            } catch (e) {}
            return ret;
        };
    } catch (e) {}
}

function installJavaHooks(): void {
    Java.perform(() => {
        function tryHook(label: string, fn: () => void): void {
            try {
                fn();
            } catch (e: any) {
                emit('frida_logs', {
                    message: 'Java hook section failed [' + label + ']: ' + safeStr(e) +
                        (e && e.stack ? ' | ' + e.stack : ''),
                });
            }
        }

        // =========================================================
        // Network / URLs
        // =========================================================
        tryHook('URL', () => {
            const URL = Java.use('java.net.URL');
            URL.$init.overloads.forEach((ovl: any) => {
                hookOne(ovl, (ret, args, thiz) => {
                    emit('url', { url: safeStr(thiz), source: 'java.net.URL.<init>' });
                });
            });
        });

        tryHook('HttpURLConnection', () => {
            Java.use('java.net.HttpURLConnection');
            hookAll('java.net.HttpURLConnection', 'connect', (ret, args, thiz) => {
                try {
                    emit('url', { url: safeStr(thiz.getURL()), source: 'HttpURLConnection.connect' });
                } catch (e) {}
            });
            hookAll('java.net.HttpURLConnection', 'getInputStream', (ret, args, thiz) => {
                try {
                    emit('url', { url: safeStr(thiz.getURL()), source: 'HttpURLConnection.getInputStream' });
                } catch (e) {}
            });
            hookAll('java.net.HttpURLConnection', 'getOutputStream', (ret, args, thiz) => {
                try {
                    emit('url', { url: safeStr(thiz.getURL()), source: 'HttpURLConnection.getOutputStream' });
                } catch (e) {}
            });
        });

        tryHook('HttpsURLConnection', () => {
            Java.use('javax.net.ssl.HttpsURLConnection');
            hookAll('javax.net.ssl.HttpsURLConnection', 'connect', (ret, args, thiz) => {
                try {
                    emit('url', { url: safeStr(thiz.getURL()), source: 'HttpsURLConnection.connect' });
                } catch (e) {}
            });
        });

        // WebView and OkHttp hooks are disabled by default because they can
        // destabilize some apps when combined with UI monkey events.
        // tryHook('WebView', () => { ... });
        // tryHook('OkHttp RealCall', () => { ... });

        // =========================================================
        // TLS / Certificate handling
        // =========================================================
        tryHook('TLS', () => {
            hookAll('javax.net.ssl.SSLContext', 'init', (ret, args, thiz) => {
                let tm = 'null';
                try {
                    if (args[1] && args[1].$className) tm = args[1].$className;
                } catch (e) {}
                emit('tls', { test: 'SSLContext.init TrustManager', result: tm });
            });

            hookAll('javax.net.ssl.HttpsURLConnection', 'setSSLSocketFactory', (ret, args, thiz) => {
                let name = 'null';
                try { name = args[0] ? args[0].$className : 'null'; } catch (e) {}
                emit('tls', { test: 'HttpsURLConnection.setSSLSocketFactory', result: name });
            });

            hookAll('javax.net.ssl.HttpsURLConnection', 'setHostnameVerifier', (ret, args, thiz) => {
                let name = 'null';
                try { name = args[0] ? args[0].$className : 'null'; } catch (e) {}
                emit('tls', { test: 'HttpsURLConnection.setHostnameVerifier', result: name });
            });
        });

        // =========================================================
        // Crypto
        // =========================================================
        tryHook('Crypto', () => {
            hookAll('javax.crypto.Cipher', 'getInstance', (ret, args, thiz) => {
                emit('apimon', { api: 'Cipher.getInstance', detail: safeStr(args[0]) });
            });
            hookAll('javax.crypto.Cipher', 'doFinal', (ret, args, thiz) => {
                try {
                    const algo = (thiz as any).getAlgorithm ? safeStr(thiz.getAlgorithm()) : '?';
                    emit('apimon', { api: 'Cipher.doFinal', detail: algo });
                } catch (e) {}
            });
            hookAll('java.security.MessageDigest', 'getInstance', (ret, args, thiz) => {
                emit('apimon', { api: 'MessageDigest.getInstance', detail: safeStr(args[0]) });
            });
            hookAll('java.security.SecureRandom', '$init', (ret, args, thiz) => {
                emit('apimon', { api: 'SecureRandom.<init>', detail: '' });
            });
        });

        // =========================================================
        // Storage / Files / Clipboard
        // =========================================================
        tryHook('Storage', () => {
            hookAll('android.content.Context', 'getSharedPreferences', (ret, args, thiz) => {
                emit('file', { type: 'shared_prefs', file: safeStr(args[0]) });
            });
            hookAll('android.content.SharedPreferences$Editor', 'putString', (ret, args, thiz) => {
                emit('file', { type: 'shared_prefs_write', file: safeStr(args[0]) });
            });
            hookAll('android.database.sqlite.SQLiteDatabase', 'execSQL', (ret, args, thiz) => {
                emit('file', { type: 'sqlite', file: safeStr(args[0]) });
            });
            hookAll('android.database.sqlite.SQLiteDatabase', 'query', (ret, args, thiz) => {
                try {
                    const table = args.length > 0 ? safeStr(args[0]) : '?';
                    emit('file', { type: 'sqlite', file: 'query:' + table });
                } catch (e) {}
            });
            // ClipboardManager and FileOutputStream hooks can be high-volume and are
            // omitted by default to avoid destabilizing some apps under monkey events.
            // hookAll('android.content.ClipboardManager', 'setPrimaryClip', ...);
            // hookAll('java.io.FileOutputStream', '$init', ...);
        });

        // =========================================================
        // IPC / Intents
        // =========================================================
        tryHook('Activity IPC', () => {
            const Activity = Java.use('android.app.Activity');
            Activity.startActivity.overloads.forEach((ovl: any) => {
                hookOne(ovl, (ret, args, thiz) => {
                    if (args.length > 0 && args[0] !== null) {
                        emit('apimon', { api: 'Activity.startActivity', detail: safeIntent(args[0]) });
                    }
                });
            });
        });

        // =========================================================
        // Root / anti-debug / behavior indicators
        // =========================================================
        // Root/AntiDebug hooks disabled by default because hooking File.exists
        // and Debug.isDebuggerConnected can destabilize some apps.
        // tryHook('Root/AntiDebug', () => { ... });
    });
}

function parseIPv4MappedIPv6(addrPtr: NativePointer): string {
    // sockaddr_in6 layout: family(2) + port(2) + flowinfo(4) + addr(16) + scope_id(4)
    const bytes: number[] = [];
    for (let i = 0; i < 16; i++) {
        bytes.push(addrPtr.add(8 + i).readU8());
    }

    // Check for IPv4-mapped IPv6 (::ffff:x.x.x.x): 10 zero bytes, then 0xff 0xff
    let isV4Mapped = true;
    for (let i = 0; i < 10; i++) {
        if (bytes[i] !== 0) { isV4Mapped = false; break; }
    }
    if (isV4Mapped && bytes[10] === 0xff && bytes[11] === 0xff) {
        return bytes[12] + '.' + bytes[13] + '.' + bytes[14] + '.' + bytes[15];
    }

    // Check for IPv4-compatible IPv6 (::x.x.x.x): 12 zero bytes
    let isV4Compat = true;
    for (let i = 0; i < 12; i++) {
        if (bytes[i] !== 0) { isV4Compat = false; break; }
    }
    if (isV4Compat) {
        return bytes[12] + '.' + bytes[13] + '.' + bytes[14] + '.' + bytes[15];
    }

    // Build a compact IPv6 string.
    const parts: string[] = [];
    for (let i = 0; i < 16; i += 2) {
        const word = (bytes[i] << 8) | bytes[i + 1];
        parts.push(word.toString(16));
    }
    return '[' + parts.join(':') + ']';
}

function isLoopbackOrZeroIp(ip: string): boolean {
    if (!ip || ip === '0.0.0.0') return true;
    if (ip === '127.0.0.1') return true;
    if (ip === '[0000:0000:0000:0000:0000:0000:0000:0000]') return true;
    if (ip === '[0000:0000:0000:0000:0000:0000:0000:0001]') return true;
    return false;
}

function installNativeHooks(): void {
    // Fallback network hooking: observe connect() calls in libc.
    try {
        const libc = Process.findModuleByName('libc.so');
        const connectAddr = libc ? libc.findExportByName('connect') : null;
        if (connectAddr) {
            Interceptor.attach(connectAddr, {
                onEnter(args) {
                    try {
                        const fd = args[0].toInt32();
                        const family = args[1].readU16();
                        if (family === 2) { // AF_INET
                            const port = args[1].add(2).readU16().toString(16);
                            const portNum = parseInt(port, 16);
                            const ipBytes: number[] = [];
                            for (let i = 0; i < 4; i++) {
                                ipBytes.push(args[1].add(4 + i).readU8());
                            }
                            const ip = ipBytes.join('.');
                            if (!isLoopbackOrZeroIp(ip)) {
                                emit('native_net', { type: 'connect', ip: ip + ':' + portNum });
                            }
                        } else if (family === 10) { // AF_INET6
                            const ip = parseIPv4MappedIPv6(args[1]);
                            const port = args[1].add(2).readU16().toString(16);
                            const portNum = parseInt(port, 16);
                            if (!isLoopbackOrZeroIp(ip)) {
                                emit('native_net', { type: 'connect', ip: ip + ':' + portNum });
                            }
                        }
                    } catch (e) {}
                }
            });
        }
    } catch (e) {}
}

function getDiagnostics(): Record<string, any> {
    return {
        platform: Process.platform,
        arch: Process.arch,
        pointerSize: Process.pointerSize,
        fridaVersion: Frida.version,
        pid: Process.id,
    };
}

function main(): void {
    const diagnostics = getDiagnostics();
    emit('frida_logs', { message: 'Hook loader started: ' + JSON.stringify(diagnostics) });

    // Diagnostic: inspect the imported Java bridge object.
    try {
        const javaType = typeof Java;
        const javaKeys = Object.getOwnPropertyNames(Java).join(',');
        const javaProtoKeys = (Java && Java.prototype) ? Object.getOwnPropertyNames(Java.prototype).join(',') : 'none';
        emit('frida_logs', {
            message: `Java bridge import: type=${javaType}, keys=[${javaKeys}], proto=[${javaProtoKeys}]`,
        });
    } catch (e) {
        emit('frida_logs', { message: 'Java bridge import inspection failed: ' + safeStr(e) });
    }

    let javaAvailable: any = null;
    let javaError: string | null = null;
    try {
        javaAvailable = Java.available;
    } catch (e: any) {
        javaError = safeStr(e) + (e && e.stack ? ' | ' + e.stack : '');
        javaAvailable = false;
    }

    diagnostics.javaAvailable = javaAvailable;
    diagnostics.javaError = javaError;
    emit('java_status', diagnostics);

    if (javaAvailable) {
        try {
            installJavaHooks();
        } catch (e) {
            emit('frida_logs', { message: 'Java hook installation failed: ' + safeStr(e) });
        }
    } else {
        emit('frida_logs', {
            message: 'Java bridge unavailable on ' + diagnostics.arch +
                ' (' + (javaError || 'Java.available is false') +
                '); falling back to native hooks.'
        });
    }

    try {
        installNativeHooks();
    } catch (e) {
        emit('frida_logs', { message: 'Native hook installation failed: ' + safeStr(e) });
    }

    emit('frida_logs', { message: 'Standalone dynamic hooks loaded (Java=' + javaAvailable + ')' });
}

main();
