# 관공서·경찰·소방 위치 (행정안전부 공통POI · 재난안전데이터 공유플랫폼 safetydata.go.kr)
#   결과 : data/life/poi.json {"date":..., "rows":[[이름, 종류, 경도, 위도, 전화, 세부], ...]}
#   매달 4일 또는 파일이 없을 때만 받음 · 키 : 깃허브 Secrets 의 SAFETY_KEY (공유플랫폼에서 받은 키)
import os, sys, json, re, time, datetime, collections, urllib.request, urllib.parse
import kr_relay  # noqa: F401  (해외 서버에서 정부 사이트를 받을 때 서울 중계소를 거침)
ROOT = os.path.join(os.path.dirname(__file__), '..')
OUT = os.path.join(ROOT, 'data/life/poi.json')
KEY = os.environ.get('SAFETY_KEY', '')
ARG = sys.argv[1] if len(sys.argv) > 1 else 'auto'
BASE = 'https://www.safetydata.go.kr/V2/api/'
# 종류 : API 코드 (경찰·소방 코드는 공유플랫폼 상세 화면의 'URL 주소' 끝 번호)
APIS = {'gov': 'DSSP-IF-00079', 'police': os.environ.get('POI_POLICE', ''), 'fire': os.environ.get('POI_FIRE', '')}
GOV = re.compile(r'(시청|군청|구청|도청|행정복지센터|주민센터|읍사무소|면사무소|동사무소|출장소)')
POL = re.compile(r'(경찰서|지구대|파출소|치안센터)')
FIR = re.compile(r'(소방서|안전센터|구조대|소방본부|지역대)')

def page(code, n):
    q = {'serviceKey': KEY, 'pageNo': n, 'numOfRows': 1000, 'returnType': 'json'}
    u = BASE + code + '?' + urllib.parse.urlencode(q, safe='%')
    for t in range(3):
        try:
            raw = urllib.request.urlopen(u, timeout=60).read().decode('utf-8', 'replace')
            d = json.loads(raw)
            break
        except Exception as e:
            print('  재시도', code, n, str(e)[:120], flush=True); time.sleep(5)
    else:
        raise SystemExit(f'{code} {n}쪽을 못 받았어요')
    if n == 1: print('  응답 머리 :', json.dumps({k: v for k, v in d.items() if k != 'body'}, ensure_ascii=False)[:300], flush=True)
    def find(o, want):   # 응답 모양을 몰라도 찾게 : totalCount 값 / 시설 목록
        if isinstance(o, dict):
            if want == 'tot' and 'totalCount' in o: return o['totalCount']
            for v in o.values():
                r = find(v, want)
                if r is not None: return r
        if isinstance(o, list):
            if want == 'rows' and o and isinstance(o[0], dict) and 'FCLT_GVMNFC_NM' in o[0]: return o
            for v in o:
                r = find(v, want)
                if r is not None: return r
        return None
    body, tot = find(d, 'rows') or [], find(d, 'tot')
    return body, int(tot or 0)

def to_wgs(x, y):
    # 좌표계가 문서에 없어서 크기로 판단 : 경위도 / UTM-K(5179) / 중부원점(5186)
    if 120 < x < 135 and 30 < y < 40: return x, y
    if 30 < x < 40 and 120 < y < 135: return y, x
    from pyproj import Transformer
    crs = 5179 if x > 700000 and y > 1200000 else 5186
    return Transformer.from_crs(crs, 4326, always_xy=True).transform(x, y)

def main():
    if not KEY: print('SAFETY_KEY 가 없어서 건너뛰어요'); return
    today = datetime.date.today()
    if ARG != 'new' and os.path.exists(OUT) and today.day != 4: print('관공서 : 갱신일(매달 4일)이 아니에요'); return
    rows, types = [], collections.Counter()
    for kind, code in APIS.items():
        if not code: print(f'{kind} : API 코드가 아직 없어서 건너뜀'); continue
        items, tot = page(code, 1); n = 1
        print(f'{kind} ({code}) 전체 {tot:,}건', flush=True)
        while len(items) < tot:
            n += 1; more, _ = page(code, n)
            if not more: break
            items += more
        for it in items:
            nm = (it.get('FCLT_GVMNFC_NM') or '').strip(); tp = (it.get('FCLT_TYPE') or '').strip(); types[(kind, tp)] += 1
            k = kind
            if kind == 'gov':
                if POL.search(nm) or '경찰' in tp: k = 'police'
                elif FIR.search(nm) or '소방' in tp: k = 'fire'
                elif not (GOV.search(nm) or re.search(r'(행정|청사|주민)', tp)): continue
            try: x, y = to_wgs(float(it.get('XMAP_CRTS')), float(it.get('YMAP_CRTS')))
            except (TypeError, ValueError): continue
            if not (124 < x < 132 and 33 < y < 39): continue
            tel = re.sub(r'\D', '', it.get('TELNO') or '')
            if tel.startswith('02') and len(tel) in (9, 10): tel = f'02-{tel[2:-4]}-{tel[-4:]}'
            elif tel.startswith('0') and len(tel) in (10, 11): tel = f'{tel[:3]}-{tel[3:-4]}-{tel[-4:]}'
            elif len(tel) == 8: tel = f'{tel[:4]}-{tel[4:]}'
            rows.append([nm, k, round(x, 5), round(y, 5), tel, tp])
    print('시설유형 상위 :', types.most_common(40))
    seen, out = set(), []
    for r in rows:
        key = (r[0], round(r[2], 4), round(r[3], 4))
        if key in seen: continue
        seen.add(key); out.append(r)
    if len(out) < 500: raise SystemExit(f'{len(out)}곳뿐이라 저장 안 해요. 위 응답 머리와 시설유형을 확인해야 해요.')
    json.dump({'date': today.isoformat(), 'rows': out}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'저장 : {len(out):,}곳', collections.Counter(r[1] for r in out))

main()
