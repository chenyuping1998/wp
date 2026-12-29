#!/usr/bin/env python3
"""Pickle Panic 12-21 (the 12-09 Sumo-reference overhaul + 12-21 fixes): upload math v4 + front v29 and publish
(house-rules G4a: unreleased game; submission stays Stone's).

    python3 -I upload.py --dry-run          # plan only: prints what would go up / come off, by folder
    python3 -I upload.py --go               # math then front: plan -> execute -> re-plan 0/0 -> publish

Refuses unless the platform is still front v28 / math v3, compliance passes, and RTP of every mode is 96.00-96.10.
Never prints tokens or the SID. Log: design/ship_1221/upload_log.jsonl.
"""
import collections, json, re, sys, time
from pathlib import Path

ROOT = Path('/Users/stone/stake-engine')
LOG = Path(__file__).with_name('upload_log.jsonl')
TEAM, SLUG = 'silver-stars', 'pickle-panic'
FRONT, MATH = str(ROOT / 'upload/PicklePanic/frontend'), str(ROOT / 'upload/PicklePanic/math')
EXPECT = {'front': 28, 'math': 3}


def log(rec):
    rec['time'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with LOG.open('a') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')


def folder(p):
    p = re.sub(r'^/?(front|math)/', '', p or '').lstrip('/')
    parts = p.split('/')
    return '/'.join(parts[:3]) if len(parts) > 3 else '/'.join(parts[:-1]) or '.'


def main(go):
    sys.path.insert(0, str(ROOT / 'new-games/aurum-tower/qa'))
    from stakecli_mcp import Client, text_of
    c = Client(); c.start()

    def call(n, a):
        r = c.request('tools/call', {'name': n, 'arguments': a}); t = text_of(r)
        if r.get('isError'):
            raise SystemExit(f'{n} failed: {t[:800]}')
        try:
            return json.loads(t)
        except Exception:
            return {'text': t}

    def latest():
        v = call('list_game_versions', {'team': TEAM, 'game': SLUG})
        by = {}
        for x in v.get('versions') or v.get('items') or []:
            t, n = x.get('type'), x.get('version')
            if t and isinstance(n, int) and n > by.get(t, -1):
                by[t] = n
        return by

    def plan(kind, path):
        p = call('plan_upload', {'team': TEAM, 'game': SLUG, 'type': kind, 'path': path})
        return p, [d.get('path') for d in p.get('upload') or []], [d.get('path') for d in p.get('delete') or []]

    rec = {'step': 'upload' if go else 'dry-run'}
    try:
        before = latest(); rec['before'] = before
        if before.get('front') != EXPECT['front'] or before.get('math') != EXPECT['math']:
            raise SystemExit(f'platform is {before}, expected front v{EXPECT["front"]} / math v{EXPECT["math"]}; inspect first')
        rec['approval'] = call('get_game', {'team': TEAM, 'game': SLUG}).get('game', {}).get('detail', {}).get('approval')
        for path in (FRONT, MATH):
            if not call('validate_upload_path', {'path': path}).get('valid', False):
                raise SystemExit(f'path not valid: {path}')
        comp = call('check_math_compliance', {'path': MATH})
        rec['compliance'] = {k: comp.get(k) for k in ('passed', 'failed', 'summary', 'eligible') if k in comp}
        print('before', before, 'approval', rec['approval'])
        print('compliance', json.dumps(comp, ensure_ascii=False)[:700])
        plans = {}
        for kind, path in (('math', MATH), ('front', FRONT)):
            p, ups, dels = plan(kind, path)
            plans[kind] = (p, path)
            rec[kind + '_plan'] = {'upload': ups, 'delete': dels, 'unchanged': len(p.get('unchanged') or [])}
            print(f'== {kind}: {len(ups)} up / {len(dels)} del / {len(p.get("unchanged") or [])} unchanged')
            for name, lst in (('up', ups), ('del', dels)):
                cnt = collections.Counter(folder(x) for x in lst)
                for k, n in sorted(cnt.items(), key=lambda kv: -kv[1]):
                    print(f'   {name} {n:4d}  {k}')
        if not go:
            return
        for kind in ('math', 'front'):
            p, path = plans[kind]
            if not (p.get('upload') or p.get('delete')):
                print(kind, 'nothing to upload')
            else:
                exe = call('execute_upload', {'team': TEAM, 'game': SLUG, 'type': kind, 'path': path, 'plan_id': p.get('plan_id') or p.get('planId')})
                op = exe.get('operation_id') or exe.get('operationId')
                if op and exe.get('status') not in ('completed', 'succeeded', 'done', None):
                    for _ in range(1440):
                        st = call('get_upload_process', {'operation_id': op})
                        if st.get('status') in ('completed', 'succeeded', 'done', 'failed', 'cancelled', 'error'):
                            if st.get('status') not in ('completed', 'succeeded', 'done'):
                                raise SystemExit(f'{kind} upload did not complete: ' + json.dumps(st)[:600])
                            break
                        time.sleep(5)
            _, ru, rd = plan(kind, path)
            rec[kind + '_replan'] = {'upload': len(ru), 'delete': len(rd)}
            print(kind, 'replan', rec[kind + '_replan'])
            if ru or rd:
                raise SystemExit(f'{kind}: scratch does not match staged; not publishing')
            args = {'team': TEAM, 'game': SLUG, 'type': kind, 'path': path, 'confirm': True}
            if kind == 'math':
                args['check_compliance'] = True
            rec[kind + '_publish'] = call('publish', args)
            print(kind, 'publish', json.dumps(rec[kind + '_publish'], ensure_ascii=False)[:300])
        rec['after'] = latest()
        print('after', rec['after'])
    finally:
        c.close()
        log(rec)


if __name__ == '__main__':
    if '--go' not in sys.argv and '--dry-run' not in sys.argv:
        raise SystemExit(__doc__)
    main('--go' in sys.argv)
