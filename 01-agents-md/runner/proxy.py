"""Allowlist egress proxy for sealed agent containers.

Agent containers sit on an internal Docker network with no route out. This proxy is the only container on both
that network and a normal one. It accepts HTTPS CONNECT to hosts in ALLOW (exact names, or *.suffix) on port 443
and refuses everything else, logging one line per request. It never sees plaintext (TLS passes through).
"""
import asyncio, os, sys, time

ALLOW = [h.strip().lower() for h in os.environ.get('ALLOW', '').split(',') if h.strip()]


def allowed(host):
    host = host.lower().rstrip('.')
    for a in ALLOW:
        if a.startswith('*.') and (host.endswith(a[1:]) or host == a[2:]):
            return True
        if host == a:
            return True
    return False


def log(*a):
    print(time.strftime('%Y-%m-%dT%H:%M:%S'), *a, flush=True)


async def pipe(r, w):
    try:
        while True:
            b = await r.read(65536)
            if not b:
                break
            w.write(b); await w.drain()
    except Exception:
        pass
    finally:
        try:
            w.close()
        except Exception:
            pass


async def handle(r, w):
    peer = w.get_extra_info('peername')
    try:
        head = await asyncio.wait_for(r.readuntil(b'\r\n\r\n'), 30)
    except Exception:
        w.close(); return
    line = head.split(b'\r\n', 1)[0].decode('latin-1')
    parts = line.split()
    if len(parts) < 2 or parts[0].upper() != 'CONNECT':
        log('DENY', peer[0], line[:120]); w.write(b'HTTP/1.1 403 Forbidden\r\n\r\n'); await w.drain(); w.close(); return
    host, _, port = parts[1].rpartition(':')
    if port != '443' or not allowed(host):
        log('DENY', peer[0], parts[1]); w.write(b'HTTP/1.1 403 Forbidden\r\n\r\n'); await w.drain(); w.close(); return
    try:
        ur, uw = await asyncio.wait_for(asyncio.open_connection(host, 443), 20)
    except Exception as e:
        log('FAIL', peer[0], parts[1], repr(e)[:80]); w.write(b'HTTP/1.1 502 Bad Gateway\r\n\r\n'); await w.drain(); w.close(); return
    log('ALLOW', peer[0], parts[1])
    w.write(b'HTTP/1.1 200 Connection established\r\n\r\n'); await w.drain()
    await asyncio.gather(pipe(r, uw), pipe(ur, w))


async def main():
    log('allow', ALLOW)
    srv = await asyncio.start_server(handle, '0.0.0.0', 3128)
    async with srv:
        await srv.serve_forever()

asyncio.run(main())
