#!/usr/bin/env python3
"""Upload and publish Obsidian Sun through `stakecli mcp` in one go.

    python3 -I upload_publish.py [--game obsidian-sun] [--team silver-stars]
                                 [--only math|front] [--no-publish] [--dry-run]

Order per type (math first, then front): validate_upload_path -> plan_upload ->
execute_upload (same team/game/type/path + plan_id) -> list_scratch_files ->
publish (confirm=true; math also check_compliance=true). Stops at the first
error. Never prints tokens. Stone authorised upload + publish for this game
on 2026-11-14 (「做完直接上傳發布」).
"""
import json
import sys
import time

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from stakecli_mcp import Client, text_of  # noqa: E402

ROOT = '/Users/stone/stake-engine/upload/HypnoMonkey'
PATHS = {'math': ROOT + '/math', 'front': ROOT + '/frontend'}


def call(c, name, args):
    res = c.request('tools/call', {'name': name, 'arguments': args})
    text = text_of(res)
    if res.get('isError'):
        raise SystemExit(f'{name} failed: {text[:1500]}')
    try:
        return json.loads(text)
    except Exception:
        return {'text': text}


def brief(d, keys):
    return ', '.join(f'{k}={d.get(k)}' for k in keys if k in d)


def main():
    args = sys.argv[1:]
    opt = lambda n, d: args[args.index(n) + 1] if n in args else d
    team, game = opt('--team', 'silver-stars'), opt('--game', 'hypno-monkey')
    only = opt('--only', None)
    publish = '--no-publish' not in args
    dry = '--dry-run' in args
    c = Client()
    c.start()
    try:
        games = call(c, 'list_games', {'team': team})
        slugs = [g.get('slug') for g in games.get('games', [])]
        if game not in slugs:
            raise SystemExit(f'game slug "{game}" is not on the platform yet (team {team}); create it on engine.io/dashboard first. Existing: {", ".join(slugs)}')
        for kind in ('math', 'front'):
            if only and kind != only:
                continue
            path = PATHS[kind]
            print(f'== {kind}: {path}')
            v = call(c, 'validate_upload_path', {'path': path})
            print('  validate:', brief(v, ['valid', 'warnings']))
            if not v.get('valid', False):
                raise SystemExit('path not valid for upload')
            if kind == 'math':
                comp = call(c, 'check_math_compliance', {'path': path})
                cs = comp.get('compliance', comp)
                print('  compliance:', brief(cs, ['status', 'failures_count', 'warnings_count']))
                if cs.get('status') not in ('pass', None):
                    raise SystemExit('math compliance did not pass')
            plan = call(c, 'plan_upload', {'team': team, 'game': game, 'type': kind, 'path': path})
            plan_id = plan.get('plan_id') or plan.get('planId')
            print('  plan:', brief(plan, ['plan_id', 'upload_count', 'copy_count', 'delete_count', 'unchanged_count', 'total_bytes']))
            if not plan_id:
                raise SystemExit('no plan_id in plan_upload result: ' + json.dumps(plan)[:800])
            if dry:
                print('  dry run: not uploading')
                continue
            t0 = time.time()
            exe = call(c, 'execute_upload', {'team': team, 'game': game, 'type': kind, 'path': path, 'plan_id': plan_id})
            op = exe.get('operation_id') or exe.get('operationId')
            print(f'  execute: {brief(exe, ["status", "operation_id", "uploaded_files", "uploaded_bytes"])} ({time.time() - t0:.0f} s)')
            if op and exe.get('status') not in ('completed', 'succeeded', 'done'):
                for _ in range(720):
                    st = call(c, 'get_upload_process', {'operation_id': op})
                    status = st.get('status')
                    if status in ('completed', 'succeeded', 'done', 'failed', 'cancelled', 'error'):
                        print('  upload process:', brief(st, ['status', 'files_done', 'files_total', 'bytes_done', 'bytes_total', 'error']))
                        if status not in ('completed', 'succeeded', 'done'):
                            raise SystemExit('upload did not complete: ' + json.dumps(st)[:1200])
                        break
                    time.sleep(5)
            scratch = call(c, 'list_scratch_files', {'team': team, 'game': game, 'type': kind})
            files = scratch.get('files') or scratch.get('items') or []
            print(f'  scratch: {len(files)} files')
            if publish:
                pargs = {'team': team, 'game': game, 'type': kind, 'path': path, 'confirm': True}
                if kind == 'math':
                    pargs['check_compliance'] = True
                pub = call(c, 'publish', pargs)
                print('  publish:', json.dumps(pub)[:600])
        if publish and not dry:
            versions = call(c, 'list_game_versions', {'team': team, 'game': game})
            print('== versions:', json.dumps(versions)[:800])
    finally:
        c.close()


if __name__ == '__main__':
    main()
