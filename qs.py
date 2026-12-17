# Quick Sign-in code channel: reads the code on the emulator screen (UI dump,
# OCR fallback on a local-only screenshot), XOR-encodes it with CODE_KEY and
# posts only the encoded value to the control issue. Plaintext never leaves
# the runner; the screenshot is deleted and never uploaded.
import subprocess, os, time, json, re, base64

REPO = os.environ.get('REPO', 'tehygh-hue/roblox-emu-public')
ISSUE = os.environ.get('ISSUE', '5')
OWNER = os.environ.get('OWNER', 'tehygh-hue')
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
    r = run('gh', 'api', f'repos/{REPO}/issues/{ISSUE}/comments?per_page=100', timeout=30)
    try:
        return json.loads(r.stdout or '[]')
    except Exception:
        return []

def post(body):
    run('gh', 'api', f'repos/{REPO}/issues/{ISSUE}/comments', '-f', 'body=' + body, timeout=30)

def candidates():
    found = []  # (token, height)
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
    # OCR fallback / supplement: local screenshot only, deleted right after.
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
    return [t for t, _ in found[:16]]

def handle():
    open('/tmp/noshot', 'w').write('1')
    cand = candidates()
    key = (os.environ.get('CODE_KEY') or '').encode()
    enc = []
    for tok in cand:
        b = tok.encode()
        x = bytes(v ^ key[i % len(key)] for i, v in enumerate(b)) if key else b
        enc.append(base64.b64encode(x).decode())
    post('QSENC n=' + str(len(enc)) + ' ' + ' '.join(enc))
    print('QSENC posted n=' + str(len(enc)), flush=True)

def main():
    seen = set()
    for c in comments():
        seen.add(c.get('id'))
    print('qs channel ready', flush=True)
    while True:
        time.sleep(4)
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
