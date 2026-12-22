# -*- coding: utf-8 -*-
# 실시간 눈·비를 10분마다 쉬지 않고 받기 : 저장소 「wx」의 Actions 가 이 파일을 가져다 돌림
#   · GitHub 예약 실행은 몇 시간씩 늦거나 빠져서, 한 번 켜지면 5시간 40분 동안 10분마다 받고 끝날 때 다음 차례를 스스로 부름
#   · 받은 json 은 저장소 「wx」의 gh-pages 가지에 '한 벌만' 올림 (앞 기록을 덮어써서 저장소가 커지지 않음)
#     → https://ssemtke25-png.github.io/wx/*.json · 내땅 보이소와 주소(github.io)가 같아 행정망에서도 열림
#   환경 : KMA_HUB_KEY · GH_TOKEN · GITHUB_REPOSITORY · WX_OUT(받아 둘 곳) · WX_GEO(시군 경계)
import datetime, hashlib, json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.environ['WX_OUT']
EVERY = int(os.environ.get('WX_EVERY', 600)); TOTAL = int(os.environ.get('WX_TOTAL', 340 * 60))
KST = datetime.timezone(datetime.timedelta(hours=9)); now = lambda: datetime.datetime.now(KST)

def mark(): # 자료 묶음의 지문 (바뀐 게 있을 때만 올림)
    h = hashlib.md5()
    for f in sorted(os.listdir(OUT)):
        if f.endswith('.json') and f != 'beat.json': h.update(f.encode()); h.update(open(os.path.join(OUT, f), 'rb').read())
    return h.hexdigest()

def push():
    url = os.environ.get('WX_REMOTE') or f"https://x-access-token:{os.environ['GH_TOKEN']}@github.com/{os.environ['GITHUB_REPOSITORY']}.git"
    with tempfile.TemporaryDirectory() as d:
        for f in os.listdir(OUT):
            if f.endswith('.json'): shutil.copy(os.path.join(OUT, f), d)
        open(os.path.join(d, '.nojekyll'), 'w').close()
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write('<!DOCTYPE html><meta charset="utf-8"><title>내땅 보이소 눈·비 자료</title><meta http-equiv="refresh" content="0;url=../survey-guide/">')
        def git(*a): return subprocess.run(['git', *a], cwd=d, capture_output=True, text=True, timeout=120)
        git('init', '-q', '-b', 'gh-pages'); git('config', 'user.name', 'github-actions'); git('config', 'user.email', 'github-actions@users.noreply.github.com')
        git('add', '-A'); git('commit', '-q', '-m', f'눈·비 {now():%Y-%m-%d %H:%M}')
        for t in range(3):
            r = git('push', '-q', '-f', url, 'gh-pages')
            if r.returncode == 0: return True
            time.sleep(5)
        print('올리기 실패 :', r.stderr.replace(url, '(주소)')[-200:]); return False

def main():
    if not os.environ.get('KMA_HUB_KEY', '').strip(): sys.exit('KMA_HUB_KEY 비밀값이 없어요 (이 저장소의 Settings → Secrets and variables → Actions 에 넣어 주세요)')
    if os.environ.get('GH_TOKEN') and not os.environ.get('WX_REMOTE'):   # 60일 동안 조용한 저장소는 예약 실행이 꺼져서, 돌 때마다 '켜 둠'으로 다시 표시
        subprocess.run(['gh', 'workflow', 'enable', 'run.yml', '-R', os.environ['GITHUB_REPOSITORY']], capture_output=True)
    t0 = time.time(); last = ''; n = up = 0
    while True:
        t1 = time.time(); n += 1; print(f'── {n}번째 · {now():%m-%d %H:%M}', flush=True)
        try: subprocess.run([sys.executable, os.path.join(HERE, 'wx_fetch.py')], timeout=480)
        except subprocess.TimeoutExpired: print('너무 오래 걸려 다음 차례로 넘김')
        m = mark()
        if m != last:
            json.dump({'at': now().strftime('%Y%m%d%H%M'), 'n': n}, open(os.path.join(OUT, 'beat.json'), 'w'))
            try:
                if push(): last = m; up += 1; print('올렸어요')
            except Exception as e: print('올리기 실패 :', type(e).__name__)   # 주소에 토큰이 있어서 내용은 찍지 않음
        else: print('바뀐 게 없어요')
        if time.time() - t0 + EVERY > TOTAL: break
        time.sleep(max(5, EVERY - (time.time() - t1)))
    print(f'이번 차례 끝 : {n}번 받고 {up}번 올림')
    # 제대로 올린 차례만 다음을 부름 (키가 틀렸을 때 끝없이 도는 것을 막음 · 이때는 예약 실행이 다시 켬)
    if os.environ.get('GITHUB_OUTPUT') and up: open(os.environ['GITHUB_OUTPUT'], 'a').write('next=yes\n')

if __name__ == '__main__': main()
