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
def aptoide():
    r = run('curl', '-s', '--max-time', '30', 'https://ws75.aptoide.com/api/7/apps/search/query=roblox/limit=10')
    try:
        data = json.loads(r.stdout)['datalist']['list']
    except Exception:
        return []
    return [app['file']['path'] for app in data if app.get('package') == 'com.roblox.client' and app.get('file', {}).get('path')]
def collect(p, name, bases, libsrc):
    names = entries(p)
    print(name, 'entries', len(names), 'libs', [n for n in names if n.startswith('lib/')][:4], flush=True)
    if 'AndroidManifest.xml' in names:
        bases.append((version_of(p), p))
        if any(n.startswith('lib/') and n.endswith('.so') for n in names):
            libsrc.append(p)
    else:
        dest = '/tmp/x-' + name
        os.makedirs(dest, exist_ok=True)
        with zipfile.ZipFile(p) as z:
            z.extractall(dest)
        for a in glob.glob(dest + '/**/*.apk', recursive=True):
            print(name, 'inner', a, flush=True)
            if 'config.' not in os.path.basename(a):
                bases.append((version_of(a), a))
            if any(n.startswith('lib/') and n.endswith('.so') for n in entries(a)):
                libsrc.append(a)
def main():
    bases = []; libsrc = []
    urls = [
        ('https://d.apkpure.com/b/XAPK/com.roblox.client?version=latest', 'latest.xapk'),
        ('https://d.apkpure.com/b/APK/com.roblox.client?version=latest', 'latest.apk'),
    ]
    for i, u in enumerate(aptoide()):
        urls.append((u, 'aptoide%d.apk' % i))
    for url, name in urls:
        p = dl(url, name)
        if p:
            collect(p, name, bases, libsrc)
    bases.sort(reverse=True)
    print('bases', bases, 'libsrc', libsrc, flush=True)
    if bases and libsrc:
        base = bases[0][1]
        # prefer arm64 libs (translation works), then x86_64
        libpath = None
        for cand in libsrc:
            if any(n.startswith('lib/arm64-v8a/') for n in entries(cand)):
                libpath = cand; break
        if not libpath:
            libpath = libsrc[0]
        src = zipfile.ZipFile(base); libzip = zipfile.ZipFile(libpath)
        libnames = [n for n in libzip.namelist() if n.startswith('lib/') and n.endswith('.so')]
        print('MERGE', base, libpath, libnames, flush=True)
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
        version_of('/tmp/merged.apk')
        if try_install(['install', '-r', '/tmp/merged.apk'], 'merged'):
            return 0
    for ver, base in bases:
        if try_install(['install', '-r', base], 'base ' + base):
            return 0
    print('APK_INSTALL_FAILED', flush=True); return 1
if __name__ == '__main__':
    sys.exit(main())
