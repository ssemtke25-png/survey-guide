# 「이달의 경북 부동산」 자동 실행의 때를 정함 (발행일 = 매월 10일, 수록 통계 = 전전월)
#   python scripts/brief_when.py plan    오늘 할 일이 있는지 → GITHUB_OUTPUT 에 go(yes/no)·ym
#   python scripts/brief_when.py check   받은 재료에 그 달 통계가 다 들어왔는지 → ready(yes/no) · 6일부터는 빠진 게 있으면 실패로 표시(GitHub 메일이 감)
#   · 2일부터 9일까지 날마다 깨어나지만 실제로 도는 날은 보통 두 번 : 처음 한 번(2일쯤) + 6일 이후 한 번 더(마지막 확정본)
#   · GitHub 예약 실행은 몇 시간씩 늦거나 하루 빠질 때가 있어서, 날짜를 하루만 정하지 않고 '아직 안 했으면 하기'로 함
#   · 손으로 돌릴 때(Run workflow)는 날짜와 상관없이 늘 함
import datetime, json, os, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BR = os.path.join(ROOT, 'data', 'brief')
FIRST, FINAL, LAST = 2, 6, 9   # 처음 모으는 날 · 확정본 날 · 자동으로 도는 마지막 날
MUST = [('land_tx', '토지 거래'), ('pure_tx', '순수토지 거래'), ('house_tx', '주택 매매 거래'), ('apt_idx', '아파트 매매가격지수'), ('apt_jidx', '아파트 전세가격지수'), ('move', '인구 이동')]
MORE = [('buyer_home', '매입자 거주지별'), ('land_jimok', '지목별'), ('buyer_age', '매입자 연령대별')]   # 5일까지는 기다리고, 6일부터는 없어도 냄

def today():
    t = os.environ.get('BRIEF_TODAY', '')   # 시험용 (예 2027-01-02)
    return datetime.date.fromisoformat(t) if t else datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()

def target(d):   # 전전월
    n = d.year * 12 + d.month - 1 - 2
    return f'{n // 12}{n % 12 + 1:02d}'

def out(**k):
    for a, b in k.items(): print(f'  {a} = {b}')
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f: f.writelines(f'{a}={b}\n' for a, b in k.items())

def made(ym):
    f = os.path.join(BR, 'pub', 'index.json')
    if not os.path.exists(f): return ''
    return next((m['made'] for m in json.load(open(f, encoding='utf-8'))['months'] if m['ym'] == ym), '')

def plan():
    if os.environ.get('GITHUB_EVENT_NAME') == 'workflow_dispatch': print('손으로 돌림'); out(go='yes', ym=os.environ.get('BRIEF_YM', '').strip()); return
    d = today(); ym = target(d); m = made(ym); fin = d.replace(day=FINAL).isoformat()
    if not FIRST <= d.day <= LAST: go, why = 'no', '자동으로 도는 때(2~9일)가 아님'
    elif not m: go, why = 'yes', '아직 안 만든 달'
    elif d.day >= FINAL and m < fin: go, why = 'yes', f'확정본 만들기 (앞서 만든 날 {m})'
    else: go, why = 'no', f'이미 만듦 ({m})'
    print(f'{d} · {ym} 통계 · {why}'); out(go=go, ym=ym)

def has(key, ym):   # 경북 값이 있고, 거래량은 시군도 거의 다 있어야 함
    f = os.path.join(BR, f'{key}.json')
    if not os.path.exists(f): return False
    rows = [r for r in json.load(open(f, encoding='utf-8'))['rows'] if r['m'] == ym and r['v'] not in (None, '')]
    if key == 'move':
        S = {(r['c1'], r['i']) for r in rows}; return ('경상북도', '총전입') in S and ('경상북도', '총전출') in S
    S = {r['r'] for r in rows}
    return '경북' in S and (key not in ('land_tx', 'pure_tx', 'house_tx') or len({r for r in S if r.startswith('경북>') and r.count('>') == 1}) >= 20)

def check():
    if os.environ.get('GITHUB_EVENT_NAME') == 'workflow_dispatch': out(ready='yes'); return
    d = today(); ym = os.environ.get('BRIEF_YM', '').strip() or target(d)
    a, b = [n for k, n in MUST if not has(k, ym)], [n for k, n in MORE if not has(k, ym)]
    print(f'{ym} 통계 확인 :', '다 들어옴' if not a + b else '아직 없음 → ' + ', '.join(a + b))
    if not a and (not b or d.day >= FINAL): out(ready='yes'); return
    out(ready='no')
    if d.day >= FINAL: print(f'::error::{ym} 통계가 아직 다 안 나왔어요 : {", ".join(a)} · 10일 발행 전에 확인이 필요해요'); sys.exit(1)
    print('내일 다시 받아 봐요')

if __name__ == '__main__': {'plan': plan, 'check': check}[sys.argv[1]]()
