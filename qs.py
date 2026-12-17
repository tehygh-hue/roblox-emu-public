# Quick Sign-in code channel: reads the code on the emulator screen (UI dump,
# OCR fallback on a local-only screenshot), encrypts it with the browser-side
# RSA public key in qs_pub.txt (OAEP/SHA-256) and posts only ciphertext to
# the control issue. The private key never leaves the browser tab that made
# it (qskey.html). Plaintext never leaves the runner; the screenshot is
# deleted and never uploaded.
import subprocess, os, time, json, re, base64

REPO = os.environ.get('GITHUB_REPOSITORY', 'tehygh-hue/roblox-emu-public')
ISSUE = os.environ.get('ISSUE', '4')
OWNER = REPO.split('/')[0]
STOP = {'ROBLOX','SIGN','LOGIN','QUICK','CODE','ENTER','DEVICE','ACCOUNT',
        'PASSWORD','USERNAME','CONTINUE','CANCEL','VERIFY','EMAIL','PHONE',
        'CREATE','FORGOT','LOADING','PLEASE','WAIT','HOME','SEARCH',
        'PROFILE','SETTINGS','FRIENDS','GAMES','AVATAR','MARKET','OTHER',
        'ANOTHER','USING','WITH','YOUR','THIS','THAT','FROM','INTO'}

def run(*a, timeout=30):
    try:
        return subprocess.run(a, capture_output=True, text=True, timeout=timeout)
    except Exception:
        return subprocess.CompletedProcess(a, 1, '', '')

def comments():
    out = []
    for page in range(1, 2):
        r = run('gh', 'api', f'repos/{REPO}/issues/{ISSUE}/comments?per_page=100&page={page}', timeout=30)
        try:
            batch = json.loads(r.stdout or '[]')
        except Exception:
            break
        if not isinstance(batch, list) or not batch:
            break
        out.extend(batch)
        if len(batch) < 100:
            break
    return out

def post(body):
    run('gh', 'api', f'repos/{REPO}/issues/{ISSUE}/comments', '-f', 'body=' + body, timeout=30)

def candidates():
    found = []
    def add(tok, h):
        if tok and tok not in STOP and all(tok != t for t, _ in found):
            found.append((tok, h))
    run('adb', 'shell', 'uiautomator', 'dump', '/sdcard/ui.xml', timeout=25)
    xml = run('adb', 'shell', 'cat', '/sdcard/ui.xml', timeout=25).stdout or ''
    for attr in ('text', 'content-desc'):
        for m in re.finditer(attr + r'="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml):
            h = int(m.group(5)) - int(m.group(3))
            t = m.group(1).strip().upper()
            for tok in re.findall(r'[A-Z0-9]{4,8}', t):
                add(tok, h)
            compact = re.sub(r'[^A-Z0-9]', '', t)
            if 4 <= len(compact) <= 8:
                add(compact, h)
    try:
        with open('/tmp/qs.png', 'wb') as f:
            subprocess.run(['adb', 'exec-out', 'screencap', '-p'], stdout=f, timeout=25)
        out = run('tesseract', '/tmp/qs.png', 'stdout', '--psm', '6', timeout=40).stdout or ''
        for tok in re.findall(r'[A-Z0-9]{4,8}', out.upper()):
            add(tok, 0)
    except Exception:
        pass
    finally:
        try:
            os.remove('/tmp/qs.png')
        except Exception:
            pass
    found.sort(key=lambda x: (len(x[0]) != 6, -x[1]))
    return [t for t, _ in found[:12]]

def enc(tok):
    p = subprocess.run(['openssl', 'pkeyutl', '-encrypt', '-pubin', '-inkey', 'qs_pub.txt',
                        '-pkeyopt', 'rsa_padding_mode:oaep',
                        '-pkeyopt', 'rsa_oaep_md:sha256',
                        '-pkeyopt', 'rsa_mgf1_md:sha256'],
                       input=tok.encode(), capture_output=True, timeout=20)
    if p.returncode != 0 or not p.stdout:
        return 'ENCERR'
    return base64.b64encode(p.stdout).decode()

def handle():
    open('/tmp/noshot', 'w').write('1')
    cand = candidates()
    ct = [enc(t) for t in cand]
    post('QSENC n=' + str(len(ct)) + ' ' + ' '.join(ct))
    print('QSENC posted n=' + str(len(ct)), flush=True)

def main():
    seen = set(c.get('id') for c in comments())
    print('qs channel ready', flush=True)
    while True:
        time.sleep(15)
        try:
            for c in comments():
                if c.get('id') in seen:
                    continue
                seen.add(c.get('id'))
                body = (c.get('body') or '').strip()
                if (c.get('user') or {}).get('login') != OWNER:
                    continue
                if body.startswith('cmd: qscode'):
                    handle()
        except Exception as e:
            print('QS_FAIL', type(e).__name__, flush=True)

if __name__ == '__main__':
    main()
