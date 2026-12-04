#!/usr/bin/env python3
"""Minimal stdio JSON-RPC client for `stakecli mcp` (Stake Engine uploads).

    python3 -I stakecli_mcp.py tools                      # list tools
    python3 -I stakecli_mcp.py call <tool> '<json args>'  # one tools/call

Prints the tool result text. Never prints tokens (stakecli keeps auth in the
macOS keyring). Content-Length framed or newline-delimited: both are handled.
"""
import json
import os
import subprocess
import sys

STAKECLI = os.path.expanduser('~/.local/bin/stakecli')


class Client:
    def __init__(self):
        self.p = subprocess.Popen([STAKECLI, 'mcp'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.n = 0
        self.framed = False  # stakecli mcp speaks newline-delimited JSON (Content-Length framing is rejected)

    def _send(self, obj):
        data = json.dumps(obj).encode()
        if self.framed:
            self.p.stdin.write(b'Content-Length: %d\r\n\r\n' % len(data) + data)
        else:
            self.p.stdin.write(data + b'\n')
        self.p.stdin.flush()

    def _recv(self):
        out = self.p.stdout
        first = out.readline()
        if not first:
            err = self.p.stderr.read().decode(errors='replace')
            raise SystemExit('stakecli mcp closed the pipe: ' + err[-800:])
        if first.lower().startswith(b'content-length:'):
            self.framed = True
            length = int(first.split(b':')[1].strip())
            while True:
                line = out.readline()
                if line in (b'\r\n', b'\n', b''):
                    break
            return json.loads(out.read(length))
        self.framed = False
        return json.loads(first)

    def request(self, method, params=None):
        self.n += 1
        self._send({'jsonrpc': '2.0', 'id': self.n, 'method': method, 'params': params or {}})
        while True:
            msg = self._recv()
            if msg.get('id') == self.n:
                if 'error' in msg:
                    raise SystemExit('rpc error: ' + json.dumps(msg['error'])[:800])
                return msg['result']

    def notify(self, method, params=None):
        self._send({'jsonrpc': '2.0', 'method': method, 'params': params or {}})

    def start(self):
        res = self.request('initialize', {
            'protocolVersion': '2024-11-05',
            'capabilities': {},
            'clientInfo': {'name': 'wild-alchemy-qa', 'version': '0.1'},
        })
        self.notify('notifications/initialized')
        return res

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=5)
        except Exception:
            self.p.kill()


def text_of(result):
    parts = []
    for c in result.get('content', []):
        if c.get('type') == 'text':
            parts.append(c['text'])
    if result.get('isError'):
        parts.insert(0, '[tool error]')
    return '\n'.join(parts) if parts else json.dumps(result)[:2000]


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'tools'
    c = Client()
    info = c.start()
    try:
        if cmd == 'tools':
            tools = c.request('tools/list')
            for t in tools.get('tools', []):
                props = list((t.get('inputSchema') or {}).get('properties', {}).keys())
                print(f"- {t['name']}({', '.join(props)}): {(t.get('description') or '').strip().splitlines()[0][:140]}")
        elif cmd == 'call':
            name = sys.argv[2]
            args = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
            res = c.request('tools/call', {'name': name, 'arguments': args})
            print(text_of(res))
        else:
            raise SystemExit('usage: tools | call <tool> <json>')
    finally:
        c.close()


if __name__ == '__main__':
    main()
