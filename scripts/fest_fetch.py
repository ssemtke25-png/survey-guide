# 축제 모으기 (한국관광공사_국문 관광정보 서비스 · 행사정보조회 searchFestival · DATA_GO_KR_KEY 그대로)
#   오늘 진행 중이거나 앞으로 3개월 안에 시작하는 전국 축제·행사만 남김 → 관광 탭 🎉 축제, 부동산 브리프 Ⅳ 알림(다음 달 경북 축제)
#
# 사용법 : python scripts/fest_fetch.py   (매일 한 번 · 호출 몇 번이면 끝)
# 결과   : data/tour/fest.json  {'updated', 'rows': [[번호, 이름, 경도, 위도, 시작 YYYYMMDD, 끝 YYYYMMDD, 주소, 전화, 사진, 시도, 시군구]]}
import os, sys, json, time, datetime, re, urllib.request, urllib.parse

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'tour', 'fest.json')
VERS = [('https://apis.data.go.kr/B551011/KorService2', '2'), ('https://apis.data.go.kr/B551011/KorService1', '1')]
AHEAD = 92   # 앞으로 며칠 안에 시작하는 것까지

def call(ver, **params):
    base, n = VERS[ver]
    q = {'serviceKey': KEY, 'MobileOS': 'ETC', 'MobileApp': 'naeddang', '_type': 'json'}; q.update(params)
    url = f'{base}/searchFestival{n}?' + urllib.parse.urlencode(q)
    last = None
    for t in range(4):
        try:
            with urllib.request.urlopen(url, timeout=40) as r: txt = r.read().decode('utf-8', 'replace'); break
        except Exception as e: last = e; print('  재시도', e, flush=True); time.sleep(3 + 5 * t)
    else: raise SystemExit(f'응답이 없어요 : {last}')
    if call.first: print('첫 응답 예시:', txt[:500], flush=True); call.first = False
    try: d = json.loads(txt)
    except ValueError:
        if ver == 0: print('새 판 응답이 이상해서 예전 판으로 바꿔요'); return None
        raise SystemExit(f'응답이 JSON이 아니에요 (인증키·활용신청 확인): {txt[:300]}')
    h = d.get('response', {}).get('header', {})
    if h.get('resultCode') not in ('0000', '00'): raise SystemExit(f'오류 {h.get("resultCode")} {h.get("resultMsg")}')
    b = d['response'].get('body', {}); it = (b.get('items') or {})
    it = it.get('item', []) if isinstance(it, dict) else []
    return (it if isinstance(it, list) else [it]), int(b.get('totalCount') or 0)
call.first = True

def s(it, k): return str(it.get(k) or '').strip()

def main():
    if not KEY: raise SystemExit('DATA_GO_KR_KEY 가 없어요')
    kst = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
    today, until = kst.strftime('%Y%m%d'), (kst + datetime.timedelta(days=AHEAD)).strftime('%Y%m%d')
    since = (kst - datetime.timedelta(days=365)).strftime('%Y%m%d')   # 오래 이어지는 행사(1년짜리 전시 등)도 잡으려고 1년 전부터 묻고 아래에서 거름
    ver, page, got, items = 0, 1, 0, []
    while True:
        r = call(ver, eventStartDate=since, numOfRows=1000, pageNo=page, arrange='A')
        if r is None: ver = 1; page = 1; got = 0; items = []; continue
        its, total = r; items += its; got += len(its)
        print(f'  {page}쪽 {len(its)}건 · {got}/{total}', flush=True)
        if not its or got >= total: break
        page += 1
    rows, seen = [], set()
    for it in items:
        cid = s(it, 'contentid'); st, en = s(it, 'eventstartdate')[:8], s(it, 'eventenddate')[:8]
        if not cid or cid in seen or not st: continue
        en = en or st
        if en < today or st > until: continue           # 끝났거나 너무 먼 것은 뺌
        try: x, y = float(s(it, 'mapx')), float(s(it, 'mapy'))
        except ValueError: continue
        if not (124 < x < 132 and 33 < y < 39): continue
        seen.add(cid)
        a = (s(it, 'addr1') + ' ' + s(it, 'addr2')).strip()
        p = a.split()
        rows.append([cid, s(it, 'title'), round(x, 5), round(y, 5), st, en, a, s(it, 'tel'), re.sub(r'^http://', 'https://', s(it, 'firstimage')),
                     p[0] if p else '', p[1] if len(p) > 1 else ''])
    rows.sort(key=lambda r: (r[4], r[1]))
    if not rows: raise SystemExit('받은 축제가 없어요 (응답 예시 확인)')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    body = {'updated': kst.isoformat(), 'rows': rows}
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else None
    if old and old.get('rows') == rows: print('바뀐 축제가 없어요'); return
    json.dump(body, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    gb = sum(1 for r in rows if r[9].startswith('경상북도') or r[9].startswith('경북'))
    print(f'축제 {len(rows):,}건 (경북 {gb}건) · 진행 중 {sum(1 for r in rows if r[4] <= today):,}건')

if __name__ == '__main__': main()
