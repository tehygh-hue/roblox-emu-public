#!/usr/bin/env python3
import subprocess, os, zipfile, glob, sys, json, re
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'
def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    print(' '.join(a), '->', r.returncode, (r.stdout + r.stderr)[-600:], flush=True)
    return r
def dl(url, name, referer=None):
    p = '/tmp/' + name
    args = ['curl', '-fsSL', '-A', UA, '-o', p]
    if referer:
        args += ['-e', referer]
    args.append(url)
    r = run(*args)
    if r.returncode != 0 or not os.path.exists(p) or os.path.getsize(p) < 1000000:
        print('DL_FAIL', name, flush=True); return None
    print('DL_OK', name, os.path.getsize(p), flush=True); return p
def entries(p):
    try:
        return zipfile.ZipFile(p).namelist()
    except Exception:
        return []
def installed():
    r = subprocess.run(['adb', 'shell', 'pm', 'list', 'packages'], capture_output=True, text=True)
    return 'com.roblox.client' in r.stdout
def version_of(p):
    bt = sorted(glob.glob(os.environ.get('ANDROID_HOME', '') + '/build-tools/*'))
    if not bt:
        return ''
    r = subprocess.run([bt[-1] + '/aapt', 'dump', 'badging', p], capture_output=True, text=True)
    m = re.search(r"versionName='([^']+)'", r.stdout)
    v = m.group(1) if m else ''
    print('VERSION', p, v, flush=True)
    return v
def try_install(args, label):
    run('adb', 'uninstall', 'com.roblox.client')
    print('INSTALL_TRY', label, flush=True)
    run('adb', *args)
    ok = installed(); print('INSTALL_RESULT', label, ok, flush=True); return ok
def apkcombo_urls():
    out = []
    for page in ['https://apkcombo.com/roblox/com.roblox.client/download/apk', 'https://apkcombo.com/roblox/com.roblox.client/']:
        r = run('curl', '-sL', '-A', UA, page)
        html = r.stdout
        print('APKCOMBO_PAGE', page, len(html), flush=True)
        for m in re.findall(r'https://[^"\' ]+\.(?:xapk|apk)(?:\?[^"\' ]*)?', html):
            if m not in out:
                out.append(m)
        for m in re.findall(r'data-href="([^"]+)"', html):
            print('APKCOMBO_DATAHREF', m[:200], flush=True)
    print('APKCOMBO_URLS', out, flush=True)
    return out
def aptoide():
    r = run('curl', '-s', '--max-time', '30', 'https://ws75.aptoide.com/api/7/apps/search/query=roblox/limit=10')
    try:
        data = json.loads(r.stdout)['datalist']['list']
    except Exception:
        return []
    return [app['file']['path'] for app in data if app.get('package') == 'com.roblox.client' and app.get('file', {}).get('path')]
def handle(p, name, bases, libsrc):
    names = entries(p)
    print(name, 'entries', len(names), 'libs', [n for n in names if n.startswith('lib/')][:4], flush=True)
    if 'AndroidManifest.xml' in names:
        version_of(p); bases.append(p)
        if any(n.startswith('lib/') for n in names):
            if any(n.startswith('lib/x86_64/') for n in names):
                libsrc.append(p)
            if try_install(['install', '-r', p], 'direct ' + name):
                return True
    else:
        dest = '/tmp/x-' + name
        os.makedirs(dest, exist_ok=True)
        with zipfile.ZipFile(p) as z:
            z.extractall(dest)
        apks = glob.glob(dest + '/**/*.apk', recursive=True)
        print(name, 'inner', apks, flush=True)
        for a in apks:
            if 'config.' not in os.path.basename(a):
                version_of(a); bases.append(a)
            if any(n.startswith('lib/x86_64/') for n in entries(a)):
                libsrc.append(a)
        if apks and try_install(['install-multiple', '-r'] + apks, 'split-all ' + name):
            return True
    return False
def main():
    bases = []; libsrc = []
    for i, u in enumerate(apkcombo_urls()):
        ext = 'xapk' if '.xapk' in u else 'apk'
        p = dl(u, 'combo%d.%s' % (i, ext), 'https://apkcombo.com/')
        if p and handle(p, 'combo%d' % i, bases, libsrc):
            return 0
    urls = [
        ('https://d.apkpure.com/b/XAPK/com.roblox.client?version=latest', 'latest.xapk'),
        ('https://d.apkpure.com/b/APK/com.roblox.client?version=latest', 'latest.apk'),
    ]
    for i, u in enumerate(aptoide()):
        urls.append((u, 'aptoide%d.apk' % i))
    for url, name in urls:
        p = dl(url, name)
        if p and handle(p, name, bases, libsrc):
            return 0
    print('bases', bases, 'libsrc', libsrc, flush=True)
    if bases and libsrc:
        base = bases[0]; src = zipfile.ZipFile(base); libzip = zipfile.ZipFile(libsrc[0])
        libnames = [n for n in libzip.namelist() if n.startswith('lib/x86_64/') and n.endswith('.so')]
        out = zipfile.ZipFile('/tmp/merged-unsigned.apk', 'w', zipfile.ZIP_DEFLATED)
        for item in src.infolist():
            n = item.filename
            if n.startswith('META-INF/') or n.startswith('lib/'):
                continue
            out.writestr(item, src.read(n))
        for n in libnames:
            out.writestr(n, libzip.read(n), compress_type=zipfile.ZIP_STORED)
        out.close()
        bt = sorted(glob.glob(os.environ.get('ANDROID_HOME', '') + '/build-tools/*'))[-1]
        run(bt + '/zipalign', '-p', '-f', '4', '/tmp/merged-unsigned.apk', '/tmp/merged-aligned.apk')
        run('keytool', '-genkeypair', '-keystore', '/tmp/debug.keystore', '-storepass', 'android', '-keypass', 'android', '-alias', 'androiddebugkey', '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000', '-dname', 'CN=Android Debug,O=Android,C=US')
        run(bt + '/apksigner', 'sign', '--ks', '/tmp/debug.keystore', '--ks-pass', 'pass:android', '--key-pass', 'pass:android', '--out', '/tmp/merged.apk', '/tmp/merged-aligned.apk')
        if try_install(['install', '-r', '/tmp/merged.apk'], 'merged'):
            return 0
    print('APK_INSTALL_FAILED', flush=True); return 1
if __name__ == '__main__':
    sys.exit(main())
