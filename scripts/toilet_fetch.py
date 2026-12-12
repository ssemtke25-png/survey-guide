# 공중화장실 모으기 (행정안전부 공중화장실정보 CSV + 주소기반산업지원서비스 검색·좌표제공 API)
#   2025년 2월부터 공중화장실 자료에서 좌표가 빠져서, 주소로 좌표를 붙여요.
#   ① 검색 API(JUSO_SEARCH_KEY) : 주소 글자 → 도로명주소 코드(행정구역·도로명·건물번호)
#   ② 좌표제공 API(JUSO_COORD_KEY) : 코드 → 건물 출입구 좌표(UTM-K, EPSG:5179) → 위도·경도
#   한 번 찾은 좌표는 data/life/src/toilet_geo.json 에 적어 두고 다음부터는 새 주소만 물어봄 (몇 시간 걸리면 나눠서 이어 받기)
#
# 재료   : data/life/src/toilet.csv.gz   ← 공공데이터포털 「전국공중화장실표준데이터」 CSV(cp949)를 gzip 한 것 (새로 받으면 덮어쓰기)
# 결과   : data/life/w/{위도×20}_{경도×20}.json  ← 생활 시설과 같은 0.05도 칸 · [이름, 'wc', 경도, 위도, 전화, 설명]
#          data/life/w_index.json                ← 만든 날 · 화장실 수 · 좌표 못 찾은 수
import collections, os, sys, json, time, csv, io, gzip, re, glob, datetime, threading, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SRC = os.path.join(ROOT, 'data', 'life', 'src', 'toilet.csv.gz')
GEO = os.path.join(ROOT, 'data', 'life', 'src', 'toilet_geo.json')
OUT = os.path.join(ROOT, 'data', 'life'); WDIR = os.path.join(OUT, 'w')
SKEY = (os.environ.get('JUSO_SEARCH_KEY') or '').strip()
CKEY = (os.environ.get('JUSO_COORD_KEY') or '').strip()
RELAY = os.environ.get('RELAY_URL', '').strip().rstrip('/'); SECRET = os.environ.get('RELAY_SECRET', '').strip()
MAXMIN = float(os.environ.get('TOILET_MAX_MIN', '300'))   # 이 시간(분)이 지나면 그때까지 찾은 것만 저장하고 끝 (다음 실행이 이어 받음)
G = 20
T0 = time.time(); lock = threading.Lock(); stat = {'call': 0, 'relay': 0, 'err': 0}
use_relay = False

def get(url):
    """먼저 직접, 막히면 서울 중계소로"""
    global use_relay
    last = None
    for t in range(4):
        for via in (('relay',) if use_relay else ('direct', 'relay')):
            if via == 'relay' and not (RELAY and SECRET): continue
            try:
                req = urllib.request.Request(url if via == 'direct' else RELAY + '?u=' + urllib.parse.quote(url, safe=''),
                                             headers={'User-Agent': 'Mozilla/5.0 (naeddang-boiso)', **({'x-relay-secret': SECRET, 'x-region': 'ap-northeast-2'} if via == 'relay' else {})})
                with urllib.request.urlopen(req, timeout=40) as r: txt = r.read().decode('utf-8', 'replace')
                with lock:
                    stat['call'] += 1
                    if via == 'relay' and not use_relay: use_relay = True; print('  직접은 안 돼서 서울 중계소로 받아요', flush=True)
                return json.loads(txt)
            except Exception as e: last = e
        time.sleep(1 + 3 * t)
    with lock: stat['err'] += 1
    raise RuntimeError(str(last)[:200])

def clean(a):
    a = re.split(r'[,(]', a or '')[0]
    a = re.sub(r'[%=><\[\]#]', ' ', a)
    a = re.sub(r'(\d+)번지\s*(\d+)호', r'\1-\2', a); a = re.sub(r'(\d+)번지', r'\1', a)
    # 주소 뒤에 붙은 건물·시설 이름은 잘라냄 : 「…로 24」 「…동 510-4」 까지만
    m = re.match(r'(.*?(?:로|길|동|리|가)\s*(?:산\s*)?\d+(?:-\d+)?)(?:\s|$)', a)
    if m: a = m.group(1)
    return re.sub(r'\s+', ' ', a).strip()

first = {'s': True, 'c': True}
def geocode(addr):
    q = urllib.parse.urlencode({'confmKey': SKEY, 'currentPage': 1, 'countPerPage': 1, 'keyword': addr, 'resultType': 'json'})
    d = get('https://business.juso.go.kr/addrlink/addrLinkApi.do?' + q)
    if first['s']: first['s'] = False; print('검색 API 첫 응답:', json.dumps(d, ensure_ascii=False)[:400], flush=True)
    c = (d.get('results') or {}).get('common') or {}
    if str(c.get('errorCode', '0')) not in ('0', ''):
        if str(c.get('errorCode')) in ('E0001', 'E0014', '-999'): raise SystemExit(f"검색 API 오류 {c.get('errorCode')} {c.get('errorMessage')}")
        return f"S:{c.get('errorCode')} {str(c.get('errorMessage'))[:30]}"
    js = (d.get('results') or {}).get('juso') or []
    if not js: return 'S:없음'
    j = js[0]
    q = urllib.parse.urlencode({'confmKey': CKEY, 'admCd': j.get('admCd'), 'rnMgtSn': j.get('rnMgtSn'), 'udrtYn': j.get('udrtYn'),
                                'buldMnnm': j.get('buldMnnm'), 'buldSlno': j.get('buldSlno'), 'resultType': 'json'})
    d = get('https://business.juso.go.kr/addrlink/addrCoordApi.do?' + q)
    if first['c']: first['c'] = False; print('좌표 API 첫 응답:', json.dumps(d, ensure_ascii=False)[:400], flush=True)
    c = (d.get('results') or {}).get('common') or {}
    if str(c.get('errorCode', '0')) not in ('0', ''):
        if str(c.get('errorCode')) in ('E0001', 'E0014', '-999'): raise SystemExit(f"좌표 API 오류 {c.get('errorCode')} {c.get('errorMessage')}")
        return f"C:{c.get('errorCode')} {str(c.get('errorMessage'))[:30]}"
    js = (d.get('results') or {}).get('juso') or []
    if not js or not js[0].get('entX'): return 'C:없음'
    return [float(js[0]['entX']), float(js[0]['entY'])]

def tel(t):   # 0263115321 → 02-6311-5321 (숫자만 붙은 번호만 고침)
    d = re.sub(r'\D', '', t or '')
    if not d or not t.replace('-', '').replace(' ', '').isdigit(): return t
    if d.startswith('02') and len(d) in (9, 10): return f'02-{d[2:-4]}-{d[-4:]}'
    if len(d) in (10, 11): return f'{d[:3]}-{d[3:-4]}-{d[-4:]}'
    if len(d) == 8: return f'{d[:4]}-{d[4:]}'
    return t

def n(v):
    try: return int(float(v or 0))
    except ValueError: return 0

def main():
    if not (SKEY and CKEY): raise SystemExit('JUSO_SEARCH_KEY · JUSO_COORD_KEY 가 없어요')
    from pyproj import Transformer
    tf = Transformer.from_crs(5179, 4326, always_xy=True)
    rows = list(csv.DictReader(io.StringIO(gzip.open(SRC).read().decode('cp949', 'replace'))))
    rows = [r for r in rows if (r.get('데이터갱신구분') or '').strip() != 'D' and (r.get('화장실명') or '').strip()]
    print(f'화장실 {len(rows):,}곳', flush=True)
    geo = json.load(open(GEO, encoding='utf-8')) if os.path.exists(GEO) else {}
    old0 = [k for k, v in geo.items() if v == 0]   # 2026-12-11 첫 실행 때 이유 없이 0 으로 남은 주소 → 한 번 더 찾음
    for k in old0: del geo[k]
    if old0: print(f'지난번 못 찾은 주소 {len(old0):,}개를 다시 찾아요', flush=True)
    done = [0]
    def work(a):
        if (time.time() - T0) / 60 > MAXMIN: return
        try: v = geocode(a)
        except SystemExit: raise
        except Exception: return            # 잠깐 실패는 저장 안 함 → 다음 실행 때 다시
        with lock:
            geo[a] = v; done[0] += 1
            if done[0] % 2000 == 0:
                print(f'  {done[0]:,}개 · {(time.time() - T0) / 60:.0f}분', flush=True)
                json.dump(geo, open(GEO, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    def run(lst):
        with ThreadPoolExecutor(6) as ex: list(ex.map(work, lst))
    # 1차 : 도로명주소 (없으면 지번) · 2차 : 도로명으로 못 찾은 곳만 지번으로
    w1 = list(dict.fromkeys(a for r in rows for a in [clean(r.get('소재지도로명주소')) or clean(r.get('소재지지번주소'))] if a and a not in geo))
    print(f'새로 찾을 주소 {len(w1):,}개 (저장된 주소 {len(geo):,}개)', flush=True)
    run(w1)
    w2 = list(dict.fromkeys(j for r in rows for a, j in [(clean(r.get('소재지도로명주소')), clean(r.get('소재지지번주소')))] if a and not isinstance(geo.get(a), list) and a in geo and j and j not in geo))
    if w2: print(f'도로명으로 못 찾은 곳 지번으로 다시 : {len(w2):,}개', flush=True); run(w2)
    want = w1 + w2
    why = collections.Counter(v for v in geo.values() if not isinstance(v, list))
    print('못 찾은 이유 :', dict(why.most_common(8)), flush=True)
    for w_, _ in why.most_common(4):
        print(f'  [{w_}] 예 :', ' / '.join([k for k, v in geo.items() if v == w_][:5]), flush=True)
    json.dump(geo, open(GEO, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    cells, miss = {}, 0
    for r in rows:
        xy = None
        for a in (clean(r.get('소재지도로명주소')), clean(r.get('소재지지번주소'))):
            if a and isinstance(geo.get(a), list): xy = geo[a]; break
        if not xy: miss += 1; continue
        lo, la = tf.transform(xy[0], xy[1])
        if not (33 < la < 39 and 124 < lo < 132): miss += 1; continue
        p = []
        kind = (r.get('구분명') or '').strip()
        if kind: p.append(kind)
        ot = (r.get('개방시간') or '').strip(); od = re.sub(r'\s+', ' ', (r.get('개방시간상세') or '').strip())
        if od: p.append('개방 ' + od[:30])
        elif ot: p.append('개방 ' + ot)
        m = f"남 대{n(r.get('남성용-대변기수'))}·소{n(r.get('남성용-소변기수'))}"; w = f"여 대{n(r.get('여성용-대변기수'))}"
        p.append(m + ' / ' + w)
        if n(r.get('남성용-장애인용대변기수')) + n(r.get('남성용-장애인용소변기수')) + n(r.get('여성용-장애인용대변기수')): p.append('장애인용')
        if n(r.get('남성용-어린이용대변기수')) + n(r.get('남성용-어린이용소변기수')) + n(r.get('여성용-어린이용대변기수')): p.append('어린이용')
        if (r.get('기저귀교환대유무') or '').strip() == 'Y': p.append('기저귀교환대')
        if (r.get('비상벨설치여부') or '').strip() == 'Y': p.append('비상벨')
        if (r.get('화장실입구CCTV설치유무') or '').strip() == 'Y': p.append('입구 CCTV')
        mg = (r.get('관리기관명') or '').strip()
        if mg: p.append('관리 ' + mg[:15])
        cells.setdefault(f'{int(la * G)}_{int(lo * G)}', []).append([r['화장실명'].strip(), 'wc', round(lo, 5), round(la, 5), tel((r.get('전화번호') or '').strip()), ' · '.join(p)])
    for v in cells.values(): v.sort(key=lambda x: x[0])
    os.makedirs(WDIR, exist_ok=True); ch = 0
    for k, v in cells.items():
        body = json.dumps(v, ensure_ascii=False, separators=(',', ':')); fp = os.path.join(WDIR, f'{k}.json')
        if os.path.exists(fp) and open(fp, encoding='utf-8').read() == body: continue
        open(fp, 'w', encoding='utf-8').write(body); ch += 1
    for fp in glob.glob(os.path.join(WDIR, '*.json')):
        if os.path.basename(fp)[:-5] not in cells: os.remove(fp); ch += 1
    left = sum(1 for a in want if a not in geo)
    json.dump({'updated': datetime.date.today().isoformat(), 'toilets': len(rows) - miss, 'no_xy': miss, 'left': left},
              open(os.path.join(OUT, 'w_index.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'화장실 {len(rows) - miss:,}곳 지도에 올림 · 좌표 못 찾음 {miss:,}곳 · 아직 못 물어본 주소 {left:,}개 · 칸 {len(cells)}개(바뀐 칸 {ch}) · 호출 {stat["call"]:,}번 · 실패 {stat["err"]}')
    if left: print('※ 시간이 다 돼서 일부만 찾았어요. 한 번 더 돌리면 이어서 찾아요.')

if __name__ == '__main__': main()
