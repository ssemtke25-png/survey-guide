# -*- coding: utf-8 -*-
# 실시간 눈·비 받기 (저장소 「wx」의 Actions 가 scripts/wx_loop.py 로 10분마다 돌림 → github.io/wx/*.json → 내땅 보이소가 읽음 · survey-guide 에서 손으로 돌리면 data/wx)
#   행정망에서도 보이게 : 화면은 github.io 의 json 만 읽고, 기상청은 여기(Actions)서만 부름
#   자료 : 기상청 API허브 (apihub.kma.go.kr) · 인증키는 GitHub 비밀값 KMA_HUB_KEY (로그·파일에 남기지 않음)
#   python scripts/wx_fetch.py          → 적설 + 비(AWS 매분 : 강수감지·60분·12시간·오늘 강수량) 받기
#     비 지점 위치는 적설 지점 목록(같은 번호의 AWS)을 씀 (지점정보 stn_inf 신청되면 넓힐 수 있음)
#   python scripts/wx_fetch.py probe    → 각 주소의 응답 앞부분을 data/wx/probe.txt 로 (열 순서 확인용 · 키는 지움)
import datetime, json, os, re, sys, time, urllib.parse, urllib.request

KEY = os.environ.get('KMA_HUB_KEY', '').strip()
RELAY = os.environ.get('RELAY_URL', '').strip().rstrip('/'); SECRET = os.environ.get('RELAY_SECRET', '').strip()
B = 'https://apihub.kma.go.kr/api/typ01'
OUT = os.environ.get('WX_OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'wx'); os.makedirs(OUT, exist_ok=True)
KST = datetime.timezone(datetime.timedelta(hours=9))
URLS = {
    'snowstn': '/url/stn_snow.php?stn=&mode=0',
    'snow':    '/url/kma_snow1.php?sd=tot&snow=2',
    'snow24':  '/url/kma_snow1.php?sd=24h&snow=2',
    'snow3':   '/url/kma_snow1.php?sd=3hr&snow=2',
    'snowday': '/url/kma_snow1.php?sd=day&snow=2',
    'awslst':  '/cgi-bin/url/nph-aws2_min_lst?stn=0&disp=0',
    'aws':     '/cgi-bin/url/nph-aws2_min?stn=0&disp=0',
    'awsh':    '/url/awsh.php?stn=0',
    'road':    '/url/road_stn_obs.php?stn=0',
}
if KEY: print(f'::add-mask::{KEY}')   # 혹시 찍혀도 *** 로

def hide(s): return s.replace(KEY, '(키)') if KEY else s

def text(l):   # 한 응답 안에 UTF-8 줄과 EUC-KR 줄이 섞여 와서 줄마다 따로 읽음
    for enc in ('utf-8', 'cp949'):
        try: return l.decode(enc)
        except UnicodeDecodeError: pass
    return l.decode('utf-8', 'replace')

T0 = time.time(); LIMIT = 240   # 기상청이 응답하지 않으면 4분 안에 그만두고 다음 차례에 다시
def get(path, help='0', tries=4):   # 될 때는 1초 안에 옴 → 짧게 기다리고 여러 번 물어봄
    url = f"{B}{path}{'&' if '?' in path else '?'}help={help}&authKey={urllib.parse.quote(KEY)}"
    last = None
    for t in range(tries):
        if time.time() - T0 > LIMIT: raise RuntimeError(f'시간 초과로 그만둠 {path.split("?")[0]} : {hide(str(last))[:80]}')
        for via in ('direct', 'relay'):
            if via == 'relay' and not (RELAY and SECRET): continue
            try:
                req = urllib.request.Request(url if via == 'direct' else RELAY + '?u=' + urllib.parse.quote(url, safe=''),
                                             headers={'User-Agent': 'Mozilla/5.0 (naeddang-boiso wx bot)', **({'x-relay-secret': SECRET} if via == 'relay' else {})})
                with urllib.request.urlopen(req, timeout=9) as r: b = r.read()
                return hide('\n'.join(text(l) for l in b.split(b'\n')))
            except Exception as e: last = e
        time.sleep(1 + t)
    raise RuntimeError(f'받기 실패 {path.split("?")[0]} : {hide(str(last))[:120]}')

def rows(t):   # '#' 머리말을 뺀 값 줄 (쉼표 또는 빈칸, 끝의 '=' 버림)
    out = []
    for l in t.splitlines():
        l = l.strip()
        if not l or l.startswith('#'): continue
        l = re.sub(r',?\s*=\s*$', '', l)
        out.append([x.strip() for x in (l.split(',') if ',' in l else l.split())])
    return out

def num(v):
    try:
        n = float(v); return None if n <= -9 else n
    except (TypeError, ValueError): return None

def probe():
    parts = []
    for k, p in URLS.items():
        try: t = get(p, help='1')
        except Exception as e: t = f'(못 받음) {e}'
        parts.append(f'===== {k}  {p.split("?")[0]} =====\n' + '\n'.join(t.splitlines()[:40]))
        print(k, '받음' if not t.startswith('(못') else t[:80])
    open(os.path.join(OUT, 'probe.txt'), 'w', encoding='utf-8').write('\n\n'.join(parts) + '\n')

GB = lambda s: s['law'].startswith('47')   # 경상북도
def save(name, d):
    json.dump(d, open(os.path.join(OUT, name + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
def load(name):
    try: return json.load(open(os.path.join(OUT, name + '.json'), encoding='utf-8'))
    except Exception: return None
def real(v):   # 기온처럼 -9 아래도 있는 값 (-50 아래는 관측 없음)
    try: n = float(v); return None if n < -50 else n
    except (TypeError, ValueError): return None

def guess(t, old):   # 지점 목록을 못 받은 날 : 적설 응답에 있는 이름·경위도를 쓰고, 시군구는 지도 경계(data/sgg.geojson)로 찾음 (저장은 안 함 → 다음에 다시 받음)
    F = []
    for f in json.load(open(os.environ.get('WX_GEO') or os.path.join(OUT, '..', 'sgg.geojson'), encoding='utf-8'))['features']:
        g = f['geometry']; P = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        for pg in P:
            r = pg[0]; X = [q[0] for q in r]; Y = [q[1] for q in r]; F.append((min(X), max(X), min(Y), max(Y), r, f['properties']['c']))
    def inside(x, y, r):
        c = False; j = len(r) - 1
        for i in range(len(r)):
            if (r[i][1] > y) != (r[j][1] > y) and x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]: c = not c
            j = i
        return c
    def code(x, y):
        for a in F:
            if a[0] <= x <= a[1] and a[2] <= y <= a[3] and inside(x, y, a[4]): return a[5]
        near = min(F, key=lambda a: min((q[0] - x) ** 2 + (q[1] - y) ** 2 for q in a[4]))   # 바닷가·섬은 가장 가까운 경계
        return near[5]
    S = dict(old['S']) if old else {}
    for r in rows(t):
        if len(r) > 6 and r[1] not in S and num(r[3]) and num(r[4]):
            x, y = num(r[3]), num(r[4]); c = code(x, y)
            if old and c.startswith('47'): continue   # 경북 지점은 이미 다 알고 있음 (경계 근처를 잘못 넣지 않게)
            S[r[1]] = {'stn': r[1], 'lon': x, 'lat': y, 'name': r[2], 'law': c + '00000', 'sp': None, 'ht': None}
    return S

def stations(snowtxt):   # 전국 적설 지점 (거의 안 바뀌어서 하루 한 번만 새로 받음 · 못 받으면 저장해 둔 것)
    day = datetime.datetime.now(KST).strftime('%Y%m%d'); old = load('stn')
    if not old or all(GB(x) for x in old['S'].values()):   # 처음 : 앞서 받아 둔 snow.json 의 지점(경북)을 씀
        q = load('snow'); old = q and {'day': '', 'S': {x['stn']: {k: x.get(k) for k in ('stn', 'lon', 'lat', 'name', 'law', 'sp', 'ht')} for x in q['list']}}
    if old and old.get('day') == day and any(not GB(x) for x in old['S'].values()): return old['S']
    nat = old and any(not GB(x) for x in old['S'].values())
    try: st = get(URLS['snowstn'], tries=2 if nat else 4)
    except Exception:
        if nat: print('지점 목록은 저장해 둔 것을 씀'); return old['S']
        print('지점 목록을 못 받아 적설 응답의 위치로 대신함'); return guess(snowtxt, old)
    S = {}
    for r in rows(st):   # STN_ID, LON, LAT, STN_SP, HT, STN_AD, STN_KO, FCT_ID, LAW_ID
        law = next((x for x in r if re.fullmatch(r'\d{10}', x)), '')
        han = [x for x in r if re.search(r'[가-힣]', x)]
        if law and num(r[1]) and num(r[2]): S[r[0]] = {'stn': r[0], 'lon': num(r[1]), 'lat': num(r[2]), 'name': han[0] if han else r[0], 'law': law, 'sp': r[3], 'ht': num(r[4])}
    if not S: return old['S'] if old else S
    save('stn', {'day': day, 'S': S}); return S

def take(t):   # TM, STN_ID, STN_KO, LON, LAT, STN_SP, SD (2026-12-22 실제 응답으로 확인)
    o, tm = {}, ''
    for r in rows(t):
        if len(r) > 6: o[r[1]] = num(r[6]); tm = max(tm, r[0])
    return o, tm

# 파일 : 이름.json = 경북 (처음 화면) · 이름_all.json = 전국 (「전국」을 눌렀을 때만 받음)
def snow():
    t = get(URLS['snow']); S = stations(t); A, tm = take(t); prev = load('snow_all') or load('snow') or {}; prev = {x['stn']: x for x in prev.get('list', [])} if prev.get('tm') == tm else {}
    if not S or all(v is None for v in A.values()): raise RuntimeError('적설 값이 비어 있어서 저장하지 않음 (앞 자료 그대로 둠)')
    def more(k, f):   # 덧붙이는 값 : 못 받으면 같은 시각에 앞서 받아 둔 값을 씀
        try: return take(get(URLS[k], tries=3))[0]
        except Exception as e: print(k, '못 받음 :', hide(str(e))[:80]); return {q: x.get(f) for q, x in prev.items()}
    C, E3, ED = more('snow24', 'sd24'), more('snow3', 'sd3'), more('snowday', 'sdday')
    lst = sorted([dict(s, sd=A.get(k), sd24=C.get(k), sd3=E3.get(k), sdday=ED.get(k)) for k, s in S.items() if k in A], key=lambda x: -(x['sd'] or 0))
    src = '기상청 API허브 적설관측(kma_snow1 · stn_snow)'; gb = [x for x in lst if GB(x)]; nat = len(lst) > len(gb)
    save('snow', {'tm': tm, 'src': src, 'list': gb})
    if nat: save('snow_all', {'tm': tm, 'src': src, 'list': lst})
    for nm, L in (('경북', gb),) + ((('전국', lst),) if nat else ()):
        h = [x for x in L if x['sd']]
        print(f"적설 {tm} · {nm} {len(L)}곳 · 눈 쌓인 곳 {len(h)}곳" + (f" · 최고 {h[0]['name']} {h[0]['sd']}cm" if h else ''))
    rt = rain(S)
    # 지금 값을 다 저장한 뒤에 지난 시각을 채움 (기상청이 느리면 다음 실행 때 이어서)
    def past(t): o, got = take(get(f"{URLS['snow']}&tm={t}", tries=1)); return {k: [v] for k, v in o.items()}, got
    fill('snow_hist', ['v'], S, tm, 48, {k: [v] for k, v in A.items()}, past, 110)
    if rt: fill('aws_hist', ['ta', 'r1'], S, rt[:10] + '00', 25, None, awsh, 200)

def awsh(t):   # AWS 시간자료 : TM STN TA WD WS RN_DAY RN_HR1 HM PA PS
    q = [r for r in rows(get(f"{URLS['awsh']}&tm={t}", tries=1)) if len(r) > 6]
    return {r[1]: [real(r[2]), real(r[6])] for r in q}, q[0][0] if q else ''

def fill(name, F, S, tm, H, now, ask, until):   # 지점별 지난 값 (한 시간마다 H시각) : 빠진 시각만 기상청에 다시 물어 채움
    V = {}; nat = any(not GB(s) for s in S.values()); some = lambda o: any(x[0] is not None for x in o.values())
    for nm in (name, name + '_all'):
        d = load(nm)
        if not d: continue
        for i, t in enumerate(d['tm']):
            o = V.setdefault(t, {})
            for k in d.get('zero', []): o[k] = [0.0] * len(F)
            for k in d[F[0]]: o[k] = [d[f][k][i] for f in F]
    if now: V[tm] = now
    full = lambda t: t in V and some(V[t]) and (not nat or some({k: x for k, x in V[t].items() if k in S and not GB(S[k])}))
    t0 = datetime.datetime.strptime(tm[:10], '%Y%m%d%H'); want = [(t0 - datetime.timedelta(hours=h)).strftime('%Y%m%d%H00') for h in range(H)]; n = bad = 0
    for t in want:
        if full(t): continue
        if time.time() - T0 > until or bad > 5: break
        time.sleep(.3)
        try: o, got = ask(t)
        except Exception as e: bad += 1; print(f'{t} 다음에 다시 :', hide(str(e))[:80]); continue
        if o and got[:10] == t[:10]: V[t] = {**V.get(t, {}), **o}; n += 1
        elif t != want[0]: bad += 1   # 지금 시각은 아직 안 나왔을 수 있음
    ts = sorted(t for t in V if t >= want[-1] and some(V[t]))
    if not ts: return
    for nm, keep in ((name, GB),) + (((name + '_all', lambda s: True),) if nat else ()):
        d = {'tm': ts, **{f: {} for f in F}}; zero = []
        for k, s in S.items():
            if not keep(s): continue
            c = [V[t].get(k) or [None] * len(F) for t in ts]
            if nm.endswith('_all') and len(F) == 1 and all(x[0] == 0 for x in c): zero.append(k); continue   # 내내 0 인 곳은 번호만 (파일 줄이기)
            for j, f in enumerate(F): d[f][k] = [x[j] for x in c]
        if zero: d['zero'] = zero
        save(nm, d)
    print(f'{name} : {H}시각 중 {len(ts)}시각 있음 (이번에 채운 {n})')

# 강수감지(RE)는 비어 오는 지점이 많아서(-99.9) 최근 15분 강수량이 있으면 '지금 내림'으로 봄
def rain(S):   # AWS 매분자료 : 0 TM 1 STN 2 WD1 3 WS1 4 WDS 5 WSS 6 WD10 7 WS10 8 TA 9 RE 10 RN-15m 11 RN-60m 12 RN-12H 13 RN-DAY 14 HM 15 PA 16 PS 17 TD
    try: t = get(URLS['aws'])
    except Exception as e: print('비 못 받음 :', hide(str(e))); return ''
    try: gt = {q[1]: q for q in rows(get(URLS['awslst'], tries=3)) if len(q) > 6}   # TM STN TA HM TD TG(초상온도) TS(지면온도)
    except Exception as e: gt = {}; print('지면온도 못 받음 :', hide(str(e))[:80])
    out, tm = [], ''
    for r in rows(t):
        if len(r) < 18 or r[1] not in S: continue
        g = [real(x) for x in r]; e = gt.get(r[1], []); s = S[r[1]]; tm = max(tm, r[0])
        out.append({**{k: s[k] for k in ('stn', 'name', 'lon', 'lat', 'law')}, 're': 1 if g[9] == 1 or (g[10] or 0) > 0 else 0, 'r15': g[10], 'r60': g[11], 'r12': g[12], 'rday': g[13], 'ta': g[8],
                    'wd': g[6], 'ws': g[7], 'wss': g[5], 'hm': g[14], 'ps': g[16], 'td': g[17], 'tg': real(e[5]) if e else None, 'ts': real(e[6]) if e else None})
    if not out: print('비 : 지점과 맞는 AWS 번호가 없어요'); return ''
    src = '기상청 API허브 AWS 매분자료(nph-aws2_min)'; gb = [x for x in out if GB(x)]
    save('rain', {'tm': tm, 'src': src, 'list': gb})
    if len(out) > len(gb): save('rain_all', {'tm': tm, 'src': src, 'list': out})
    for nm, L in (('경북', gb), ('전국', out)): print(f"비 {tm} · {nm} {len(L)}곳 · 1시간 비 온 곳 {sum((x['r60'] or 0) > 0 for x in L)}곳 · 지금 내리는 곳 {sum(x['re'] for x in L)}곳")
    return tm

if __name__ == '__main__':
    if not KEY: sys.exit('KMA_HUB_KEY 비밀값이 없어요')
    if len(sys.argv) > 1 and sys.argv[1] == 'probe': probe()
    else:
        try: snow()
        except Exception as e: print('이번에는 못 받음 (앞 자료 그대로 둠 · 다음 차례에 다시) :', hide(str(e)))
