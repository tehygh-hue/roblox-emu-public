#!/usr/bin/env python3
import subprocess, os, zipfile, glob, sys
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'
def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    print(' '.join(a), '->', r.returncode, (r.stdout + r.stderr)[-500:], flush=True)
    return r
def dl(url, name):
    p = '/tmp/' + name
    r = run('curl', '-fsSL', '-A', UA, '-o', p, url)
    if r.returncode != 0 or not os.path.exists(p) or os.path.getsize(p) < 1000000:
        print('DL_FAIL', name, os.path.getsize(p) if os.path.exists(p) else 0, flush=True)
        return None
    print('DL_OK', name, os.path.getsize(p), flush=True)
    return p
def entries(p):
    try:
        return zipfile.ZipFile(p).namelist()
    except Exception as e:
        print('ZIP_FAIL', p, e, flush=True)
        return []
def libs(p):
    return [n for n in entries(p) if n.startswith('lib/') and n.endswith('.so')]
def installed():
    r = subprocess.run(['adb', 'shell', 'pm', 'list', 'packages'], capture_output=True, text=True)
    return 'com.roblox.client' in r.stdout
def try_install(args, label):
    print('INSTALL_TRY', label, args, flush=True)
    r = run('adb', *args)
    ok = installed()
    print('INSTALL_RESULT', label, ok, flush=True)
    return ok
def extract(p, dest):
    os.makedirs(dest, exist_ok=True)
    with zipfile.ZipFile(p) as z:
        z.extractall(dest)
    return glob.glob(dest + '/**/*.apk', recursive=True)
def main():
    cands = []
    urls = [
        ('https://d.apkpure.com/b/XAPK/com.roblox.client?version=latest', 'latest.xapk'),
        ('https://d.apkpure.com/b/APK/com.roblox.client?version=latest', 'latest.apk'),
        ('https://d.apkpure.com/b/APK/com.roblox.client?version=2.749.1427', 'old.apk'),
        ('https://d.apkpure.com/b/XAPK/com.roblox.client?version=2.749.1427', 'old.xapk'),
    ]
    for url, name in urls:
        p = dl(url, name)
        if p:
            cands.append(p)
            print(name, 'entries', len(entries(p)), 'libs', libs(p)[:5], flush=True)
    bases = []
    libsrc = []
    for p in cands:
        names = entries(p)
        if 'AndroidManifest.xml' in names:
            bases.append(p)
            if any(n.startswith('lib/x86_64/') for n in names):
                libsrc.append(p)
                if try_install(['install', '-r', p], 'direct ' + p):
                    return 0
        else:
            apks = extract(p, '/tmp/x-' + os.path.basename(p))
            print(p, 'inner apks', apks, flush=True)
            base = [a for a in apks if os.path.basename(a) == 'base.apk']
            x86 = [a for a in apks if 'x86_64' in os.path.basename(a)]
            others = [a for a in apks if a not in base and 'arm' not in os.path.basename(a)]
            for a in apks:
                if any(n.startswith('lib/x86_64/') for n in entries(a)):
                    libsrc.append(a)
            if base:
                bases.append(base[0])
                if x86:
                    if try_install(['install-multiple', '-r'] + base + x86 + [a for a in others if a not in x86], 'split ' + p):
                        return 0
    print('bases', bases, 'libsrc', libsrc, flush=True)
    if bases and libsrc:
        base = bases[0]
        src = zipfile.ZipFile(base)
        libzip = zipfile.ZipFile(libsrc[0])
        libnames = [n for n in libzip.namelist() if n.startswith('lib/x86_64/') and n.endswith('.so')]
        print('merge', base, libnames, flush=True)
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
    print('APK_INSTALL_FAILED', flush=True)
    return 1
if __name__ == '__main__':
    sys.exit(main())
