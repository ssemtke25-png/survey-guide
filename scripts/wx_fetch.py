# -*- coding: utf-8 -*-
# 실시간 눈·비 받기 (GitHub Actions 가 30분마다 돌림 → data/wx/*.json → 내땅 보이소가 github.io 에서 읽음)
#   행정망에서도 보이게 : 화면은 github.io 의 json 만 읽고, 기상청은 여기(Actions)서만 부름
#   자료 : 기상청 API허브 (apihub.kma.go.kr) · 인증키는 GitHub 비밀값 KMA_HUB_KEY (로그·파일에 남기지 않음)
#   python scripts/wx_fetch.py          → 적설 + 비(AWS 매분 : 강수감지·60분·12시간·오늘 강수량) 받기
#     비 지점 위치는 적설 지점 목록(같은 번호의 AWS)을 씀 (지점정보 stn_inf 신청되면 넓힐 수 있음)
#   python scripts/wx_fetch.py probe    → 각 주소의 응답 앞부분을 data/wx/probe.txt 로 (열 순서 확인용 · 키는 지움)
import datetime, json, os, re, sys, time, urllib.parse, urllib.request

KEY = os.environ.get('KMA_HUB_KEY', '').strip()
RELAY = os.environ.get('RELAY_URL', '').strip().rstrip('/'); SECRET = os.environ.get('RELAY_SECRET', '').strip()
B = 'https://apihub.kma.go.kr/api/typ01'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'wx'); os.makedirs(OUT, exist_ok=True)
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

T0 = time.time(); LIMIT = 240   # 기상청이 응답하지 않으면 4분 안에 그만두고 다음 차례(30분 뒤)에 다시
def get(path, help='0', tries=3):
    url = f"{B}{path}{'&' if '?' in path else '?'}help={help}&authKey={urllib.parse.quote(KEY)}"
    last = None
    for t in range(tries):
        if time.time() - T0 > LIMIT: raise RuntimeError(f'시간 초과로 그만둠 {path.split("?")[0]} : {hide(str(last))[:80]}')
        for via in ('direct', 'relay'):
            if via == 'relay' and not (RELAY and SECRET): continue
            try:
                req = urllib.request.Request(url if via == 'direct' else RELAY + '?u=' + urllib.parse.quote(url, safe=''),
                                             headers={'User-Agent': 'Mozilla/5.0 (naeddang-boiso wx bot)', **({'x-relay-secret': SECRET} if via == 'relay' else {})})
                with urllib.request.urlopen(req, timeout=20) as r: b = r.read()
                for enc in ('utf-8', 'euc-kr', 'cp949'):
                    try: return hide(b.decode(enc))
                    except UnicodeDecodeError: pass
                return hide(b.decode('utf-8', 'replace'))
            except Exception as e: last = e
        time.sleep(3 + 5 * t)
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

def stations():   # 전국 적설 지점 (거의 안 바뀌어서 하루 한 번만 새로 받음 · 못 받으면 저장해 둔 것)
    day = datetime.datetime.now(KST).strftime('%Y%m%d'); old = load('stn')
    if not old:   # 처음 : 앞서 받아 둔 snow.json 의 지점(경북)을 씀
        q = load('snow'); old = q and {'day': '', 'S': {x['stn']: {k: x.get(k) for k in ('stn', 'lon', 'lat', 'name', 'law', 'sp', 'ht')} for x in q['list']}}
    if old and old.get('day') == day and any(not GB(x) for x in old['S'].values()): return old['S']
    try: st = get(URLS['snowstn'], tries=1 if old else 3)
    except Exception:
        if old: print('지점 목록은 저장해 둔 것을 씀'); return old['S']
        raise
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
    S = stations(); A, tm = take(get(URLS['snow']))
    if not S or all(v is None for v in A.values()): raise RuntimeError('적설 값이 비어 있어서 저장하지 않음 (앞 자료 그대로 둠)')
    def more(k):   # 덧붙이는 값 : 못 받아도 나머지는 저장
        try: return take(get(URLS[k], tries=1))[0]
        except Exception as e: print(k, '못 받음 :', hide(str(e))[:80]); return {}
    C, E3, ED = more('snow24'), more('snow3'), more('snowday')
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
        if time.time() - T0 > until or bad > 1: break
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
    try: gt = {q[1]: q for q in rows(get(URLS['awslst'], tries=1)) if len(q) > 6}   # TM STN TA HM TD TG(초상온도) TS(지면온도)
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
        except Exception as e: print('이번에는 못 받음 (앞 자료 그대로 둠 · 30분 뒤 다시) :', hide(str(e)))
