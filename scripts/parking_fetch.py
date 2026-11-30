# 공영주차장 모으기 (전국주차장정보표준데이터, 공공데이터포털 표준데이터 오픈API)
#   공영 주차장만 (민영은 뺌) · 위치·종류·주차면수·요금·운영시간·전화
#
# 사용법 : python scripts/parking_fetch.py      (매주 한 번 · 전국을 통째로 다시 받음, 하루 10,000번 한도에 몇십 번이면 끝)
# 결과   : data/life/p/{위도×20}_{경도×20}.json  ← 생활 시설과 같은 0.05도 칸 · [이름, 'park', 경도, 위도, 전화, 설명]
#          data/life/p_index.json                ← 받은 날·곳 수
#          * 바뀐 칸 파일만 덮어써서 저장소 기록이 불어나지 않게 함
import os, sys, json, time, datetime, glob, re, urllib.request, urllib.parse, urllib.error

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
URLS = ['https://api.data.go.kr/openapi/tn_pubr_prkplce_info_api', 'http://api.data.go.kr/openapi/tn_pubr_prkplce_info_api']
OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'life')
PDIR = os.path.join(OUT, 'p')
G = 20   # 칸 크기 1/20도 (생활 시설과 같음)
calls = 0

def g(it, *names):
    for n in names:
        v = it.get(n)
        if v is not None and str(v).strip(): return str(v).strip()
    return ''

def call(url, page):
    global calls
    q = urllib.parse.urlencode({'serviceKey': KEY, 'pageNo': page, 'numOfRows': 1000, 'type': 'json'})
    for t in range(4):
        try:
            calls += 1
            with urllib.request.urlopen(url + '?' + q, timeout=60) as r: txt = r.read().decode('utf-8', 'replace'); break
        except urllib.error.HTTPError as e:
            body = ''
            try: body = e.read().decode('utf-8', 'replace')
            except Exception: pass
            reason = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', body))[:200]
            if 400 <= e.code < 500: raise SystemExit(f'HTTP {e.code} (활용신청·인증키 확인) {reason}')
            print('  재시도', page, e.code, reason, flush=True); time.sleep(3 + 5 * t)
        except Exception as e:
            print('  재시도', page, e, flush=True); time.sleep(3 + 5 * t)
    else: raise SystemExit(f'{page}쪽 받기 실패')
    if call.first: print('첫 응답 예시:', txt[:400], flush=True); call.first = False
    try: d = json.loads(txt)
    except ValueError:
        if 'LIMITED' in txt or 'EXCEEDS' in txt: raise SystemExit('오늘 호출 한도에 닿았어요')
        raise SystemExit(f'응답이 JSON이 아니에요 (활용신청·인증키 확인) : {txt[:300]}')
    r = d.get('response', d); h = r.get('header', {}) or {}; b = r.get('body', {}) or {}
    code = str(h.get('resultCode', ''))
    if code not in ('00', '0', '000', '0000'):
        if code == '03': return [], 0    # 자료 없음
        raise SystemExit(f'오류 {code} {h.get("resultMsg", "")}')
    it = b.get('items', [])
    if isinstance(it, dict): it = it.get('item', [])
    if isinstance(it, dict): it = [it]
    return it or [], int(b.get('totalCount') or 0)
call.first = True

def hm(s):
    s = re.sub(r'\D', '', s or '')
    return f'{s[:2]}:{s[2:4]}' if len(s) >= 4 else ''

def won(s):
    try: return f'{int(float(s)):,}원'
    except (TypeError, ValueError): return ''

def desc(it):
    # 설명 한 줄 : 노외 · 120면 · 유료(기본 30분 1,000원) · 평일 09:00~21:00
    parts = []
    ty = g(it, 'prkplceType')
    if ty: parts.append(ty)
    n = g(it, 'prkcmprt')
    if n.isdigit() and int(n) > 0: parts.append(f'{int(n):,}면')
    fee = g(it, 'parkingchrgeInfo')
    bt, bc = g(it, 'basicTime'), g(it, 'basicCharge')
    if fee:
        if '유료' in fee and bt and bc and won(bc) and bc not in ('0', '0.0'): fee += f'(기본 {bt}분 {won(bc)})'
        parts.append(fee)
    o, c = hm(g(it, 'weekdayOperOpenHhmm')), hm(g(it, 'weekdayOperColseHhmm', 'weekdayOperCloseHhmm'))
    if o and c: parts.append('24시간' if o == '00:00' and c in ('23:59', '24:00', '00:00') else f'평일 {o}~{c}')
    return ' · '.join(parts)

def main():
    if not KEY: raise SystemExit('DATA_GO_KR_KEY 가 없어요')
    url = None
    for u in URLS:
        try: items, total = call(u, 1); url = u; break
        except SystemExit as e: print('  안 되는 주소 :', u, e, flush=True); last = e
    if not url: raise last
    print('주소 :', url, '· 전체', total, '곳', flush=True)
    rows, seen, page, got, pub = [], set(), 1, 0, 0
    while True:
        for it in items:
            if '공영' not in g(it, 'prkplceSe'): continue
            pub += 1
            try: y, x = round(float(g(it, 'latitude')), 6), round(float(g(it, 'longitude')), 6)
            except ValueError: continue
            if not (124 < x < 132 and 33 < y < 39): continue
            nm = g(it, 'prkplceNm')
            k = g(it, 'prkplceNo') or f'{nm}{x}{y}'
            if not nm or k in seen: continue
            seen.add(k)
            rows.append([nm, 'park', x, y, g(it, 'phoneNumber'), desc(it)])
        got += len(items)
        if page % 5 == 0 or got >= total: print(f'  {page}쪽 · 누적 {got:,} / {total:,} · 공영 {pub:,}', flush=True)
        if got >= total or not items: break
        page += 1; time.sleep(0.2)
        items, _ = call(url, page)
    if total and len(rows) < 100: raise SystemExit(f'공영주차장이 {len(rows)}곳뿐이에요 (자료 모양 확인 필요) · 이번엔 저장하지 않아요')
    cells = {}
    for r in rows: cells.setdefault(f'{int(r[3] * G)}_{int(r[2] * G)}', []).append(r)
    os.makedirs(PDIR, exist_ok=True); changed = 0
    for k, rs in cells.items():
        rs.sort(key=lambda r: r[0])
        body = json.dumps(rs, ensure_ascii=False, separators=(',', ':')); p = os.path.join(PDIR, f'{k}.json')
        if os.path.exists(p) and open(p, encoding='utf-8').read() == body: continue
        open(p, 'w', encoding='utf-8').write(body); changed += 1
    for p in glob.glob(os.path.join(PDIR, '*.json')):
        if os.path.basename(p)[:-5] not in cells: os.remove(p); changed += 1
    json.dump({'updated': datetime.date.today().isoformat(), 'count': len(rows), 'cells': len(cells), 'src': '전국주차장정보표준데이터(공영)'},
              open(os.path.join(OUT, 'p_index.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'공영주차장 {len(rows):,}곳 → 칸 {len(cells)}개 (바뀐 칸 {changed}개) · 호출 {calls}번')

main()
