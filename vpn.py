#!/usr/bin/env python3
import subprocess, time, base64, csv, io, json, socket, os
def run(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, **k)
def route_exception():
    r = run('ip', 'route', 'show', 'default')
    print('default route', r.stdout.strip(), flush=True)
    parts = r.stdout.split()
    if 'via' not in parts:
        return
    gw = parts[parts.index('via') + 1]
    dev = parts[parts.index('dev') + 1] if 'dev' in parts else 'eth0'
    for host in ['api.github.com', 'github.com', 'uploads.github.com', 'objects.githubusercontent.com', 'release-assets.githubusercontent.com']:
        try:
            ips = set(x[4][0] for x in socket.getaddrinfo(host, 443, socket.AF_INET))
        except Exception as e:
            print('dns fail', host, e, flush=True); continue
        for ip in ips:
            run('sudo', 'ip', 'route', 'add', ip, 'via', gw, 'dev', dev)
            print('route exception', host, ip, flush=True)
def geo():
    r = run('curl', '-s', '--max-time', '8', 'http://ip-api.com/json')
    try:
        d = json.loads(r.stdout)
        return d.get('countryCode', ''), d.get('city', '') + '/' + d.get('regionName', ''), d.get('query', '')
    except Exception:
        return '', '', r.stdout[:100]
def main():
    route_exception()
    print('geo before', geo(), flush=True)
    r = run('curl', '-s', '--max-time', '30', 'https://www.vpngate.net/api/iphone/')
    rows = []
    for line in r.stdout.splitlines():
        if line.startswith('#') or line.startswith('*') or ',' not in line:
            continue
        try:
            row = next(csv.reader(io.StringIO(line)))
        except Exception:
            continue
        if len(row) >= 15 and row[6] == 'KR':
            rows.append(row)
    print('KR servers', len(rows), flush=True)
    fallback = None
    for i, row in enumerate(rows[:25]):
        cfg = base64.b64decode(row[14]).decode('utf-8', 'ignore')
        cfg = cfg.replace('auth-user-pass', 'auth-user-pass /tmp/vpn-auth.txt')
        cfg += '\nscript-security 2\nup /etc/openvpn/update-resolv-conf\ndown /etc/openvpn/update-resolv-conf\n'
        with open('/tmp/vpn.ovpn', 'w') as f:
            f.write(cfg)
        with open('/tmp/vpn-auth.txt', 'w') as f:
            f.write('vpn\nvpn\n')
        run('sudo', 'pkill', 'openvpn')
        time.sleep(2)
        subprocess.Popen(['sudo', 'openvpn', '--config', '/tmp/vpn.ovpn', '--daemon', '--log', '/tmp/openvpn.log'])
        time.sleep(16)
        cc, city, ip = geo()
        print('try', i, row[0], cc, city, ip, flush=True)
        if cc == 'KR' and 'Seoul' in city:
            print('SEOUL-OK', ip, flush=True)
            return 0
        if cc == 'KR' and fallback is None:
            fallback = (row, cfg)
    if fallback:
        row, cfg = fallback
        with open('/tmp/vpn.ovpn', 'w') as f:
            f.write(cfg)
        run('sudo', 'pkill', 'openvpn')
        time.sleep(2)
        subprocess.Popen(['sudo', 'openvpn', '--config', '/tmp/vpn.ovpn', '--daemon', '--log', '/tmp/openvpn.log'])
        time.sleep(16)
        print('KR-FALLBACK', geo(), flush=True)
        return 0
    print('VPN-FAIL', geo(), flush=True)
    return 1
if __name__ == '__main__':
    raise SystemExit(main())
