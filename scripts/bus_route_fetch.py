# 정류장마다 지나가는 버스 번호 모으기 (국토교통부 TAGO 버스노선정보)
#   도시별 노선 목록 → 노선별 경유 정류장 → "정류장번호 : 노선번호들" 표
#   결과 : data/life/src/busroutes.json.gz  → 생활 시설 모으기(auto)가 버스 칸 파일에 붙임
#   하루 호출 한도 안에서 이어 받기 (data/life/_route_prog.json) · 매달 3일에 새로 시작
import os, sys, json, gzip, time, datetime, urllib.request, urllib.parse, collections
import kr_relay  # noqa: F401  (해외 서버에서 정부 사이트를 받을 때 서울 중계소를 거침)
ROOT = os.path.join(os.path.dirname(__file__), '..')
KEY = os.environ.get('DATA_GO_KR_KEY', '')
BUDGET = int(os.environ.get('ROUTE_BUDGET', '9000'))
MINUTES = float(os.environ.get('ROUTE_MINUTES', '70'))   # 이 시간이 지나면 저장하고 다음 실행으로 (뒤 단계가 돌 시간 남기기)
T0 = time.time()
ARG = sys.argv[1] if len(sys.argv) > 1 else 'auto'
BASES = ['http://apis.data.go.kr/1613000/BusRouteInfoInqireService',    # https 는 접속(핸드셰이크)이 자주 늦어서 http 먼저
         'https://apis.data.go.kr/1613000/BusRouteInfoInqireService']
BASE = BASES[0]
BUSF = os.path.join(ROOT, 'data/life/src/bus.json.gz')
OUTF = os.path.join(ROOT, 'data/life/src/busroutes.json.gz')
PROG = os.path.join(ROOT, 'data/life/_route_prog.json')
TMP = os.path.join(ROOT, 'data/life/_route_tmp')   # 도시별로 끝난 결과 (다 받으면 지움)
calls = 0
class Stop(Exception): pass

def call(op, **p):
    global calls, BASE
    if calls >= BUDGET: raise Stop('오늘 호출 한도')
    if time.time() - T0 > MINUTES * 60: raise Stop(f'{MINUTES:.0f}분 지남')
    q = dict(serviceKey=KEY, _type='json', numOfRows=1000, pageNo=1); q.update(p)
    u = f'{BASE}/{op}?' + urllib.parse.urlencode(q, safe='%')
    for t in range(5):
        calls += 1; time.sleep(0.12)   # 너무 빨리 부르면 서버 세션이 모자라요(99)
        try:
            raw = urllib.request.urlopen(u, timeout=20).read().decode('utf-8', 'replace')
        except Exception as e:
            if '429' in str(e): raise Stop('429 한도 초과')
            if '403' in str(e) or '401' in str(e):
                body = e.read().decode('utf-8', 'replace')[:300].replace('\n', ' ') if hasattr(e, 'read') else ''
                print('  403 응답 내용 :', BASE.split('//')[0], body or '(없음)', flush=True)
                if BASE != BASES[-1]:
                    BASE = BASES[BASES.index(BASE) + 1]; print('  다른 주소로 다시 :', BASE, flush=True)
                    return call(op, **p)
                raise Stop('403 거절 : 마이페이지 활용신청에서 「버스노선정보」 승인 상태를 확인해 주세요')
            print('  재시도', op, e, flush=True); time.sleep(4 * (t + 1)); continue
        if not raw.lstrip().startswith('{'):
            if 'LIMITED' in raw or 'EXCEEDS' in raw: raise Stop('한도 초과')
            if 'SERVICE_KEY' in raw or 'NOT_REGISTERED' in raw or 'ACCESS_DENIED' in raw:
                raise SystemExit('키가 이 API에 아직 승인되지 않았어요 : ' + raw[:200])
            print('  이상한 응답', raw[:200], flush=True); time.sleep(3); continue
        d = json.loads(raw)['response']
        if d['header'].get('resultCode') not in ('00', '0'):
            # 99 '가용한 세션이 존재하지 않습니다' : 국토부 서버가 바쁨 → 조금 길게 쉬었다가
            busy = str(d['header'].get('resultCode')) == '99'
            print('  오류', d['header'], ('· 서버가 바빠서 ' + str(8 * (t + 1)) + '초 쉬어요') if busy else '', flush=True); time.sleep(8 * (t + 1) if busy else 2); continue
        it = (d.get('body') or {}).get('items') or {}
        it = it.get('item', []) if isinstance(it, dict) else []
        return it if isinstance(it, list) else [it], int((d.get('body') or {}).get('totalCount') or 0)
    raise Stop(f'{op} 응답을 다섯 번 다 못 받음')   # 빈 결과로 넘기지 않음 (도시를 끝낸 걸로 치지 않게)

def all_pages(op, **p):
    items, tot = call(op, **p); pg = 1
    while len(items) < tot:
        pg += 1; more, _ = call(op, pageNo=pg, **p)
        if not more: break
        items += more
    return items

def kind(tp):
    tp = tp or ''
    for k in ('좌석', '급행', '광역', '마을', '농어촌', '순환', '공항', '심야'):
        if k in tp: return k
    return ''

def main():
    if not KEY: raise SystemExit('DATA_GO_KR_KEY 가 없어요')
    stops = json.load(gzip.open(BUSF, 'rt', encoding='utf-8'))
    cities = sorted({r[4] for r in stops if len(r) > 4})
    prog = json.load(open(PROG, encoding='utf-8')) if os.path.exists(PROG) else None
    if prog and prog.get('v') != 2: prog = None; import shutil; shutil.rmtree(TMP, ignore_errors=True)   # 예전 방식 진행 기록은 버림
    today = datetime.date.today()
    if ARG == 'new' or (not prog and (not os.path.exists(OUTF) or today.day == 3)):
        prog = {'v': 2, 'started': today.isoformat(), 'done': [], 'cur': None}
        import shutil; shutil.rmtree(TMP, ignore_errors=True)
    if not prog: print('이어 받을 것도 없고 갱신일(매달 3일)도 아니에요. 끝.'); return
    os.makedirs(TMP, exist_ok=True)
    M = collections.defaultdict(set)
    if prog.get('cur'): M.update({k: set(v) for k, v in prog['cur'].get('map', {}).items()})
    def save():
        if prog.get('cur') is not None: prog['cur']['map'] = {k: sorted(v) for k, v in M.items()}
        json.dump(prog, open(PROG, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    try:
        for c in cities:
            if c in prog['done']: continue
            cur = prog['cur'] if prog['cur'] and prog['cur']['city'] == c else None
            if not cur:
                rs = all_pages('getRouteNoList', cityCode=c)
                cur = prog['cur'] = {'city': c, 'routes': [[r.get('routeid'), str(r.get('routeno', '')), kind(r.get('routetp'))] for r in rs if r.get('routeid')], 'i': 0}
                print(f'{c} 노선 {len(cur["routes"])}개', flush=True)
                if not cur['routes'] and not prog['done']: print('  첫 도시부터 노선이 0개예요. 응답 예시 :', rs[:1], flush=True)
            while cur['i'] < len(cur['routes']):
                rid, no, k = cur['routes'][cur['i']]
                for s in all_pages('getRouteAcctoThrghSttnList', cityCode=c, routeId=rid):
                    nid = s.get('nodeid')
                    if nid: M[nid].add((k + ' ' if k and k not in no else '') + no)
                cur['i'] += 1
                if cur['i'] % 50 == 0: save()
            json.dump({k: sorted(v) for k, v in M.items()}, open(os.path.join(TMP, f'{c}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            M.clear(); prog['done'].append(c); prog['cur'] = None; save()
    except Stop as e:
        save(); print(f'이번엔 여기까지 ({e}, 호출 {calls}번). 끝낸 도시 {len(prog["done"])}/{len(cities)}. 다음 실행에서 이어서 받아요.'); return
    A = collections.defaultdict(set)
    for f in os.listdir(TMP):
        for k, v in json.load(open(os.path.join(TMP, f), encoding='utf-8')).items(): A[k].update(v)
    out = {k: ' · '.join(sorted(v, key=lambda x: (len(x), x))) for k, v in A.items()}
    if len(out) < 1000: os.remove(PROG); raise SystemExit(f'노선이 붙은 정류장이 {len(out)}곳뿐이라 저장 안 해요. API 응답을 확인해야 해요.')
    json.dump(out, gzip.open(OUTF, 'wt', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    os.remove(PROG); import shutil; shutil.rmtree(TMP, ignore_errors=True)
    print(f'다 받았어요. 노선이 붙은 정류장 {len(out):,}곳 · 도시 {len(cities)}곳 · 호출 {calls}번')

main()
