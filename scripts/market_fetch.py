# 전통시장 : 공공데이터포털 「전국전통시장표준데이터」 오픈API → data/market.json
#   키 : DATA_GO_KR_KEY (GitHub Secrets) · 한 달에 한 번 (.github/workflows/market.yml)
#   받은 수가 지금 파일의 80%보다 적으면 덮어쓰지 않음 (API 오류로 지도가 비는 걸 막음)
#   좌표가 빈 시장은 지금 파일에서 같은 이름·주소의 좌표를 이어 씀
import json, os, re, sys, time, urllib.parse, urllib.request
import kr_relay  # noqa: F401  (해외 서버에서 정부 사이트를 받을 때 서울 중계소를 거침)

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
OUT = 'data/market.json'
URLS = ['https://api.data.go.kr/openapi/tn_pubr_public_trdit_mrkt_api',
        'http://api.data.go.kr/openapi/tn_pubr_public_trdit_mrkt_api']
# 응답 항목 이름 후보 (표준데이터 API 영문 이름 · 혹시 한글로 오면 한글)
F = {'n': ['mrktNm', '시장명'], 'ty': ['mrktType', '시장유형'], 'road': ['rdnmadr', '소재지도로명주소'], 'jibun': ['lnmadr', '소재지지번주소'],
     'cyc': ['mrktEstblCycle', '시장개설주기'], 'y': ['latitude', '위도'], 'x': ['longitude', '경도'], 'st': ['storNumber', '점포수'],
     'it': ['trtmntPrdlst', '취급품목'], 'gift': ['useGcct', '사용가능상품권'], 'hp': ['homepageUrl', '홈페이지주소'],
     'wc': ['pblicToiletYn', '공중화장실보유여부'], 'pk': ['prkplceYn', '주차장보유여부'], 'tel': ['phoneNumber', '전화번호'], 'd': ['referenceDate', '데이터기준일자']}
g = lambda it, k: next((str(it[c]).strip() for c in F[k] if it.get(c) not in (None, '')), '')


def page(no):
    q = urllib.parse.urlencode({'serviceKey': KEY, 'pageNo': no, 'numOfRows': 1000, 'type': 'json'})
    last = None
    for u in URLS:
        for t in range(3):
            raw = ''
            try:
                with urllib.request.urlopen(f'{u}?{q}', timeout=60) as r:
                    raw = r.read().decode('utf-8', 'replace')
                d = json.loads(raw)
                hd = d.get('response', {}).get('header', {}) or d.get('header', {})
                if no == 1 and hd: print('  응답 머리:', hd)
                body = d.get('response', {}).get('body', {})
                if no == 1 and not body: print('  응답 앞부분:', raw[:300])
                items = body.get('items', [])
                if isinstance(items, dict): items = items.get('item', [])
                if isinstance(items, dict): items = [items]
                return items, int(body.get('totalCount') or 0)
            except Exception as e:
                last = e; print(f'  {u} {no}쪽 {t + 1}번째 실패: {e}'); time.sleep(3 * (t + 1))
                if raw: print('  응답 앞부분:', raw[:300])
    raise SystemExit(f'전통시장 API를 받지 못했어요: {last}')


def main():
    if not KEY: raise SystemExit('DATA_GO_KR_KEY 가 없어요')
    old = []
    if os.path.exists(OUT):
        try: old = json.load(open(OUT, encoding='utf-8')).get('m', [])
        except Exception: pass
    oldpos = {(m[0], m[12]): (m[2], m[3]) for m in old}
    oldname = {}
    for m in old: oldname.setdefault(m[0], []).append((m[2], m[3]))
    rows, no, total = [], 1, None
    while True:
        items, tc = page(no)
        if no == 1:
            total = tc; print('전체', tc, '곳')
            if items: print('항목 이름:', sorted(items[0].keys()))
        rows += items
        if not items or len(rows) >= (total or 0): break
        no += 1
    out, nopos, dates = [], 0, []
    for it in rows:
        n = g(it, 'n')
        if not n: continue
        a = g(it, 'road') or g(it, 'jibun')
        try: y, x = round(float(g(it, 'y')), 6), round(float(g(it, 'x')), 6)
        except ValueError: y = x = None
        if not y or not x or not (33 < y < 39 and 124 < x < 132):
            p = oldpos.get((n, a)) or (oldname[n][0] if len(oldname.get(n, [])) == 1 else None)
            if not p: nopos += 1; continue
            y, x = p
        c = g(it, 'cyc')
        cyc = '' if c in ('', '매일') else ''.join(sorted(set(str(int(v) % 10) for v in re.findall(r'(\d+)\s*일', c))))
        st = g(it, 'st'); st = int(st) if st.isdigit() else 0
        yn = lambda k: 1 if g(it, k).upper() == 'Y' else 0
        out.append([n, g(it, 'ty'), y, x, cyc, st, g(it, 'it').replace('+', ' · ').replace('음식점업', '음식점'), g(it, 'gift'), g(it, 'hp'), yn('wc'), yn('pk'), g(it, 'tel'), a])
        if g(it, 'd'): dates.append(g(it, 'd'))
    print(f'좌표 있는 시장 {len(out)}곳 · 좌표 없어 뺀 곳 {nopos}곳')
    if old and len(out) < len(old) * 0.8:
        print(f'지금 파일({len(old)}곳)보다 너무 적어서 덮어쓰지 않아요'); sys.exit(0)
    out.sort(key=lambda m: (m[12], m[0]))
    json.dump({'d': max(dates) if dates else time.strftime('%Y-%m-%d'), 'src': '소상공인시장진흥공단 전국전통시장표준데이터', 'm': out},
              open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('저장', OUT)


if __name__ == '__main__':
    main()
