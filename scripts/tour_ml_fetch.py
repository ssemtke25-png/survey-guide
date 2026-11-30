# 외국어 관광지 모으기 (한국관광공사_영문·일문 관광정보서비스_GW, 공공데이터포털)
#   국문 수집(tour_fetch.py)과 따로 돎 · 언어마다 하루 한도(개발계정 1,000번)가 따로라 서로 안 겹침
#
# 사용법
#   python scripts/tour_ml_fetch.py            ← 언어마다 : 목록이 오래됐으면(25일) 다시 받고, 소개글은 한도 안에서 조금씩 (경북 먼저)
#   python scripts/tour_ml_fetch.py list       ← 목록을 지금 다시 받기
#   TOUR_LANGS=en,ja,zh 처럼 언어를 고를 수 있음 (기본 en,ja,zh,zt)
#
# 결과 (언어마다 : en 영어 · ja 일본어 · zh 중국어 간체 · zt 중국어 번체)
#   data/tour/{언어}/all.json            ← 전체 목록 + 소개글 (다음 실행이 이어서 씀)
#   data/tour/{언어}/g/{위도}_{경도}.json ← 사이트용 0.1도 칸 파일 : [번호, 이름, 종류(국문 코드), 경도, 위도, 사진, 주소, 소개, 홈페이지, 전화, 같은 곳의 국문 번호]
#   * 외국어판은 관광지 번호가 국문과 달라서, 같은 종류·80m 안의 국문 관광지를 찾아 '국문 번호'로 이어 둠 (화면에서 언어를 바꿀 때 씀)
import os, sys, json, time, datetime, glob, re, math, urllib.request, urllib.parse

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
ARG = sys.argv[1] if len(sys.argv) > 1 else 'auto'
SERVICES = {'en': 'EngService2', 'ja': 'JpnService2', 'zh': 'ChsService2', 'zt': 'ChtService2'}   # zh 중국어 간체 · zt 중국어 번체
LANGS = [l for l in os.environ.get('TOUR_LANGS', 'en,ja,zh,zt').replace(' ', '').split(',') if l in SERVICES]
BUDGET = int(os.environ.get('TOUR_ML_BUDGET', '950'))     # 언어마다 이번 실행에서 쓸 호출 수 (개발계정 하루 1,000번 안쪽)
MINUTES = float(os.environ.get('TOUR_ML_MINUTES', '25'))  # 언어마다 이만큼 돌면 받은 데까지 저장
# 외국어판 종류 코드 → 국문 코드 (관광지 76→12 · 문화시설 78→14 · 레포츠 75→28 · 음식점 82→39)
TYPES = {'76': '12', '78': '14', '75': '28', '82': '39'}
ROOT = os.path.join(os.path.dirname(__file__), '..', 'data', 'tour')

class OutOfBudget(Exception): pass

class Api:
    def __init__(self, lang):
        self.lang, self.base, self.calls, self.t0, self.first = lang, f'https://apis.data.go.kr/B551011/{SERVICES[lang]}', 0, time.time(), True
    def call(self, op, **params):
        if self.calls >= BUDGET: raise OutOfBudget('이번 실행 몫을 다 씀')
        if time.time() - self.t0 > MINUTES * 60: raise OutOfBudget(f'{MINUTES:.0f}분이 지남')
        q = {'serviceKey': KEY, 'MobileOS': 'ETC', 'MobileApp': 'naeddang', '_type': 'json'}; q.update(params)
        url = f'{self.base}/{op}2?' + urllib.parse.urlencode(q)
        for t in range(4):
            try:
                self.calls += 1
                with urllib.request.urlopen(url, timeout=30) as r: txt = r.read().decode('utf-8', 'replace'); break
            except Exception as e:
                if getattr(e, 'code', None) == 429: raise OutOfBudget('오늘 호출 한도(429)')
                body = ''
                try: body = e.read().decode('utf-8', 'replace')[:200]
                except Exception: pass
                if 'LIMITED' in body or 'EXCEEDS' in body: raise OutOfBudget('오늘 호출 한도')
                if getattr(e, 'code', 0) and 400 <= e.code < 500:
                    raise SystemExit(f'[{self.lang}] {op} HTTP {e.code} (활용신청·키 확인) {re.sub(r"<[^>]+>", " ", body)}')
                print(f'  [{self.lang}] 재시도', op, e, flush=True); time.sleep(3 + 5 * t)
        else: raise OutOfBudget(f'{op} 응답이 계속 없음')
        if self.first: print(f'[{self.lang}] 첫 응답 예시:', txt[:400], flush=True); self.first = False
        try: d = json.loads(txt)
        except ValueError:
            if 'LIMITED' in txt or 'EXCEEDS' in txt: raise OutOfBudget('오늘 호출 한도')
            if 'SERVICE_KEY' in txt or 'ACCESS_DENIED' in txt or 'PERMISSION' in txt:
                raise SystemExit(f'[{self.lang}] 활용신청·인증키 확인 : {txt[:300]}')
            if op == 'detailCommon': raise OutOfBudget(f'소개글 응답 이상 {txt[:150]}')
            raise SystemExit(f'[{self.lang}] {op} 응답이 JSON이 아니에요 : {txt[:300]}')
        h = d.get('response', {}).get('header', {})
        if h.get('resultCode') not in ('0000', '00'):
            if h.get('resultCode') == '22': raise OutOfBudget('오늘 호출 한도(22)')
            if op == 'detailCommon': raise OutOfBudget(f'소개글 오류 {h}')
            raise SystemExit(f'[{self.lang}] {op} 오류 {h.get("resultCode")} {h.get("resultMsg")}')
        b = d['response'].get('body', {}); it = (b.get('items') or {})
        it = it.get('item', []) if isinstance(it, dict) else []
        return (it if isinstance(it, list) else [it]), int(b.get('totalCount') or 0)

def https(u): return re.sub(r'^http://', 'https://', u or '')
def clean(s):
    s = re.sub(r'<br\s*/?>', ' ', s or '', flags=re.I); s = re.sub(r'<[^>]+>', '', s)
    return re.sub(r'\s+', ' ', s).strip()
def homepage(h):
    h = h or ''
    m = re.search(r'href=["\']?(https?://[^"\'\s>]+)', h, re.I) or re.search(r'(https?://[^\s<"\']+)', h)
    if m: return m.group(1).strip()
    m = re.search(r'\b(www\.[^\s<"\']+)', h)
    return ('http://' + m.group(1).strip()) if m else ''

GB_ADDR = re.compile(r'Gyeongsangbuk|Gyeongbuk|慶尚北道|慶尙北道|庆尚北道|경상북도', re.I)
def is_gb(x):
    # 경북 : 법정동 시도 코드 47 (새 판) · 예전 지역 코드 35 · 둘 다 비어 있으면 주소로 (영문판은 지역 코드가 빈 채로 오기도 함)
    return (str(x.get('lDongRegnCd') or '') == '47' or str(x.get('areacode') or '') == '35'
            or bool(GB_ADDR.search(f"{x.get('addr1') or ''} {x.get('addr2') or ''}")))
def gbv(v): return bool(v.get('gb')) or bool(GB_ADDR.search(v.get('a', '')))   # 저장된 곳도 주소로 다시 확인

def fetch_list(api, db):
    seen = set()
    for fty, kty in TYPES.items():
        page = got = 0
        while True:
            page += 1
            items, total = api.call('areaBasedList', contentTypeId=fty, numOfRows=1000, pageNo=page, arrange='C')
            for x in items:
                cid = str(x.get('contentid'))
                try: lon, lat = float(x.get('mapx') or 0), float(x.get('mapy') or 0)
                except ValueError: continue
                if not (124 < lon < 132 and 33 < lat < 39): continue
                old = db.get(cid, {}); same = old.get('m') == x.get('modifiedtime', '')
                db[cid] = {'t': (x.get('title') or '').strip(), 'ty': kty, 'a': (x.get('addr1') or '').strip(),
                           'x': round(lon, 6), 'y': round(lat, 6), 'img': https(x.get('firstimage2') or x.get('firstimage')),
                           'tel': (x.get('tel') or '').strip(), 'm': x.get('modifiedtime', ''), 'gb': 1 if is_gb(x) else 0,
                           'o': old.get('o', '') if same else '', 'hp': old.get('hp', '') if same else '', 'od': old.get('od', 0) if same else 0}
                seen.add(cid)
            got += len(items); print(f'  [{api.lang}] 종류 {fty} {page}쪽 {len(items)}건 · 누적 {got} / 전체 {total}', flush=True)
            if got >= total or not items: break
            time.sleep(0.2)
    for cid in [c for c in db if c not in seen]: del db[cid]

def fill_overview(api, db):
    # 경북 먼저 → 사진 있는 곳 먼저 → 관광지·문화시설·레포츠·음식점 차례
    rank = {'12': 0, '14': 1, '28': 1, '39': 2}
    todo = sorted([c for c, v in db.items() if not v.get('od')], key=lambda c: (not gbv(db[c]), not db[c]['img'], rank.get(db[c]['ty'], 3)))
    n = 0
    try:
        for cid in todo:
            items, _ = api.call('detailCommon', contentId=cid)
            v = db[cid]; o = clean(items[0].get('overview', '')) if items else ''
            v['hp'] = homepage(items[0].get('homepage', '')) if items else ''
            v['o'] = o[:600] + ('…' if len(o) > 600 else ''); v['od'] = 1; n += 1
            time.sleep(0.1)
    finally:
        fill_overview.n = n
    return n

def korean_index():
    # 국문 관광지 : 같은 곳 잇기용 (종류별 0.01도 칸)
    p = os.path.join(ROOT, 'all.json')
    if not os.path.exists(p): return {}
    idx = {}
    for cid, v in json.load(open(p, encoding='utf-8')).get('items', {}).items():
        idx.setdefault((v['ty'], int(v['y'] * 100), int(v['x'] * 100)), []).append((cid, v['x'], v['y']))
    return idx

def link_korean(db, idx):
    if not idx: return 0
    k = math.cos(math.radians(36)); linked = 0
    for v in db.values():
        best, bd = '', 80.0
        cy, cx = int(v['y'] * 100), int(v['x'] * 100)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                for cid, x, y in idx.get((v['ty'], cy + dy, cx + dx), []):
                    d = math.hypot((x - v['x']) * 111320 * k, (y - v['y']) * 110950)
                    if d < bd: best, bd = cid, d
        v['k'] = best; linked += bool(best)
    return linked

def write_grid(out, db):
    gdir = os.path.join(out, 'g'); os.makedirs(gdir, exist_ok=True)
    cells = {}
    for cid, v in db.items():
        cells.setdefault(f'{int(v["y"] * 10)}_{int(v["x"] * 10)}', []).append(
            [cid, v['t'], v['ty'], v['x'], v['y'], v['img'], v['a'], v.get('o', ''), v.get('hp', ''), v.get('tel', ''), v.get('k', '')])
    changed = 0
    for k, rows in cells.items():
        body = json.dumps(rows, ensure_ascii=False, separators=(',', ':')); p = os.path.join(gdir, f'{k}.json')
        if os.path.exists(p) and open(p, encoding='utf-8').read() == body: continue
        open(p, 'w', encoding='utf-8').write(body); changed += 1
    for p in glob.glob(os.path.join(gdir, '*.json')):
        if os.path.basename(p)[:-5] not in cells: os.remove(p); changed += 1
    return len(cells), changed

def run(lang, kidx):
    out = os.path.join(ROOT, lang); os.makedirs(out, exist_ok=True); allp = os.path.join(out, 'all.json')
    st = json.load(open(allp, encoding='utf-8')) if os.path.exists(allp) else {'listed': '', 'items': {}}
    db = st['items']; api = Api(lang); filled = 0; why = ''
    try:
        stale = not st.get('listed') or (datetime.date.today() - datetime.date.fromisoformat(st['listed'])).days >= 25
        if ARG == 'list' or stale:
            fetch_list(api, db); st['listed'] = datetime.date.today().isoformat()
        filled = fill_overview(api, db)
    except OutOfBudget as e:
        filled = getattr(fill_overview, 'n', 0); why = str(e)
    linked = link_korean(db, kidx)
    st['updated'] = datetime.date.today().isoformat()
    json.dump(st, open(allp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    cells, changed = write_grid(out, db)
    gb = [v for v in db.values() if gbv(v)]
    print(f'[{lang}] 관광지 {len(db):,}곳 (경북 {len(gb):,}곳) · 이번에 소개글 {filled}건 · 남은 소개글 경북 {sum(1 for v in gb if not v.get("od")):,}곳 / 전체 {sum(1 for v in db.values() if not v.get("od")):,}곳'
          f' · 국문과 이어진 곳 {linked:,} · 칸 {cells}개(바뀐 칸 {changed}) · 호출 {api.calls}번' + (f' · 멈춘 이유 : {why}' if why else ''), flush=True)

def main():
    if not KEY: raise SystemExit('DATA_GO_KR_KEY 가 없어요')
    kidx = korean_index(); bad = []
    for lang in LANGS:
        try: run(lang, kidx)
        except SystemExit as e: print(e, flush=True); bad.append(lang)   # 한 언어가 막혀도 다른 언어는 계속
    if bad and len(bad) == len(LANGS): raise SystemExit('모든 언어가 막혔어요 : ' + ', '.join(bad))

main()
