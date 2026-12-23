# 실거래 자료 모으기 : 저장소 「apt」의 Actions 가 이 파일을 가져다 돌림
#   · 자료는 저장소 「apt」의 gh-pages 가지에 '한 벌만' 있음 (앞 기록을 덮어써서 저장소가 커지지 않음) → https://ssemtke25-png.github.io/apt/
#   · 순서 : 지금 자료 내려받기 → 맡은 것 하나 모으기(매매·전월세·단지 정보·단지 필지) → 내가 맡은 파일만 바꿔서 올리기
#     네 가지가 같은 때 돌아도 서로의 파일을 지우지 않음 (올리기 직전에 최신 자료를 다시 받아 내 것만 얹음)
#   · gh-pages 가 아직 없으면 survey-guide 의 data/apt 를 그대로 옮겨 놓고 끝냄 (처음 한 번)
#   환경 : DATA_GO_KR_KEY · GH_TOKEN · GITHUB_REPOSITORY · WHAT(손으로 고른 것) · CRON(예약 시각)
import datetime, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.abspath(os.path.join(HERE, '..', 'data', 'apt'))
SRC = os.environ.get('APT_SRC') or 'https://github.com/ssemtke25-png/survey-guide.git'
KST = datetime.timezone(datetime.timedelta(hours=9))
# 이름 : (프로그램, 환경, 내가 맡은 파일)
JOBS = {
    '매매':     ('apt_fetch.py',  {'APT_BUDGET': '6500'}, ['.', ':!kapt', ':!atch', ':!rent', ':!rentgb']),
    '전월세':   ('rent_fetch.py', {'RENT_BUDGET': '6500'}, ['rent', 'rentgb']),
    '단지 정보': ('kapt_fetch.py', {'KAPT_BUDGET': '4800', 'KAPT_MINUTES': '150'}, ['kapt']),
    '단지 필지': ('atch_fetch.py', {}, ['atch']),
}
CRON = {'37 22 * * *': '매매', '7 0 * * *': '매매', '17 1 * * *': '전월세', '23 20 * * *': '단지 정보', '37 16 * * *': '단지 필지'}


def remote():
    return os.environ.get('APT_REMOTE') or f"https://x-access-token:{os.environ['GH_TOKEN']}@github.com/{os.environ['GITHUB_REPOSITORY']}.git"


def git(*a, cwd=DIR, ok=False):
    r = subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=True)
    if r.returncode and not ok:   # 주소에 토큰이 있어서 가리고 찍음
        sys.exit('git ' + a[0] + ' 실패 : ' + (r.stderr or r.stdout).replace(remote(), '(주소)')[-300:])
    return r


def ident():
    git('config', 'user.name', 'github-actions'); git('config', 'user.email', 'github-actions@users.noreply.github.com')


def first():
    print('자료가 아직 없어서 survey-guide 의 실거래 자료를 옮겨요', flush=True)
    with tempfile.TemporaryDirectory() as t:
        s = os.path.join(t, 's')
        git('clone', '-q', '--depth', '1', '--filter=blob:none', '--no-checkout', SRC, s, cwd=t)
        git('sparse-checkout', 'set', '--no-cone', '/data/apt/', cwd=s); git('checkout', '-q', cwd=s)
        shutil.rmtree(DIR, ignore_errors=True); shutil.copytree(os.path.join(s, 'data', 'apt'), DIR)
    n = sum(len(f) for _, _, f in os.walk(DIR))
    if n < 5000: sys.exit(f'옮길 자료가 모자라요 ({n}개)')
    open(os.path.join(DIR, '.nojekyll'), 'w').close()
    open(os.path.join(DIR, 'index.html'), 'w', encoding='utf-8').write('<!DOCTYPE html><meta charset="utf-8"><meta name="robots" content="noindex"><title>내땅 보이소 실거래 자료</title><meta http-equiv="refresh" content="0;url=../survey-guide/">')
    git('init', '-q', '-b', 'gh-pages'); ident(); git('add', '-A'); git('commit', '-q', '-m', '실거래 자료 옮기기')
    git('push', '-q', remote(), 'gh-pages')
    print(f'옮겼어요 : 파일 {n:,}개. 이제 Settings → Pages 에서 gh-pages 를 고르면 돼요', flush=True)


def save(kind):
    paths = [p for p in JOBS[kind][2] if p.startswith(':') or os.path.exists(os.path.join(DIR, p))]
    if not paths: print('올릴 파일이 없어요'); return
    ident(); msg = f'{kind} {datetime.datetime.now(KST):%Y-%m-%d %H:%M}'
    for t in range(8):
        git('fetch', '-q', '--depth', '1', remote(), 'gh-pages'); base = git('rev-parse', 'FETCH_HEAD').stdout.strip()
        git('reset', '-q', '--mixed', base); git('add', '-A', '--', *paths)
        tree = git('write-tree').stdout.strip()
        if tree == git('rev-parse', base + '^{tree}').stdout.strip(): print('바뀐 게 없어요'); return
        n0, n1 = (len(git('ls-tree', '-r', '--name-only', x).stdout.split('\n')) for x in (base, tree))
        if n1 < n0 * .9: sys.exit(f'파일이 {n0:,}개에서 {n1:,}개로 크게 줄어서 올리지 않았어요')
        ch = len([x for x in git('diff', '--name-only', base, tree).stdout.split('\n') if x])
        c = git('commit-tree', tree, '-m', msg).stdout.strip()
        r = git('push', '-q', f'--force-with-lease=refs/heads/gh-pages:{base}', remote(), f'{c}:refs/heads/gh-pages', ok=True)
        if r.returncode == 0:
            mb = sum(int(x.split()[3]) for x in git('ls-tree', '-r', '-l', tree).stdout.split('\n') if x) / 1e6
            print(f'올렸어요 : 바뀐 파일 {ch:,}개 · 전체 {n1:,}개 {mb:,.0f}MB', flush=True)
            if mb > 900: print(f'::warning::자료가 {mb:,.0f}MB 예요. GitHub Pages 한도(1GB)에 가까워요')
            return
        print('다른 작업과 겹쳐서 다시 올려요', flush=True); time.sleep(5 + 7 * t)
    sys.exit('여러 번 해도 못 올렸어요')


def awake():   # 예약 실행은 저장소가 60일 조용하면 꺼짐 → 돌 때마다 '켜 둠'으로 다시 표시
    if os.environ.get('GH_TOKEN') and not os.environ.get('APT_REMOTE'):
        subprocess.run(['gh', 'workflow', 'enable', 'run.yml', '-R', os.environ['GITHUB_REPOSITORY']], capture_output=True)


def main():
    kind = CRON.get(os.environ.get('CRON', '').strip()) or os.environ.get('WHAT', '').strip() or '매매'
    if kind not in JOBS: sys.exit('모르는 일이에요 : ' + kind)
    awake(); os.makedirs(os.path.dirname(DIR), exist_ok=True)
    if not git('ls-remote', '--heads', remote(), 'gh-pages', cwd=HERE).stdout.strip(): return first()
    if not os.environ.get('DATA_GO_KR_KEY', '').strip(): sys.exit('DATA_GO_KR_KEY 비밀값이 없어요 (이 저장소의 Settings → Secrets and variables → Actions 에 넣어 주세요)')
    shutil.rmtree(DIR, ignore_errors=True); git('clone', '-q', '--depth', '1', '-b', 'gh-pages', remote(), DIR, cwd=HERE)
    print(f'── {kind}', flush=True)
    prog, env, _ = JOBS[kind]
    rc = subprocess.run([sys.executable, os.path.join(HERE, prog)] + (['auto'] if kind in ('매매', '전월세') else []), env={**os.environ, **env}).returncode
    save(kind)   # 도중에 멈춰도 받은 데까지는 올림
    sys.exit(rc)


if __name__ == '__main__': main()
