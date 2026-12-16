#!/usr/bin/env python3
import subprocess, os, time, json, sys, re, random, math
REPO = os.environ.get('GITHUB_REPOSITORY', 'tehygh-hue/roblox-emu-public')
OWNER = REPO.split('/')[0]
ISSUE = os.environ.get('ISSUE', '1')
MINUTES = int(os.environ.get('MINUTES', '110'))
START = time.time()

def run(*a, timeout=60):
    try:
        return subprocess.run(a, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        print('TIMEOUT', a[:3], timeout, flush=True)
        return subprocess.CompletedProcess(a, 124, e.stdout or '', 'timeout')
    except Exception as e:
        print('RUN_FAIL', a[:3], e, flush=True)
        return subprocess.CompletedProcess(a, 1, '', str(e))

def comment(msg):
    for i in range(2):
        r = run('gh', 'issue', 'comment', ISSUE, '-R', REPO, '-b', msg, timeout=15)
        if r.returncode == 0:
            return True
        print('COMMENT_FAIL', i, r.returncode, (r.stderr or '')[-300:], flush=True)
        time.sleep(2)
    return False

def shot_upload(label):
    name = 'shot-' + label + '-' + time.strftime('%H%M%S') + '-' + str(int(time.time() * 1000) % 100000) + '.png'
    p = '/tmp/' + name
    ok = False
    for i in range(2):
        try:
            with open(p, 'wb') as f:
                subprocess.run(['adb', 'exec-out', 'screencap', '-p'], stdout=f, timeout=20)
        except Exception as e:
            print('SCREENCAP_FAIL', i, e, flush=True)
        if os.path.exists(p) and os.path.getsize(p) > 0:
            ok = True
            break
        time.sleep(1)
    if not ok:
        print('SHOT_EMPTY', name, flush=True)
        return name, ''
    r = run('gh', 'release', 'upload', 'evidence', p, '-R', REPO, '--clobber', timeout=20)
    print('SHOT', name, os.path.getsize(p), r.returncode, (r.stderr or '')[-200:], flush=True)
    if r.returncode != 0:
        return name, ''
    return name, 'https://github.com/' + REPO + '/releases/download/evidence/' + name

def comments():
    out = []
    for page in range(3, 51):
        r = run('gh', 'api', 'repos/' + REPO + '/issues/' + ISSUE + '/comments?per_page=100&page=' + str(page), timeout=15)
        try:
            batch = json.loads(r.stdout)
        except Exception:
            print('API_FAIL', page, r.returncode, (r.stderr or '')[-300:], flush=True)
            break
        if not isinstance(batch, list) or not batch:
            break
        out.extend(batch)
        if len(batch) < 100:
            break
    return out

def ui_nodes():
    run('adb', 'shell', 'uiautomator', 'dump', '/sdcard/ui.xml', timeout=60)
    r = run('adb', 'shell', 'cat', '/sdcard/ui.xml', timeout=30)
    nodes = []
    for m in re.finditer(r'text="([^"]*)"[^>]*?content-desc="([^"]*)"[^>]*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', r.stdout or ''):
        label = m.group(1) or m.group(2)
        if label:
            nodes.append((label, int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6))))
    return nodes

def evhold(x, y, secs):     out = run('adb', 'shell', 'getevent', '-pl', timeout=30).stdout or ''     dev, mx, my, cur = None, 720, 1280, None     for line in out.splitlines():         m = re.search(r'add device \d+: (/dev/input/event\d+)', line)         if m: cur = m.group(1)         if 'ABS_MT_POSITION_X' in line:             dev = cur             mm = re.search(r'max (\d+)', line)             if mm: mx = int(mm.group(1))         if 'ABS_MT_POSITION_Y' in line and cur == dev:             mm = re.search(r'max (\d+)', line)             if mm: my = int(mm.group(1))     if not dev: return 'evhold nodev'     bx, by = x * mx // 720, y * my // 1280     sx, sy = max(1, mx // 360), max(1, my // 640)     lines = []     def ev(t, c, v): lines.append('sendevent %s %d %d %d' % (dev, t, c, v))     ev(3, 47, 0); ev(3, 57, 0); ev(3, 53, bx); ev(3, 54, by); ev(3, 58, 45); ev(3, 48, 7); ev(1, 330, 1); ev(0, 0, 0)     t0, px, py = 0.0, bx, by     while t0 < secs:         dt = random.uniform(0.025, 0.075); t0 += dt         px = max(bx - 3 * sx, min(bx + 3 * sx, px + random.randint(-sx, sx)))         py = max(by - 3 * sy, min(by + 3 * sy, py + random.randint(-sy, sy)))         pr = int(55 + 18 * math.sin(t0 * 0.7) + random.randint(-6, 6))         mj = int(9 + 3 * math.sin(t0 * 0.5 + 1) + random.randint(-1, 1))         lines.append('sleep %.3f' % dt)         ev(3, 53, px); ev(3, 54, py); ev(3, 58, pr); ev(3, 48, mj); ev(0, 0, 0)     ev(3, 57, -1); ev(1, 330, 0); ev(0, 0, 0)     open('/tmp/ev.sh', 'w').write('
'.join(lines) + '
')     run('adb', 'push', '/tmp/ev.sh', '/data/local/tmp/ev.sh', timeout=30)     r = run('adb', 'shell', 'sh', '/data/local/tmp/ev.sh', timeout=secs + 60)     time.sleep(3)     return 'evhold %s %dx%d rc=%d' % (dev, mx, my, r.returncode)  def execute(cmd):
    if cmd.startswith('seq '):
        results = []
        for sub in cmd[4:].split(';'):
            sub = sub.strip()
            if sub:
                results.append(execute(sub))
        return 'seq ' + ','.join(results)
    parts = cmd.split()
    if not parts:
        return 'empty'
    c = parts[0]
    if c == 'info':
        a = run('adb', 'shell', 'wm', 'size', timeout=30).stdout.strip()
        b = run('adb', 'shell', 'wm', 'density', timeout=30).stdout.strip()
        d = run('adb', 'shell', 'dumpsys', 'window', 'windows', timeout=30).stdout
        focus = [x.strip() for x in d.splitlines() if 'mCurrentFocus' in x or 'mFocusedApp' in x]
        return (a + ' ' + b + ' ' + ' | '.join(focus))[:400]
    if c == 'ui':
        nodes = ui_nodes()
        return 'ui ' + ' ; '.join(n[0] + '@' + str((n[1] + n[3]) // 2) + ',' + str((n[2] + n[4]) // 2) for n in nodes[:40])[:1500]
    if c == 'taptext' and len(parts) > 1:
        want = ' '.join(parts[1:]).lower()
        for n in ui_nodes():
            if want in n[0].lower():
                x, y = (n[1] + n[3]) // 2, (n[2] + n[4]) // 2
                run('adb', 'shell', 'input', 'tap', str(x), str(y), timeout=30); time.sleep(2)
                return 'tapped ' + n[0] + ' ' + str(x) + ',' + str(y)
        return 'taptext_not_found ' + want
    if c == 'geo':
        return 'geo ' + run('curl', '-s', '--max-time', '10', 'https://ipinfo.io/json').stdout.replace(chr(10), ' ')[:300]
    if c == 'text' and len(parts) > 1:
        txt = ' '.join(parts[1:]).replace(' ', '%s')
        run('adb', 'shell', 'input', 'text', txt, timeout=30); time.sleep(1); return 'typed'
    if c == 'tap' and len(parts) == 3:
        run('adb', 'shell', 'input', 'tap', parts[1], parts[2], timeout=30); time.sleep(2); return 'tapped'
    if c in ('swipe', 'hold') and len(parts) == 6:
        run('adb', 'shell', 'input', 'draganddrop' if c == 'hold' else 'swipe', parts[1], parts[2], parts[3], parts[4], parts[5], timeout=int(parts[5])//1000+60); time.sleep(2); return 'swiped'
    if c == 'key' and len(parts) == 2:
        run('adb', 'shell', 'input', 'keyevent', parts[1], timeout=30); time.sleep(1); return 'key'
    if c == 'wait' and len(parts) == 2:
        time.sleep(min(int(parts[1]), 300)); return 'waited'
    if c == 'shot':
        return 'shot'
    if c == 'launch':
        run('adb', 'shell', 'monkey', '-p', 'com.roblox.client', '-c', 'android.intent.category.LAUNCHER', '1', timeout=60); time.sleep(15); return 'launched'
    if c == 'deeplink' and len(parts) == 2 and parts[1].isdigit():
        run('adb', 'shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-d', 'roblox://placeId=' + parts[1], timeout=60); time.sleep(5); return 'deeplinked'
    if c == 'vpn':
        try:
            r = subprocess.run([sys.executable, 'vpn.py'], capture_output=True, text=True, timeout=900)
        except subprocess.TimeoutExpired:
            return 'vpn timeout'
        print(r.stdout[-2000:], r.stderr[-500:], flush=True)
        tail = ' | '.join(r.stdout.strip().splitlines()[-3:])
        return 'vpn rc=' + str(r.returncode) + ' ' + tail[:300]
    if c == 'killvpn':
        run('sudo', 'pkill', 'openvpn', timeout=30); time.sleep(3); return 'vpn killed'
    if c == 'playtest':
        tag = parts[1] if len(parts) > 1 else 'recheck4'
        games = parts[2] if len(parts) > 2 else ''
        try:
            r = subprocess.run([sys.executable, 'playtest.py', tag, games], capture_output=True, text=True, timeout=3600)
        except subprocess.TimeoutExpired:
            return 'playtest timeout'
        print(r.stdout[-3000:], r.stderr[-1000:], flush=True)
        return 'playtest rc=' + str(r.returncode)
    if c == 'evhold' and len(parts) == 4:        return evhold(int(parts[1]), int(parts[2]), int(parts[3]))    if c == 'update':        run('git', 'pull', timeout=60); os.execv(sys.executable, [sys.executable, 'ctl.py'])    if c == 'quit':
        return 'quit'
    return 'unknown'

def ack(cmd, res):
    if cmd == 'noshot on':
        open('/tmp/noshot', 'w').close()
    if cmd == 'noshot off' and os.path.exists('/tmp/noshot'):
        os.remove('/tmp/noshot')
    if cmd.startswith('noshot') or cmd.startswith('text') or os.path.exists('/tmp/noshot'):
        comment('ack text -> ' + res + ' [redacted, no shot]'); return
    name, url = shot_upload('after')
    if url:
        comment('ack ' + cmd + ' -> ' + res + ' ' + name + ' ' + url + '\n\n![shot](' + url + ')')
    else:
        comment('ack ' + cmd + ' -> ' + res + ' ' + name + ' upload_failed')

def ntfy_poll(seen_n):
    topic = os.environ.get('NTFY_TOPIC', '')
    if not topic:
        return False
    out = run('curl', '-s', '--max-time', '5', 'https://ntfy.sh/' + topic + '/json?poll=1&since=10m', timeout=10).stdout
    for line in out.splitlines():
        try:
            m = json.loads(line)
        except Exception:
            continue
        if m.get('event') != 'message' or m.get('id') in seen_n:
            continue
        seen_n.add(m.get('id'))
        if m.get('time', 0) < START - 30:
            continue
        body = (m.get('message') or '').strip()
        if not body.startswith('cmd:'):
            continue
        cmd = body[4:].strip()
        ack(cmd, execute(cmd))
        if cmd == 'quit':
            return True
    return False

def main():
    seen = set(x['id'] for x in comments()); seen_n = set()
    name, url = shot_upload('ready')
    if url:
        comment('emu ready ' + name + ' ' + url + '\n\n![ready](' + url + ')')
    else:
        comment('emu ready ' + name + ' upload_failed')
    start = time.time()
    while time.time() - start < MINUTES * 60:
        time.sleep(2)
        if ntfy_poll(seen_n):
            return
        for x in comments():
            if x['id'] in seen:
                continue
            seen.add(x['id'])
            if x.get('user', {}).get('login') != OWNER:
                continue
            body = (x.get('body') or '').strip()
            if not body.startswith('cmd:'):
                continue
            cmd = body[4:].strip()
            print('CMD', cmd, flush=True)
            if cmd.split()[:1] in (['playtest'], ['vpn']):
                comment('ack ' + cmd + ' -> started')
            try:
                res = execute(cmd)
            except Exception as e:
                res = 'error ' + str(e)
            ack(cmd, res)
            if res == 'quit':
                return

if __name__ == '__main__':
    main()
