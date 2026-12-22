# 실거래 자료의 집은 저장소 「apt」 (2026-12-22 이사) : 옛 자리(survey-guide)에서 모으기가 돌면 아무것도 하지 않고 끝냄
#   · 두 곳에서 같이 돌면 공공데이터포털 하루 한도를 나눠 쓰게 되고, 자료가 없는 줄 알고 5년치를 처음부터 다시 받기 때문
#   · 옛 자리의 「아파트 실거래가 모으기」를 손으로 Run 하면 : 새 저장소에 다 옮겨졌는지 확인한 뒤 옛 data/apt 를 지움
import os, shutil, subprocess, sys, tempfile

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OLD = os.path.join(HERE, 'data', 'apt')


def files(root):
    out = {}
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x != '.git']
        for f in fs: p = os.path.join(d, f); out[os.path.relpath(p, root).replace(os.sep, '/')] = os.path.getsize(p)
    return out


def clean(url='https://github.com/ssemtke25-png/apt.git', site='https://ssemtke25-png.github.io/apt/index.json'):
    if not os.path.isdir(OLD): print('옛 자료는 이미 지웠어요'); return
    import json, urllib.request
    try: live = json.load(urllib.request.urlopen(site, timeout=60))
    except Exception as e: sys.exit(f'새 사이트가 아직 안 열려서 지우지 않았어요 (apt 저장소의 Settings → Pages 를 확인하세요) : {type(e).__name__}')
    if len(live.get('count', {})) < 200: sys.exit('새 사이트의 자료가 모자라서 지우지 않았어요')
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(['git', 'clone', '-q', '--depth', '1', '-b', 'gh-pages', url, t + '/new'], check=True)
        a, b = files(OLD), files(t + '/new')
    miss = [f for f in a if f not in b and not f.endswith('_progress.json')]
    small = [f for f in a if f in b and b[f] < a[f] * .5 and a[f] > 2000]
    print(f'옛 자료 {len(a):,}개 · 새 자료 {len(b):,}개 · 새 저장소에 없는 파일 {len(miss)}개 · 절반 아래로 준 파일 {len(small)}개')
    if len(miss) > len(a) * .01 or len(small) > len(a) * .01: sys.exit('새 저장소에 빠진 자료가 있어서 지우지 않았어요 : ' + ', '.join((miss + small)[:10]))
    shutil.rmtree(OLD); print('다 옮겨진 것을 확인하고 옛 data/apt 를 지웠어요')


if os.environ.get('GITHUB_REPOSITORY', '').endswith('/survey-guide'):
    if os.path.basename(sys.argv[0]) == 'apt_fetch.py' and os.environ.get('GITHUB_EVENT_NAME') == 'workflow_dispatch': clean()
    else: print('실거래 자료는 이제 저장소 「apt」에서 모아요. 여기서는 할 일이 없어요.')
    sys.stdout.flush(); sys.exit(0)
