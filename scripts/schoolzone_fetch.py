# 어린이보호구역 모으기 (전국어린이보호구역표준데이터, 공공데이터포털 표준데이터 오픈API)
#   시설(학교·유치원·어린이집 등)마다 한 곳 · 종류·CCTV·관할경찰서 · 자료에는 시설 위치(점)만 있고 도로 구간은 없음
#
# 사용법 : python scripts/schoolzone_fetch.py      (매달 한 번 · 전국을 통째로 다시 받음, 몇십 번 호출이면 끝)
# 결과   : data/life/z/{위도×20}_{경도×20}.json  ← 생활 시설과 같은 0.05도 칸 · [이름, 'cz', 경도, 위도, '', 설명]
#          data/life/z_index.json                ← 받은 날·곳 수
import os, json, time, datetime, glob, re, urllib.request, urllib.parse, urllib.error

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
URLS = [f'{h}://api.data.go.kr/openapi/tn_pubr_public_child_prtc_zn_api' for h in ('https', 'http')]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'life')
ZDIR = os.path.join(OUT, 'z')
G = 20   # 칸 크기 1/20도 (생활 시설과 같음)
MIN = 5000   # 이보다 적으면 자료가 덜 온 것으로 보고 저장하지 않음
calls = 0
hide = lambda s: str(s).replace(KEY, '***').replace(urllib.parse.quote(KEY, safe=''), '***') if KEY else str(s)   # 기록에 키가 남지 않게

def norm(it): return {re.sub(r'[^a-z0-9]', '', k.lower()): v for k, v in it.items()}   # fcltyKnd · FCLTY_KND 어느 쪽으로 와도 읽음
def g(it, *names):
    for n in names:
        v = it.get(n)
        if v is not None and str(v).strip() and str(v).strip().lower() != 'null': return re.sub(r'\s+', ' ', str(v)).strip()
    return ''

def call(url, page):
    global calls
    q = urllib.parse.urlencode({'serviceKey': KEY, 'pageNo': page, 'numOfRows': 1000, 'type': 'json'})
    for t in range(4):
        try:
            calls += 1
            with urllib.request.urlopen(url + '?' + q, timeout=60) as r: txt = r.read().decode('utf-8', 'replace'); break
        except urllib.error.HTTPError as e:
            try: body = e.read().decode('utf-8', 'replace')
            except Exception: body = ''
            why = hide(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', body))[:200])
            if 400 <= e.code < 500 and e.code != 429: raise SystemExit(f'HTTP {e.code} (활용신청·인증키 확인) {why}')
            print('  재시도', page, e.code, why, flush=True); time.sleep(3 + 5 * t)
        except Exception as e: print('  재시도', page, hide(e), flush=True); time.sleep(3 + 5 * t)
    else: raise SystemExit(f'{page}쪽 받기 실패')
    try: d = json.loads(txt)
    except ValueError: raise SystemExit(f'응답이 JSON이 아니에요 (활용신청·인증키 확인) : {hide(txt[:300])}')
    r = d.get('response', d); h = r.get('header', {}) or {}; b = r.get('body', {}) or {}; code = str(h.get('resultCode', ''))
    if code not in ('00', '0', '000', '0000'): raise SystemExit(f'오류 {code} {hide(h.get("resultMsg", ""))}')
    it = b.get('items', [])
    if isinstance(it, dict): it = it.get('item', [])
    if isinstance(it, dict): it = [it]
    return [norm(x) for x in it or []], int(b.get('totalCount') or 0)

def desc(it):   # 초등학교 · CCTV 2대 · 안동경찰서 · 2026. 9. 기준
    p = [g(it, 'fcltyknd')]; yn, n = g(it, 'cctvyn', 'cctvinstlyn').upper(), g(it, 'cctvnumber', 'cctvnmbr', 'cctvinstlco')
    n = int(float(n)) if re.fullmatch(r'\d+(\.0+)?', n) else 0
    p.append(f'CCTV {n}대' if n else 'CCTV 있음' if yn == 'Y' else 'CCTV 없음(자료 기준)' if yn == 'N' else '')
    p.append(g(it, 'cmptncpolcsttnnm')); d = re.sub(r'\D', '', g(it, 'referencedate', 'crtrymd'))
    p.append(f'{d[:4]}. {int(d[4:6])}. 기준' if len(d) >= 6 else '')
    return ' · '.join(x for x in p if x)

def main():
    if not KEY: raise SystemExit('DATA_GO_KR_KEY 가 없어요')
    url = last = None
    for u in URLS:
        try: items, total = call(u, 1); url = u; break
        except SystemExit as e: print('  안 되는 주소 :', u, e, flush=True); last = e
    if not url: raise last
    print('전체', f'{total:,}곳 · 항목 :', list(items[0]) if items else '-', flush=True)
    best, page, got, nocrd, noname = {}, 1, 0, 0, 0
    while True:
        for it in items:
            nm = g(it, 'trgetfcltynm', 'trgtfcltnm', 'trgtfcltynm')
            if not nm: noname += 1; continue
            try: y, x = round(float(g(it, 'latitude', 'lat')), 6), round(float(g(it, 'longitude', 'lot', 'lon')), 6)
            except ValueError: nocrd += 1; continue
            if 33 < x < 39 and 124 < y < 132: x, y = y, x   # 위도·경도를 바꿔 적은 줄
            if not (124 < x < 132 and 33 < y < 39): nocrd += 1; continue
            k = (nm, round(x, 3), round(y, 3)); d = g(it, 'referencedate', 'crtrymd')   # 같은 시설이 두 번 올라와 있으면 최근 것
            if k not in best or d > best[k][0]: best[k] = (d, [nm, 'cz', x, y, '', desc(it)])
        got += len(items)
        if got >= total or not items: break
        page += 1; time.sleep(.2); items, _ = call(url, page)
    rows = [v[1] for v in best.values()]
    print(f'받은 줄 {got:,} / {total:,} · 쓸 곳 {len(rows):,} · 좌표 없음 {nocrd:,} · 이름 없음 {noname:,}')
    if got < total * .98 or len(rows) < MIN: raise SystemExit('자료가 덜 왔거나 모양이 달라요 · 이번엔 저장하지 않아요')
    cells = {}
    for r in rows: cells.setdefault(f'{int(r[3] * G)}_{int(r[2] * G)}', []).append(r)
    os.makedirs(ZDIR, exist_ok=True); ch = 0
    for k, rs in cells.items():
        rs.sort(key=lambda r: (r[0], r[2], r[3])); body = json.dumps(rs, ensure_ascii=False, separators=(',', ':')); p = os.path.join(ZDIR, f'{k}.json')
        if os.path.exists(p) and open(p, encoding='utf-8').read() == body: continue
        open(p, 'w', encoding='utf-8').write(body); ch += 1
    for p in glob.glob(os.path.join(ZDIR, '*.json')):
        if os.path.basename(p)[:-5] not in cells: os.remove(p); ch += 1
    json.dump({'updated': datetime.date.today().isoformat(), 'count': len(rows), 'cells': len(cells), 'src': '전국어린이보호구역표준데이터'}, open(os.path.join(OUT, 'z_index.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'어린이보호구역 {len(rows):,}곳 → 칸 {len(cells)}개 (바뀐 칸 {ch}개) · 호출 {calls}번')

if __name__ == '__main__': main()
