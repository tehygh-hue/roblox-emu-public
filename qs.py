# Quick Sign-in code channel: reads the emulator screen locally (UI dump,
# QR decode via zbarimg, OCR fallback), encrypts with the browser-side RSA
# public key in qs_pub.txt (OAEP/SHA-256) and posts only ciphertext to the
# control issue. Plaintext and screenshots never leave the runner.
# cmd: qscode -> QSENC tokens. cmd: qsui -> QSUI lines. cmd: qsqr -> QSQR.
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
    for page in range(1, 3):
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
    run('gh', 'api', f'repos/{REPO}/issues/{ISSUE}/comments', '-f', f'body={body}', timeout=30)

def enc(text):
    p = subprocess.run(['openssl', 'pkeyutl', '-encrypt', '-pubin', '-inkey', 'qs_pub.txt',
                        '-pkeyopt', 'rsa_padding_mode:oaep', '-pkeyopt', 'rsa_oaep_md:sha256',
                        '-pkeyopt', 'rsa_mgf1_md:sha256'],
                       input=text.encode(), capture_output=True, timeout=20)
    return base64.b64encode(p.stdout).decode()

def post_lines(tag, lines):
    chunks = []
    for ln in lines:
        b = ln.encode()
        for i in range(0, max(len(b), 1), 150):
            chunks.append(b[i:i + 150].decode('utf-8', 'ignore'))
    toks = [enc(c) for c in chunks[:90]]
    post('%s n=%d %s' % (tag, len(toks), ' '.join(toks)))

def ui_dump():
    run('adb', 'shell', 'uiautomator', 'dump', '/sdcard/ui.xml', timeout=20)
    r = run('adb', 'exec-out', 'cat', '/sdcard/ui.xml', timeout=20)
    return r.stdout or ''

def screencap():
    run('adb', 'shell', 'screencap', '-p', '/sdcard/qs.png', timeout=20)
    run('adb', 'pull', '/sdcard/qs.png', '/tmp/qs.png', timeout=20)

def cleanup():
    for f in ('/tmp/qs.png', '/tmp/qs2.png', '/tmp/qs3.png'):
        try:
            os.remove(f)
        except Exception:
            pass

def ocr_lines():
    screencap()
    r = run('tesseract', '/tmp/qs.png', 'stdout', '--psm', '6', timeout=60)
    cleanup()
    return [ln.strip() for ln in (r.stdout or '').splitlines() if ln.strip()]

def candidates():
    found = {}
    def add(tok, h):
        tok = tok.upper()
        if 4 <= len(tok) <= 8 and tok not in STOP and tok not in found:
            found[tok] = h
    xml = ui_dump()
    for m in re.finditer(r'(?:text|content-desc)="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml):
        h = int(m.group(5)) - int(m.group(3))
        for tok in re.findall(r'[A-Za-z0-9]+', m.group(1)):
            add(tok, h)
        compact = re.sub(r'[^A-Za-z0-9]', '', m.group(1))
        if len(compact) == 6:
            add(compact, h + 1000)
    for ln in ocr_lines():
        for tok in re.findall(r'[A-Za-z0-9]+', ln):
            add(tok, 0)
    toks = sorted(found, key=lambda t: (0 if len(t) == 6 else 1, -found[t]))
    return toks[:12]

def handle():
    open('/tmp/noshot', 'w').close()
    toks = [enc(t) for t in candidates()]
    post('QSENC n=%d %s' % (len(toks), ' '.join(toks)))

def handle_ui():
    open('/tmp/noshot', 'w').close()
    nodes = []
    xml = ui_dump()
    for m in re.finditer(r'(?:text|content-desc)="([^"]+)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml):
        t = m.group(1).strip()
        if t:
            nodes.append((int(m.group(3)), 'UI y=%s h=%d | %s' % (m.group(3), int(m.group(5)) - int(m.group(3)), t)))
    nodes.sort()
    lines = []
    seen = set()
    for _, ln in nodes:
        if ln not in seen:
            seen.add(ln)
            lines.append(ln)
    for ln in ocr_lines():
        lines.append('OCR | ' + ln)
    post_lines('QSUI', lines)

def handle_qr():
    open('/tmp/noshot', 'w').close()
    screencap()
    lines = []
    variants = ['/tmp/qs.png']
    run('convert', '/tmp/qs.png', '-resize', '200%', '/tmp/qs2.png', timeout=60)
    run('convert', '/tmp/qs.png', '-crop', '720x720+0+180', '+repage', '-resize', '200%', '/tmp/qs3.png', timeout=60)
    variants += ['/tmp/qs2.png', '/tmp/qs3.png']
    for v in variants:
        r = run('zbarimg', '-q', '--raw', v, timeout=60)
        for ln in (r.stdout or '').splitlines():
            if ln.strip():
                lines.append('QR %s | %s' % (v, ln.strip()))
    for psm in ('6', '11', '4'):
        r = run('tesseract', '/tmp/qs.png', 'stdout', '--psm', psm, timeout=60)
        for ln in (r.stdout or '').splitlines():
            if ln.strip():
                lines.append('OCR psm%s | %s' % (psm, ln.strip()))
    r = run('tesseract', '/tmp/qs2.png', 'stdout', '--psm', '6', timeout=60)
    for ln in (r.stdout or '').splitlines():
        if ln.strip():
            lines.append('OCR big | ' + ln.strip())
    cleanup()
    if not lines:
        lines = ['QR none OCR none']
    post_lines('QSQR', lines)

def main():
    seen = set()
    first = True
    while True:
        try:
            for c in comments():
                cid = c.get('id')
                if cid in seen:
                    continue
                seen.add(cid)
                if first:
                    continue
                if (c.get('user') or {}).get('login') != OWNER:
                    continue
                body = (c.get('body') or '').strip()
                if body.startswith('cmd: qsqr'):
                    handle_qr()
                elif body.startswith('cmd: qsui'):
                    handle_ui()
                elif body.startswith('cmd: qscode'):
                    handle()
        except Exception:
            pass
        first = False
        time.sleep(15)

if __name__ == '__main__':
    main()
