# 지방 도시철도 시간표 모으기 (부산·대구·대전·광주·부산김해경전철)
#   국토교통부 TAGO 지하철정보 API (공공데이터포털, DATA_GO_KR_KEY 에 활용신청만 따로)
#   1) 역 이름으로 TAGO 역 ID 찾기 (getKwrdFndSubwaySttnList)
#   2) 역 ID마다 평일·토요일·일요일(공휴일) × 상행·하행 시간표 받기 (getSubwaySttnAcctoSchdulList)
#   → data/life/stt/역이름.json  (사이트가 지금 시각으로 '다음 열차 몇 분 뒤'를 계산해요 · 실시간 아님)
# 개발계정 하루 1,000번이라 SUBWAY_BUDGET(기본 900)번까지만 부르고, 남은 건 다음 실행 때 이어서 받아요 (_state.json).
import os, sys, json, re, time, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, os.path.dirname(__file__))
import kr_relay  # noqa: F401

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
BUDGET = int(os.environ.get('SUBWAY_BUDGET', '900'))
ROOT = os.path.join(os.path.dirname(__file__), '..', 'data', 'life')
OUT = os.path.join(ROOT, 'stt'); os.makedirs(OUT, exist_ok=True)
STF = os.path.join(OUT, '_state.json')
BASE = 'https://apis.data.go.kr/1613000/SubwayInfo/'   # 2026년 지금 주소 (예전 SubwayInfoService 아님)
CITY = re.compile(r'부산|대구|대전|광주|김해')
used = 0
shown = set()

def call(op, **p):
    global used
    if used >= BUDGET: raise StopIteration
    used += 1
    q = urllib.parse.urlencode({**p, '_type': 'json', 'numOfRows': p.get('numOfRows', 999), 'pageNo': 1})
    u = f'{BASE}{op}?serviceKey={KEY}&{q}'
    for i in range(3):
        try:
            with urllib.request.urlopen(u, timeout=40) as r: txt = r.read().decode('utf-8', 'replace')
            if op not in shown: shown.add(op); print(op, '첫 응답 :', txt[:400], flush=True)   # 응답 모양 확인용 (처음 한 번)
            d = json.loads(txt)
            global errs; errs = 0
            h = d.get('response', {}).get('header', {})
            if str(h.get('resultCode', '00')) not in ('00', '0000'): print('오류', op, h, flush=True); return []
            it = (d.get('response', {}).get('body', {}).get('items') or {})
            it = it.get('item', []) if isinstance(it, dict) else []
            return it if isinstance(it, list) else [it]
        except urllib.error.HTTPError as e:   # 400·404 같은 요청 오류는 다시 해도 같음 : 바로 그만
            body = ''
            try: body = e.read().decode('utf-8', 'replace')[:300]
            except Exception: pass
            print('요청 오류', op, e.code, body, flush=True); bad(); return []
        except Exception as e:
            print('다시', op, e, flush=True); time.sleep(2 + i * 3)
    bad(); return []

errs = 0
def bad():   # 연달아 5번 실패하면 주소나 인증이 잘못된 것 : 사용량을 아끼려고 멈춤
    global errs
    errs += 1
    if errs >= 5: print('연달아 실패해서 멈춰요. 로그의 요청 오류 내용을 확인해 주세요.', flush=True); raise StopIteration

# TAGO 역 ID 앞 글자로 도시를 가림 : MTRGJ…(광주) · MTRBGB…(부산김해경전철) 처럼 'MTR' 뒤 영문
PFX = [('BGB', '김해'), ('GH', '김해'), ('KH', '김해'), ('BS', '부산'), ('PS', '부산'), ('BU', '부산'), ('DG', '대구'), ('TG', '대구'), ('DJ', '대전'), ('TJ', '대전'), ('GJ', '광주'), ('KJ', '광주')]
unk = set()
def city_of(sid, rn):
    for c in ('부산김해', '김해', '부산', '대구', '대전', '광주'):
        if c in rn: return '김해' if '김해' in c else c
    m = re.match(r'MTR([A-Z]+)', sid)
    if m:
        for p, c in PFX:
            if m.group(1).startswith(p): return c
    return ''

def hhmm(v):
    s = re.sub(r'\D', '', str(v or ''))
    if len(s) < 4 or s in ('0000', '000000'): return ''
    s = s.zfill(6)[:4] if len(s) in (5, 6) else s[:4]
    return s

def main():
    if not KEY: print('DATA_GO_KR_KEY 가 없어요'); return
    st = json.load(open(STF, encoding='utf-8')) if os.path.exists(STF) else {'ids': {}, 'done': {}}
    sub = json.load(open(os.path.join(ROOT, 'subway.json'), encoding='utf-8'))
    names = {}
    for r in sub:
        if CITY.search(str(r[1])): names.setdefault(r[0], set()).update(re.findall(r'부산|대구|대전|광주|김해', str(r[1])))
    print(f'지방 도시철도 역 {len(names)}곳', flush=True)
    try:
        # 1) 역 ID 찾기
        for n, cities in names.items():
            if st['ids'].get(n): continue   # 못 찾은 역(빈 목록)은 다시 찾음
            kw = re.sub(r'\(.*?\)', '', n).replace('역', '').strip() or n
            got = []
            for x in call('GetKwrdFndSubwaySttnList', subwayStationName=kw):
                sid, rn = str(x.get('subwayStationId', '')), str(x.get('subwayRouteName', ''))
                c = city_of(sid, rn)
                if not c: unk.add(re.sub(r'^MTR([A-Z]+).*', r'\1', sid) + ':' + rn)
                if sid and c in cities: got.append([sid, c + ' ' + rn])   # TAGO 노선 이름엔 도시가 없음(예: '1호선') → '광주 1호선'으로
            st['ids'][n] = got
        # 2) 시간표 받기
        for n, ids in st['ids'].items():
            for sid, rn in ids:
                for day in ('01', '02', '03'):
                    for ud in ('U', 'D'):
                        k = f'{sid}|{day}|{ud}'
                        if k in st['done']: continue
                        rows = call('GetSubwaySttnAcctoSchdulList', subwayStationId=sid, dailyTypeCode=day, upDownTypeCode=ud)
                        tt = []
                        for x in rows:
                            # 이 역이 종착인 열차(도착만 하고 떠나지 않음 · depTime 0)는 뺌 : 탈 수 있는 열차만
                            if str(x.get('endSubwayStationId', '')) == str(sid): continue
                            t = hhmm(x.get('depTime'))
                            if t: tt.append([t, str(x.get('endSubwayStationNm', '') or '')])
                        tt.sort()
                        st['done'][k] = tt
    except StopIteration:
        print(f'오늘 몫({BUDGET}번)을 다 썼어요. 다음 실행 때 이어서 받아요.', flush=True)
    json.dump(st, open(STF, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    # 3) 역마다 파일로 : {"L":[{"ln":노선, "ud":"U", "d":{"1":["0530",...], ...}, "e":{"1":[목적지번호,...]}, "dn":[목적지 이름...]}]}
    made = 0
    for n, ids in st['ids'].items():
        L = []
        for sid, rn in ids:
            for ud in ('U', 'D'):
                d, e, dn = {}, {}, []
                for day, dk in (('01', '1'), ('02', '2'), ('03', '3')):
                    tt = st['done'].get(f'{sid}|{day}|{ud}')
                    if not tt: continue
                    me = re.sub(r'\(.*?\)|역$', '', n).strip()
                    tt = [q for q in tt if re.sub(r'\(.*?\)|역$', '', q[1]).strip() != me]   # 예전에 받은 것 중 이 역이 종착인 열차도 뺌
                    if not tt: continue
                    d[dk] = [t for t, _ in tt]
                    e[dk] = []
                    for _, to in tt:
                        if to not in dn: dn.append(to)
                        e[dk].append(dn.index(to))
                c = city_of(sid, rn); ln = rn if (not c or c in rn) else c + ' ' + rn   # 예전에 받은 것도 도시 이름을 붙임
                if d: L.append({'ln': ln, 'ud': ud, 'd': d, 'e': e, 'dn': dn})
        if L:
            json.dump({'L': L}, open(os.path.join(OUT, n + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); made += 1
    if unk: print('도시를 못 가린 역 ID 앞글자 :', sorted(unk)[:40], flush=True)
    left = sum(1 for ids in st['ids'].values() for sid, _ in ids for day in ('01', '02', '03') for ud in ('U', 'D') if f'{sid}|{day}|{ud}' not in st['done'])
    print(f'부른 횟수 {used} · 역 ID 찾은 곳 {sum(1 for v in st["ids"].values() if v)}/{len(names)} · 시간표 파일 {made}곳 · 남은 시간표 {left}개', flush=True)

main()
