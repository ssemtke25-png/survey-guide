# 받은 자료를 GitHub에 올리는 마무리 단계 (윈도·리눅스 어디서나 똑같이 돌아가요)
#   python scripts/git_save.py apt | store | market | kapt | parking | childcare | atch
import datetime, os, subprocess, sys

JOBS = {
    'apt':    ('아파트 실거래가 갱신', ['data/apt']),
    'store':  ('생활 시설 갱신',       ['data/life']),
    'market': ('전통시장',             ['data/market.json']),
    'kapt':   ('아파트 단지 정보 갱신', ['data/apt/kapt']),
    'parking': ('공영주차장 갱신',     ['data/life/p', 'data/life/p_index.json']),
    'schoolzone': ('어린이보호구역 갱신', ['data/life/z', 'data/life/z_index.json']),
    'childcare': ('어린이집 갱신',     ['data/life/k', 'data/life/k_index.json']),
    'atch':   ('아파트 단지 필지 갱신', ['data/apt/atch']),
    'subway': ('지방 도시철도 시간표',  ['data/life/stt']),
    'ent':    ('건물 주출입구',         ['data/ent']),
    'ev':     ('전기차 충전소 갱신',    ['data/life/e', 'data/life/e_index.json']),
    'sea':    ('바다 물때',             ['data/sea']),
    'rent':   ('아파트 전월세 갱신',    ['data/apt/rent']),
    'brief':  ('부동산 동향 재료',      ['data/brief']),
    'briefpub': ('이달의 경북 부동산 올림', ['data/brief/pub']),
    'fest':   ('축제 갱신',             ['data/tour/fest.json', 'data/tour/fest_detail.json']),
    'game':   ('내 땅 키우기 지형',      ['data/game']),
    'wx':     ('실시간 눈·비',           ['data/wx']),
    'toilet': ('공중화장실 갱신',       ['data/life/w', 'data/life/w_index.json', 'data/life/src/toilet_geo.json']),
}

def git(*a, ok=False):
    r = subprocess.run(['git', *a])
    if r.returncode and not ok: sys.exit(r.returncode)
    return r.returncode

msg, paths = JOBS[sys.argv[1]]
paths = [p for p in paths if os.path.exists(p) or subprocess.run(['git', 'ls-files', '--error-unmatch', p], capture_output=True).returncode == 0]   # 통째로 지운 폴더도
if not paths: print('올릴 파일이 없어요'); sys.exit(0)
git('config', 'user.name', 'github-actions')
git('config', 'user.email', 'github-actions@users.noreply.github.com')
git('add', '-A', *paths)
if git('diff', '--cached', '--quiet', ok=True) == 0:
    print('바뀐 게 없어요'); sys.exit(0)
kst = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
git('commit', '-q', '-m', f'{msg} {kst:%Y-%m-%d %H:%M}' if sys.argv[1] == 'wx' else f'{msg} {kst:%Y-%m-%d}')
git('pull', '--rebase', '-q')
git('push', '-q')
print('올렸어요')
mb = sum(int(x.split()[3]) for x in subprocess.run(['git', 'ls-tree', '-r', '-l', 'HEAD'], capture_output=True, text=True).stdout.split('\n') if x) / 1e6
print(f'사이트 전체 {mb:,.0f}MB')
if mb > 900: print(f'::warning::사이트가 {mb:,.0f}MB 예요. GitHub Pages 한도(1GB)에 가까워요')
