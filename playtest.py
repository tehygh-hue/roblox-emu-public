#!/usr/bin/env python3
import subprocess, time, os, sys, glob
VER = sys.argv[1] if len(sys.argv) > 1 else 'recheck4'
ONLY = sys.argv[2].split(',') if len(sys.argv) > 2 else None
REPO = os.environ.get('GITHUB_REPOSITORY', 'tehygh-hue/roblox-emu-public')
REL = 'evidence'
GAMES = [
 ('nest-raider', '90582796678569'),
 ('brew-rush', '73005504369760'),
 ('relic-restore', '87756453111584'),
 ('echo-catch', '137967216569940'),
]
def sh(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, **k)
def adb(*a):
    return sh('adb', *a)
def tap(x, y):
    adb('shell', 'input', 'tap', str(x), str(y))
def swipe(x1, y1, x2, y2, ms=600):
    adb('shell', 'input', 'swipe', str(x1), str(y1), str(x2), str(y2), str(ms))
def shot(path):
    with open(path, 'wb') as f:
        subprocess.run(['adb', 'exec-out', 'screencap', '-p'], stdout=f)
def upload(files):
    files = [f for f in files if os.path.exists(f) and os.path.getsize(f) > 0]
    if not files:
        return
    sh('gh', 'release', 'create', REL, '-R', REPO, '-t', 'evidence', '-n', 'evidence')
    r = sh('gh', 'release', 'upload', REL, *files, '-R', REPO, '--clobber')
    print('upload', [os.path.basename(f) for f in files], r.returncode, r.stderr[-300:], flush=True)
def comment(msg):
    sh('gh', 'issue', 'comment', '1', '-R', REPO, '-b', msg)
def steps(name):
    s = []
    s += [('w', 40), ('p', 'enter'), ('w', 25), ('p', 'enter2')]
    s += [('t', 640, 600), ('w', 3), ('p', 'start'), ('w', 4)]
    s += [('sw', 200, 580, 200, 430, 3500), ('p', 'move'), ('w', 3)]
    s += [('t', 1150, 560), ('w', 2), ('t', 1150, 560), ('w', 2)]
    s += [('sw', 900, 360, 500, 360, 500), ('w', 2), ('p', 'cam')]
    s += [('sw', 200, 580, 200, 430, 3500), ('p', 'move2'), ('w', 3)]
    s += [('t', 1050, 620), ('w', 2), ('t', 950, 620), ('w', 2), ('p', 'act')]
    s += [('sw', 200, 580, 320, 470, 3000), ('p', 'move3'), ('w', 3)]
    s += [('t', 1150, 560), ('w', 2), ('t', 640, 500), ('w', 3), ('p', 'late')]
    s += [('sw', 200, 580, 200, 430, 3500), ('w', 4), ('p', 'end')]
    return s
def play(name, pid):
    print('PLAY', name, pid, flush=True)
    comment('playtest start ' + name + ' ' + VER)
    adb('shell', 'am', 'force-stop', 'com.roblox.client')
    time.sleep(2)
    adb('shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-d', 'roblox://placeId=' + pid)
    rec = subprocess.Popen(['adb', 'shell', 'screenrecord', '--size', '1280x720', '--bit-rate', '2000000', '--time-limit', '175', '/sdcard/rec.mp4'])
    shots = []
    for st in steps(name):
        if st[0] == 'w':
            time.sleep(st[1])
        elif st[0] == 't':
            tap(st[1], st[2])
        elif st[0] == 'sw':
            swipe(st[1], st[2], st[3], st[4], st[5])
        elif st[0] == 'p':
            p = '/tmp/%s-%s-%s.png' % (name, VER, st[1])
            shot(p); shots.append(p)
            print('shot', p, os.path.getsize(p) if os.path.exists(p) else 0, flush=True)
    try:
        rec.wait(timeout=30)
    except Exception:
        rec.kill()
    vid = '/tmp/%s-%s.mp4' % (name, VER)
    adb('pull', '/sdcard/rec.mp4', vid)
    sheet = '/tmp/%s-%s-sheet.jpg' % (name, VER)
    if shots:
        lst = '/tmp/%s-list.txt' % name
        with open(lst, 'w') as f:
            for p in shots:
                f.write("file '%s'\n" % p)
        sh('ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-vf', 'scale=426:240,tile=3x4', '-frames:v', '1', sheet)
    upload(shots + [vid, sheet])
    comment('playtest done ' + name + ' ' + VER + ' video=' + os.path.basename(vid) + ' sheet=' + os.path.basename(sheet))
def main():
    for name, pid in GAMES:
        if ONLY and name not in ONLY:
            continue
        play(name, pid)
    comment('playtest ALL DONE ' + VER)
if __name__ == '__main__':
    main()
