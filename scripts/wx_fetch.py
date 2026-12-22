# -*- coding: utf-8 -*-
# 실시간 눈·비 받기 (GitHub Actions 가 30분마다 돌림 → data/wx/*.json → 내땅 보이소가 github.io 에서 읽음)
#   행정망에서도 보이게 : 화면은 github.io 의 json 만 읽고, 기상청은 여기(Actions)서만 부름
#   자료 : 기상청 API허브 (apihub.kma.go.kr) · 인증키는 GitHub 비밀값 KMA_HUB_KEY (로그·파일에 남기지 않음)
#   python scripts/wx_fetch.py          → 적설 + 비(AWS 매분 : 강수감지·60분·12시간·오늘 강수량) 받기
#     비 지점 위치는 적설 지점 목록(같은 번호의 AWS)을 씀 → 경북 69곳 남짓 (지점정보 stn_inf 신청되면 넓힐 수 있음)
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

def cols(t):   # 머리말 중 열 이름 줄
    hs = [re.sub(r'^#\s*', '', l).strip() for l in t.splitlines() if l.startswith('#')]
    hs = [h for h in hs if re.search(r'STN', h, re.I) and not re.search(r'[가-힣]{3,}', h)]
    return max(hs, key=lambda h: len(re.split(r'[\s,]+', h)), default='').upper().replace('STN ID', 'STN_ID').replace('STN KO', 'STN_KO').split()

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

def stations():   # 경북 적설 지점 (거의 안 바뀌어서 하루 한 번만 새로 받음 · 못 받으면 저장해 둔 것)
    p = os.path.join(OUT, 'stn.json'); day = datetime.datetime.now(KST).strftime('%Y%m%d')
    try: old = json.load(open(p, encoding='utf-8'))
    except Exception:   # 처음 : 앞서 받아 둔 snow.json 의 지점을 씀
        try: old = {'day': '', 'S': {x['stn']: {k: x.get(k) for k in ('stn', 'lon', 'lat', 'name', 'addr', 'law', 'sp', 'ht')} for x in json.load(open(os.path.join(OUT, 'snow.json'), encoding='utf-8'))['list']}}
        except Exception: old = None
    if old and old.get('day') == day and all('ht' in x for x in old['S'].values()): return old['S']
    try: st = get(URLS['snowstn'], tries=1 if old else 3)
    except Exception as e:
        if old: print('지점 목록은 저장해 둔 것을 씀'); return old['S']
        raise
    S = {}
    for r in rows(st):   # STN_ID, LON, LAT, STN_SP, HT, STN_KO, STN_AD..., FCT_ID, LAW_ID
        law = next((x for x in r if re.fullmatch(r'\d{10}', x)), '')
        if not law.startswith('47'): continue   # 경상북도
        han = [x for x in r if re.search(r'[가-힣]', x)]
        S[r[0]] = {'stn': r[0], 'lon': num(r[1]), 'lat': num(r[2]), 'name': han[0] if han else r[0], 'addr': ' '.join(han[1:]), 'law': law, 'sp': r[3], 'ht': num(r[4])}
    if not S: return old['S'] if old else S
    json.dump({'day': day, 'S': S}, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return S

def history(S, tm, A, ask):   # 지점별 최근 48시간 적설 (한 시간마다) · 빠진 시각은 기상청에 다시 물어 채움
    hp = os.path.join(OUT, 'snow_hist.json'); V = {}
    try:
        H = json.load(open(hp, encoding='utf-8'))
        for i, t in enumerate(H['tm']):
            V[t] = {k: v[i] for k, v in H['v'].items() if i < len(v)}
            if all(x is None for x in V[t].values()): del V[t]   # 값이 비어 들어간 시각은 버리고 다시 받음
    except Exception: pass
    V[tm] = {k: A.get(k) for k in S}
    t0 = datetime.datetime.strptime(tm[:10], '%Y%m%d%H')
    want = [(t0 - datetime.timedelta(hours=h)).strftime('%Y%m%d%H00') for h in range(48)]
    n = 0
    for t in want:
        if t in V: continue
        if time.time() - T0 > 100 or n >= 48: break
        try: o, got = ask(t)
        except Exception as e: print('지난 시각 채우기는 다음에 :', hide(str(e))[:80]); break
        if o and got[:10] == t[:10]: V[t] = {k: o.get(k) for k in S}; n += 1
    ts = sorted(t for t in V if t >= want[-1])
    json.dump({'tm': ts, 'v': {k: [V[t].get(k) for t in ts] for k in S}}, open(hp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'적설 흐름 {len(ts)}시각 (이번에 채운 지난 시각 {n})')

def snow():
    S = stations(); a, b = get(URLS['snow']), get(URLS['snow24'])
    def take(t):
        o, tm, i_id, i_sd = {}, '', 1, 6   # TM, STN_ID, STN_KO, LON, LAT, STN_SP, SD (2026-12-22 실제 응답으로 확인)
        for r in rows(t):
            if len(r) <= max(i_id, i_sd): continue
            o[r[i_id]] = num(r[i_sd]); tm = max(tm, r[0])
        return o, tm
    A, ta = take(a); C, tc = take(b)
    if not S or all(v is None for v in A.values()): raise RuntimeError('적설 값이 비어 있어서 저장하지 않음 (앞 자료 그대로 둠)')
    def more(k):   # 덧붙이는 값 : 못 받아도 나머지는 저장
        try: return take(get(URLS[k], tries=1))[0]
        except Exception as e: print(k, '못 받음 :', hide(str(e))[:80]); return {}
    E3, ED = more('snow3'), more('snowday')
    lst = [dict(s, sd=A.get(k), sd24=C.get(k), sd3=E3.get(k), sdday=ED.get(k)) for k, s in S.items()]
    tm = ta or tc
    d = {'tm': tm, 'src': '기상청 API허브 적설관측(kma_snow1 · stn_snow)', 'list': sorted(lst, key=lambda x: -(x['sd'] or 0))}
    json.dump(d, open(os.path.join(OUT, 'snow.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    history(S, tm, A, lambda t: take(get(f"{URLS['snow']}&tm={t}", tries=1)))
    rain(S)
    have = [s for s in lst if s['sd']]
    print(f"적설 {tm} · 경북 지점 {len(lst)}곳 · 눈 쌓인 곳 {len(have)}곳" + (f" · 최고 {have[0]['name']} {have[0]['sd']}cm" if have else ''))

def aws_hist(S, tm):   # 지점별 최근 24시간 기온·1시간 강수량 (AWS 시간자료 : TM STN TA WD WS RN_DAY RN_HR1 HM PA PS)
    p = os.path.join(OUT, 'aws_hist.json'); V = {}
    try:
        H = json.load(open(p, encoding='utf-8'))
        for i, t in enumerate(H['tm']): V[t] = {k: (H['ta'][k][i], H['r1'][k][i]) for k in H['ta']}
    except Exception: V = {}
    t0 = datetime.datetime.strptime(tm[:10], '%Y%m%d%H'); n = 0
    want = [(t0 - datetime.timedelta(hours=h)).strftime('%Y%m%d%H00') for h in range(25)]
    f = lambda v: None if float(v) < -50 else float(v)
    for t in want:
        if t in V: continue
        if time.time() - T0 > 150: break
        try: q = [r for r in rows(get(f"{URLS['awsh']}&tm={t}", tries=1)) if len(r) > 6]
        except Exception as e: print('지난 기온·비는 다음에 :', hide(str(e))[:80]); break
        if not q or q[0][0][:10] != t[:10]:
            if t == want[0]: continue   # 이번 시각은 아직 안 나왔을 수 있음
            break
        V[t] = {r[1]: (f(r[2]), f(r[6])) for r in q if r[1] in S}; n += 1
    ts = sorted(t for t in V if t >= want[-1])
    if not ts: return
    json.dump({'tm': ts, 'ta': {k: [V[t].get(k, (None, None))[0] for t in ts] for k in S}, 'r1': {k: [V[t].get(k, (None, None))[1] for t in ts] for k in S}},
              open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'기온·비 흐름 {len(ts)}시각 (이번에 채운 {n})')

# 강수감지(RE)는 비어 오는 지점이 많아서(-99.9) 최근 15분 강수량이 있으면 '지금 내림'으로 봄
def rain(S):   # AWS 매분자료 : YYMMDDHHMI STN WD1 WS1 WDS WSS WD10 WS10 TA RE RN-15m RN-60m RN-12H RN-DAY HM PA PS TD
    try: t = get(URLS['aws'])
    except Exception as e: print('비 못 받음 :', hide(str(e))); return
    c = cols(t); ix = lambda n, d: c.index(n) if n in c else d
    iTA, iRE, i15, i60, i12, iD = ix('TA', 8), ix('RE', 9), ix('RN-15M', 10), ix('RN-60M', 11), ix('RN-12H', 12), ix('RN-DAY', 13)
    def raw(v):   # 기온처럼 -9 아래도 있는 값
        try: return float(v)
        except (TypeError, ValueError): return None
    try: gt = {q[1]: q for q in rows(get(URLS['awslst'], tries=1)) if len(q) > 6}   # TM STN TA HM TD TG(초상온도) TS(지면온도)
    except Exception as e: gt = {}; print('지면온도 못 받음 :', hide(str(e))[:80])
    out, tm = [], ''
    for r in rows(t):
        if len(r) <= iD or r[1] not in S: continue
        g = lambda i, q=r: (lambda v: None if v is None or v < -50 else v)(raw(q[i]) if i < len(q) else None)
        s = S[r[1]]; tm = max(tm, r[0])
        out.append({'stn': s['stn'], 'name': s['name'], 'lon': s['lon'], 'lat': s['lat'], 'law': s['law'],
                    're': 1 if g(iRE) == 1 or (g(i15) or 0) > 0 else 0, 'r15': g(i15), 'r60': g(i60), 'r12': g(i12), 'rday': g(iD), 'ta': g(iTA),
                    'wd': g(6), 'ws': g(7), 'wss': g(5), 'hm': g(14), 'ps': g(16), 'td': g(17), 'tg': g(5, gt.get(r[1], [])), 'ts': g(6, gt.get(r[1], []))})
    if not out: print('비 : 경북 지점과 맞는 AWS 번호가 없어요'); return
    json.dump({'tm': tm, 'src': '기상청 API허브 AWS 매분자료(nph-aws2_min)', 'list': out}, open(os.path.join(OUT, 'rain.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    aws_hist(S, tm)
    wet = [x for x in out if (x['r60'] or 0) > 0]
    print(f"비 {tm} · 경북 {len(out)}곳 · 1시간 비 온 곳 {len(wet)}곳 · 강수 감지 {sum(1 for x in out if x['re'] == 1)}곳")

if __name__ == '__main__':
    if not KEY: sys.exit('KMA_HUB_KEY 비밀값이 없어요')
    if len(sys.argv) > 1 and sys.argv[1] == 'probe': probe()
    else:
        try: snow()
        except Exception as e: print('이번에는 못 받음 (앞 자료 그대로 둠 · 30분 뒤 다시) :', hide(str(e)))
