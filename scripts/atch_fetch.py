# 아파트 단지 필지 모으기 (국토교통부 건축HUB 건축물대장정보 서비스 · 부속지번 조회)
#   아파트 단지는 여러 필지에 걸친 경우가 많음 → 건축물대장에 적힌 부속지번으로 그 단지 필지를 정확히 앎
#   (지금 사이트는 '같은 본번' 필지를 묶어 짐작하는데, 옆 단독주택까지 잡히는 문제가 있음)
#
# 사용법 : python scripts/atch_fetch.py    (매일 · 하루 10,000번 한도 → 9,000번까지만 쓰고 다음 날 이어서)
# 입력   : data/apt/names.json  (아파트 단지 목록 : [이름, 시군구, 법정동, 동이름, 지번, …])
# 결과   : data/apt/atch/{시군구코드}.json = {"법정동|지번": [PNU, PNU, …]}
#          * 대표 필지 PNU가 맨 앞 · 부속지번이 없으면 대표 필지 하나만
#          * 지번이 '블록' 등이라 물을 수 없으면 [] 로 적어 두고 다시 묻지 않음
#          * 이미 적힌 단지는 다시 묻지 않음 (새로 생긴 단지만 더 받음) → 전국 3만 6천 곳은 나흘쯤에 끝
#          * 지번 목록만 저장 (필지 모양은 사이트가 그때그때 브이월드에 물음)
import os, sys, json, time, re, glob, urllib.request, urllib.parse, urllib.error
import apt_home  # noqa: F401  (실거래 자료는 저장소 「apt」에서 모음 · 옛 자리에서는 바로 끝냄)

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
BUDGET = int(os.environ.get('ATCH_BUDGET', '9000'))
MINUTES = float(os.environ.get('ATCH_MINUTES', '300'))
URL = 'https://apis.data.go.kr/1613000/BldRgstHubService/getBrAtchJibunInfo'
ROOT = os.path.join(os.path.dirname(__file__), '..', 'data', 'apt')
OUT = os.path.join(ROOT, 'atch')
calls, t0 = 0, time.time()

class Stop(Exception): pass
class Skip(Exception): pass   # 한 단지만 계속 안 될 때 : 적지 않고 넘어감 (다음 날 다시 물음)

def call(sgg, bjd, plat, bun, ji, page=1):
    global calls
    if calls >= BUDGET: raise Stop(f'오늘 쓸 만큼({BUDGET}번) 썼어요')
    if time.time() - t0 > MINUTES * 60: raise Stop(f'{MINUTES:.0f}분이 지나 멈춰요')
    q = urllib.parse.urlencode({'serviceKey': KEY, 'sigunguCd': sgg, 'bjdongCd': bjd, 'platGbCd': plat, 'bun': bun, 'ji': ji,
                                'numOfRows': 100, 'pageNo': page, '_type': 'json'})
    for t in range(2):   # 서버가 바쁠 때(503) 오래 붙잡지 않고 넘김 → 넘긴 단지는 다음 날 다시
        try:
            calls += 1
            with urllib.request.urlopen(URL + '?' + q, timeout=40) as r: txt = r.read().decode('utf-8', 'replace'); break
        except urllib.error.HTTPError as e:
            body = ''
            try: body = e.read().decode('utf-8', 'replace')
            except Exception: pass
            reason = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', body))[:200]
            if e.code == 429: raise Stop('오늘 호출 한도에 닿았어요')
            if 400 <= e.code < 500: raise SystemExit(f'HTTP {e.code} (활용신청·인증키 확인) {reason}')
            print('  재시도', sgg, bjd, bun, ji, e.code, reason[:60], flush=True); time.sleep(3)
        except Exception as e:
            print('  재시도', sgg, bjd, bun, ji, e, flush=True); time.sleep(3)
    else: raise Skip('응답이 계속 없어요')
    if call.first: print('첫 응답 예시:', txt[:400], flush=True); call.first = False
    try: d = json.loads(txt)
    except ValueError:
        if 'LIMITED' in txt or 'EXCEEDS' in txt: raise Stop('오늘 호출 한도에 닿았어요')
        if re.search(r'SERVICE_KEY|NOT_REGISTERED|UNREGISTERED|인증', txt): raise SystemExit(f'인증키·활용신청 확인 : {txt[:300]}')
        print('  빈 응답·JSON 아님 → 이 단지는 내일 다시', sgg, bjd, bun, ji, repr(txt[:80]), flush=True); raise Skip('JSON 아님')
    r = d.get('response', d); h = r.get('header', {}) or {}; b = r.get('body', {}) or {}
    code = str(h.get('resultCode', ''))
    if code not in ('00', '0', '000', '0000'):
        if code == '03': return [], 0
        if code == '22': raise Stop('오늘 호출 한도에 닿았어요')
        raise SystemExit(f'오류 {code} {h.get("resultMsg", "")}')
    it = b.get('items') or []
    if isinstance(it, dict): it = it.get('item', [])
    if isinstance(it, dict): it = [it]
    return it or [], int(b.get('totalCount') or 0)
call.first = True

def parse_jb(jb):
    # '45-1' → ('0', '0045', '0001') · '산12' → ('1', '0012', '0000') · 그 밖(블록 등) → None
    m = re.fullmatch(r'(산)?\s*(\d{1,4})(?:-(\d{1,4}))?', str(jb or '').strip())
    if not m: return None
    return ('1' if m.group(1) else '0', m.group(2).zfill(4), (m.group(3) or '0').zfill(4))

def pnu(sgg, bjd, plat, bun, ji):
    # 건축물대장 대지구분 0 대지 · 1 산 → PNU 11번째 자리 1 일반 · 2 산
    return f'{sgg}{bjd}{"2" if str(plat) == "1" else "1"}{str(bun).zfill(4)}{str(ji).zfill(4)}'

def main():
    if not KEY: raise SystemExit('DATA_GO_KR_KEY 가 없어요')
    names = json.load(open(os.path.join(ROOT, 'names.json'), encoding='utf-8'))
    rows = names.get('rows', names) if isinstance(names, dict) else names
    os.makedirs(OUT, exist_ok=True)
    have = {}
    for p in glob.glob(os.path.join(OUT, '*.json')):
        try: have[os.path.basename(p)[:-5]] = json.load(open(p, encoding='utf-8'))
        except Exception: pass
    # 할 일 : 아직 적히지 않은 단지 · 경북(47) 먼저, 그다음 거래 많은 순
    todo, seen = [], set()
    for r in rows:
        sgg, umd, jb = str(r[1]), str(r[2]), str(r[4])
        k = f'{umd}|{jb}'
        if (sgg, k) in seen or k in have.get(sgg, {}): continue
        seen.add((sgg, k)); todo.append((not sgg.startswith('47'), -(r[6] if len(r) > 6 and isinstance(r[6], int) else 0), sgg, umd, jb))
    todo.sort()
    print(f'단지 {len(rows):,}곳 · 이미 받은 곳 {sum(len(v) for v in have.values()):,} · 남은 곳 {len(todo):,}', flush=True)
    changed, done, proc, fails, why = set(), 0, 0, 0, ''
    try:
        for _, _, sgg, umd, jb in todo:
            k = f'{umd}|{jb}'; pj = parse_jb(jb)
            if not pj:
                proc += 1; have.setdefault(sgg, {})[k] = []; changed.add(sgg); continue
            plat, bun, ji = pj; out = [pnu(sgg, umd, plat, bun, ji)]
            page = 1
            try:
              while True:
                items, total = call(sgg, umd, plat, bun, ji, page)
                for it in items:
                    a_sgg = str(it.get('atchSigunguCd') or sgg).strip() or sgg
                    a_bjd = str(it.get('atchBjdongCd') or umd).strip() or umd
                    a_bun, a_ji = str(it.get('atchBun') or '').strip(), str(it.get('atchJi') or '0').strip()
                    if not a_bun.isdigit(): continue
                    p = pnu(a_sgg, a_bjd, it.get('atchPlatGbCd', '0'), a_bun, a_ji if a_ji.isdigit() else '0')
                    if p not in out: out.append(p)
                if page * 100 >= total: break
                page += 1
            except Skip:
                fails += 1; proc += 1
                if fails >= 60: raise Stop('건축물대장 서버가 계속 응답하지 않아 멈춰요 (다음 날 이어서)')
                continue
            fails = 0
            have.setdefault(sgg, {})[k] = out; changed.add(sgg); done += 1; proc += 1
            if done % 200 == 0: print(f'  {done:,}곳 · 호출 {calls:,}번 · {(time.time()-t0)/60:.0f}분', flush=True)
    except Stop as e:
        why = str(e)
    except BaseException as e:   # 예상 못 한 오류로 끝나도 그때까지 받은 건 저장
        why = f'오류로 멈춤 : {e}'
    for sgg in changed:
        with open(os.path.join(OUT, f'{sgg}.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(sorted(have[sgg].items())), f, ensure_ascii=False, separators=(',', ':'))
    left = len(todo) - proc
    multi = sum(1 for v in have.values() for x in v.values() if len(x) > 1)
    print(f'이번에 {done:,}곳 · 호출 {calls:,}번 · 남은 곳 약 {max(0, left):,} · 필지 여러 개인 단지 {multi:,}' + (f' · 멈춘 이유 : {why}' if why else ''), flush=True)

if __name__ == '__main__':
    main()
