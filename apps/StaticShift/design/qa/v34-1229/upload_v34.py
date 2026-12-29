#!/usr/bin/env python3
"""2026-12-29: upload Static Shift front v34 and publish (house-rules G4a). Front only; refuses unless the plan is exactly this round plus
files identical to published v33 that the platform dropped from scratch (packaging.md). Adapted from Tunnel Teller upload_v41.py.

    python3 -I upload_v34.py StaticShift static-shift 33 3 <v33 stage .tgz> [--dry-run]
"""
import hashlib, json, re, sys, tarfile, time
from pathlib import Path

ROOT = Path('/Users/stone/stake-engine')
LOG = ROOT / 'wp-banandit/apps/StaticShift/design/qa/v34-1229/upload_log.jsonl'


def difference(tgz, front, part='frontend'):
    """(changed or new files, files gone) from the v40 stage to the stage now, as paths under frontend/ or math/"""
    old = {}
    with tarfile.open(tgz) as t:
        for m in t:
            if m.isfile() and f'/{part}/' in '/' + m.name and not Path(m.name).name.startswith('._'):      # ._ = this Mac's own tar notes
                old[m.name.split(part + '/', 1)[1]] = hashlib.sha256(t.extractfile(m).read()).hexdigest()
    new = {str(p.relative_to(front)): hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(front).rglob('*') if p.is_file() and p.name != '.DS_Store'}
    assert len(old) > (100 if part == 'frontend' else 5), f'the backup holds no {part}'
    return {k for k, h in new.items() if old.get(k) != h}, set(old) - set(new)


def log(rec):
    rec['time'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with LOG.open('a') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')


def main(game, slug, fv, mv, tgz, dry):
    sys.path.insert(0, str(ROOT / 'new-games/aurum-tower/qa'))
    from stakecli_mcp import Client, text_of
    TEAM = 'silver-stars'
    FRONT, MATH = str(ROOT / 'upload' / game / 'frontend'), str(ROOT / 'upload' / game / 'math')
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
        v = call('list_game_versions', {'team': TEAM, 'game': slug})
        by = {}
        for x in v.get('versions') or v.get('items') or []:
            t, n = x.get('type'), x.get('version')
            if t and isinstance(n, int) and n > by.get(t, -1):
                by[t] = n
        return by

    def plan(kind, path):
        p = call('plan_upload', {'team': TEAM, 'game': slug, 'type': kind, 'path': path})
        return p, [d.get('path') for d in p.get('upload') or []], [d.get('path') for d in p.get('delete') or []]

    rec = {'step': 'upload', 'game': game, 'slug': slug, 'dry_run': dry}
    try:
        before = latest(); rec['before'] = before
        if before.get('front') != int(fv) or before.get('math') != int(mv):
            raise SystemExit(f'platform is {before}, expected front v{fv} / math v{mv}; inspect first')
        rec['approval'] = call('get_game', {'team': TEAM, 'game': slug}).get('game', {}).get('detail', {}).get('approval')
        for path in (FRONT, MATH):
            if not call('validate_upload_path', {'path': path}).get('valid', False):
                raise SystemExit(f'path not valid: {path}')
        _, mu, md = plan('math', MATH)
        rec['math_plan'] = {'upload': mu, 'delete': md}
        # 12-24: the platform clears scratch files about 20 days old, so its scratch lacks math v4's older files. Math is not uploaded this
        # round; it only has to be byte for byte the stage v4 was published from.
        # no .tgz of math v3 exists: every math file must be untouched since before math v3 was published (2026-12-15 01:02:40 Taipei)
        if md or any(q.stat().st_ctime > 1797267760 for q in Path(MATH).iterdir() if not q.name.startswith('.')):
            raise SystemExit('math differs from the math v3 stage; this round is front only')
        if mu: print(f'math: {len(mu)} files expired from scratch, identical to v3 here; not uploaded, math stays v{mv}')
        fp, ups, dels = plan('front', FRONT)
        rec['plan'] = {'upload': ups, 'delete': dels, 'unchanged': len(fp.get('unchanged') or [])}
        print(game, 'before', before, 'approval', rec['approval'])
        strip = lambda q: re.sub(r'^/?front/', '', (q or '')).lstrip('/')
        want_up, want_del = difference(tgz, FRONT)
        got_up, got_del = {strip(u) for u in ups}, {strip(d) for d in dels}
        print(f'plan {len(got_up)} up / {len(got_del)} deleted; the stages differ by {len(want_up)} / {len(want_del)}')
        # every change must be in the plan; anything more must be a file of this package that has not changed since v40 (expired from scratch)
        again = got_up - want_up
        here = {str(q.relative_to(FRONT)) for q in Path(FRONT).rglob('*') if q.is_file()}
        if want_up - got_up or not again <= here or not got_del <= want_del:
            raise SystemExit(f'plan is not this round: missing {sorted(want_up - got_up)[:12]}, foreign {sorted(again - here)[:12]}, deleted {sorted(got_del - want_del)[:12]}; not executing')
        rec['unchanged_sent_again'] = sorted(again)
        print(f'{len(again)} unchanged files expired from scratch go up again')
        if dry:
            return
        exe = call('execute_upload', {'team': TEAM, 'game': slug, 'type': 'front', 'path': FRONT, 'plan_id': fp.get('plan_id') or fp.get('planId')})
        op = exe.get('operation_id') or exe.get('operationId')
        if op and exe.get('status') not in ('completed', 'succeeded', 'done', None):
            for _ in range(720):
                st = call('get_upload_process', {'operation_id': op})
                if st.get('status') in ('completed', 'succeeded', 'done', 'failed', 'cancelled', 'error'):
                    if st.get('status') not in ('completed', 'succeeded', 'done'):
                        raise SystemExit('upload did not complete: ' + json.dumps(st)[:600])
                    break
                time.sleep(5)
        _, ru, rd = plan('front', FRONT)
        rec['replan'] = {'upload': len(ru), 'delete': len(rd)}
        print('replan', rec['replan'])
        if ru or rd:
            raise SystemExit('scratch does not match staged; not publishing')
        rec['publish'] = call('publish', {'team': TEAM, 'game': slug, 'type': 'front', 'path': FRONT, 'confirm': True})
        rec['after'] = latest()
        print('publish', json.dumps(rec['publish'], ensure_ascii=False)[:300], 'after', rec['after'])
    finally:
        c.close()
        log(rec)


if __name__ == '__main__':
    main(*sys.argv[1:6], '--dry-run' in sys.argv)
