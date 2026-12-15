#!/usr/bin/env python3
import subprocess, os, zipfile, glob, sys, json, re
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'
def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    print(' '.join(a), '->', r.returncode, (r.stdout + r.stderr)[-500:], flush=True)
    return r
def dl(url, name):
    p = '/tmp/' + name
    r = run('curl', '-fsSL', '-A', UA, '-o', p, url)
    if r.returncode != 0 or not os.path.exists(p) or os.path.getsize(p) < 1000000:
        print('DL_FAIL', name, flush=True); return None
    print('DL_OK', name, os.path.getsize(p), flush=True); return p
def entries(p):
    try:
        return zipfile.ZipFile(p).namelist()
    except Exception:
        return []
def version_of(p):
    bt = sorted(glob.glob(os.environ.get('ANDROID_HOME', '') + '/build-tools/*'))
    if not bt:
        return (0,)
    r = subprocess.run([bt[-1] + '/aapt', 'dump', 'badging', p], capture_output=True, text=True)
    m = re.search(r"versionName='([^']+)'", r.stdout)
    v = m.group(1) if m else '0'
    print('VERSION', p, v, flush=True)
    return tuple(int(x) for x in re.findall(r'\d+', v))
def installed():
    r = subprocess.run(['adb', 'shell', 'pm', 'list', 'packages'], capture_output=True, text=True)
    return 'com.roblox.client' in r.stdout
def try_install(args, label):
    run('adb', 'uninstall', 'com.roblox.client')
    print('INSTALL_TRY', label, flush=True)
    run('adb', *args)
    ok = installed(); print('INSTALL_RESULT', label, ok, flush=True); return ok
def collect():
    got = []
    urls = [
        ('https://d.apkpure.com/b/XAPK/com.roblox.client?version=latest', 'pure.xapk'),
        ('https://d.apkpure.com/b/APK/com.roblox.client?version=latest', 'pure.apk'),
    ]
    for u, n in urls:
        p = dl(u, n)
        if p: got.append(p)
    r = run('curl', '-s', '-A', UA, 'https://ws75.aptoide.com/api/7/apps/search/query=roblox/limit=20')
    try:
        d = json.loads(r.stdout)
        for i, app in enumerate(d.get('datalist', {}).get('list', [])):
            f = app.get('file', {})
            path = f.get('path') or f.get('path_alt')
            print('APTOIDE', i, app.get('package'), f.get('vername'), f.get('hardware', {}), flush=True)
            if path and app.get('package') == 'com.roblox.client':
                p = dl(path, 'aptoide-%d.apk' % i)
                if p: got.append(p)
    except Exception as e:
        print('APTOIDE_FAIL', e, flush=True)
    for page in ['https://apkcombo.com/roblox/com.roblox.client/old-versions/2.749.1425/', 'https://apkcombo.com/roblox/com.roblox.client/']:
        r = run('curl', '-sL', '-A', UA, '-e', 'https://apkcombo.com/', page)
        html = r.stdout
        print('APKCOMBO_PAGE', page, len(html), flush=True)
        found = re.findall(r'https?://[^"\'<> ]+\.(?:apk|xapk)(?:\?[^"\'<> ]*)?', html)
        for i, u in enumerate(dict.fromkeys(found)):
            print('APKCOMBO_URL', u[:200], flush=True)
            p = dl(u.replace('&amp;', '&'), 'combo-%d.apk' % i)
            if p: got.append(p)
    return got
def expand(got):
    apks = []
    for p in got:
        ents = entries(p)
        inner = [e for e in ents if e.endswith('.apk')]
        if inner:
            print('BUNDLE', p, inner, flush=True)
            z = zipfile.ZipFile(p)
            for e in inner:
                out = '/tmp/' + os.path.basename(p) + '-' + os.path.basename(e)
                with z.open(e) as src, open(out, 'wb') as dst:
                    dst.write(src.read())
                apks.append(out)
        elif 'AndroidManifest.xml' in ents:
            apks.append(p)
    return apks
def merge_install(base, libsrc, abi):
    try:
        merged = '/tmp/merged-unsigned.apk'
        zb = zipfile.ZipFile(base); zl = zipfile.ZipFile(libsrc)
        libnames = [e for e in zl.namelist() if e.startswith('lib/' + abi + '/') and e.endswith('.so')]
        with zipfile.ZipFile(merged, 'w') as out:
            for info in zb.infolist():
                e = info.filename
                if e.startswith('META-INF/') or e.startswith('lib/'):
                    continue
                data = zb.read(e)
                if e == 'resources.arsc' or e.endswith('.so'):
                    zi = zipfile.ZipInfo(e, info.date_time)
                    zi.compress_type = zipfile.ZIP_STORED
                    zi.external_attr = info.external_attr
                    out.writestr(zi, data)
                else:
                    out.writestr(e, data, zipfile.ZIP_DEFLATED)
            for e in libnames:
                zi = zipfile.ZipInfo(e)
                zi.compress_type = zipfile.ZIP_STORED
                out.writestr(zi, zl.read(e))
        bt = sorted(glob.glob(os.environ.get('ANDROID_HOME', '') + '/build-tools/*'))[-1]
        run(bt + '/zipalign', '-f', '4', merged, '/tmp/merged-aligned.apk')
        ks = '/tmp/debug.keystore'
        if not os.path.exists(ks):
            run('keytool', '-genkeypair', '-v', '-keystore', ks, '-storepass', 'android', '-keypass', 'android', '-alias', 'androiddebugkey', '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000', '-dname', 'CN=Android Debug,O=Android,C=US')
        run(bt + '/apksigner', 'sign', '--ks', ks, '--ks-pass', 'pass:android', '--key-pass', 'pass:android', '--out', '/tmp/merged.apk', '/tmp/merged-aligned.apk')
        if os.path.exists('/tmp/merged.apk'):
            version_of('/tmp/merged.apk')
            return try_install(['install', '-r', '/tmp/merged.apk'], 'merged-' + abi)
    except Exception as e:
        print('MERGE_FAIL', abi, e, flush=True)
    return False
def main():
    got = collect()
    apks = expand(got)
    bases = []
    libsrcs = []
    for p in apks:
        ents = entries(p)
        libs = sorted(set(e.split('/')[1] for e in ents if e.startswith('lib/') and e.endswith('.so')))
        print('CAND', p, 'libs', libs, flush=True)
        if libs:
            libsrcs.append((p, libs))
        if 'classes.dex' in ents or any(e.startswith('classes') and e.endswith('.dex') for e in ents):
            bases.append(p)
    if not bases:
        print('NO_BASE', flush=True); return 1
    base = max(bases, key=version_of)
    print('BASE', base, flush=True)
    for abi in ['arm64-v8a', 'x86_64', 'armeabi-v7a', 'x86']:
        cands = sorted([p for p, libs in libsrcs if abi in libs], key=version_of, reverse=True)
        for libsrc in cands:
            print('LIBSRC', libsrc, 'abi', abi, flush=True)
            if merge_install(base, libsrc, abi):
                return 0
    if libsrcs:
        libsrc = max([p for p, libs in libsrcs], key=version_of)
        if try_install(['install', '-r', libsrc], 'libsrc'):
            return 0
    if try_install(['install', '-r', base], 'base'):
        return 0
    print('ALL_INSTALL_FAIL', flush=True)
    return 1
if __name__ == '__main__':
    raise SystemExit(main())
