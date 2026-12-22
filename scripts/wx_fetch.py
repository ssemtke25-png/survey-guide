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
        try: old = {'day': '', 'S': {x['stn']: {k: x.get(k) for k in ('stn', 'lon', 'lat', 'name', 'addr', 'law')} for x in json.load(open(os.path.join(OUT, 'snow.json'), encoding='utf-8'))['list']}}
        except Exception: old = None
    if old and old.get('day') == day: return old['S']
    try: st = get(URLS['snowstn'], tries=1 if old else 3)
    except Exception as e:
        if old: print('지점 목록은 저장해 둔 것을 씀'); return old['S']
        raise
    S = {}
    for r in rows(st):   # STN_ID, LON, LAT, STN_SP, HT, STN_KO, STN_AD..., FCT_ID, LAW_ID
        law = next((x for x in r if re.fullmatch(r'\d{10}', x)), '')
        if not law.startswith('47'): continue   # 경상북도
        han = [x for x in r if re.search(r'[가-힣]', x)]
        S[r[0]] = {'stn': r[0], 'lon': num(r[1]), 'lat': num(r[2]), 'name': han[0] if han else r[0], 'addr': ' '.join(han[1:]), 'law': law}
    if not S: return old['S'] if old else S
    json.dump({'day': day, 'S': S}, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return S

def snow():
    S = stations(); a, b = get(URLS['snow']), get(URLS['snow24'])
    def take(t):
        o, tm, i_id, i_sd = {}, '', 1, 6   # TM, STN_ID, STN_KO, LON, LAT, STN_SP, SD (2026-12-22 실제 응답으로 확인)
        for r in rows(t):
            if len(r) <= max(i_id, i_sd): continue
            o[r[i_id]] = num(r[i_sd]); tm = max(tm, r[0])
        return o, tm
    A, ta = take(a); C, tc = take(b)
    if not A or not S: raise RuntimeError('적설 값이 비어 있어서 저장하지 않음 (앞 자료 그대로 둠)')
    lst = [dict(s, sd=A.get(k), sd24=C.get(k)) for k, s in S.items()]
    tm = ta or tc
    d = {'tm': tm, 'src': '기상청 API허브 적설관측(kma_snow1 · stn_snow)', 'list': sorted(lst, key=lambda x: -(x['sd'] or 0))}
    json.dump(d, open(os.path.join(OUT, 'snow.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    # 지점별 최근 48번(30분마다면 하루) 적설 기록
    hp = os.path.join(OUT, 'snow_hist.json')
    try: H = json.load(open(hp, encoding='utf-8'))
    except Exception: H = {'tm': [], 'v': {}}
    if tm and tm not in H['tm']:
        H['tm'].append(tm)
        for s in lst: H['v'].setdefault(s['stn'], []).append(s['sd'])
        n = len(H['tm'])
        for k in H['v']: H['v'][k] = ([None] * (n - len(H['v'][k])) + H['v'][k])[-48:]
        H['tm'] = H['tm'][-48:]
        json.dump(H, open(hp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    rain(S)
    have = [s for s in lst if s['sd']]
    print(f"적설 {tm} · 경북 지점 {len(lst)}곳 · 눈 쌓인 곳 {len(have)}곳" + (f" · 최고 {have[0]['name']} {have[0]['sd']}cm" if have else ''))

# 강수감지(RE)는 비어 오는 지점이 많아서(-99.9) 최근 15분 강수량이 있으면 '지금 내림'으로 봄
def rain(S):   # AWS 매분자료 : YYMMDDHHMI STN WD1 WS1 WDS WSS WD10 WS10 TA RE RN-15m RN-60m RN-12H RN-DAY HM PA PS TD
    try: t = get(URLS['aws'])
    except Exception as e: print('비 못 받음 :', hide(str(e))); return
    c = cols(t); ix = lambda n, d: c.index(n) if n in c else d
    iTA, iRE, i15, i60, i12, iD = ix('TA', 8), ix('RE', 9), ix('RN-15M', 10), ix('RN-60M', 11), ix('RN-12H', 12), ix('RN-DAY', 13)
    out, tm = [], ''
    for r in rows(t):
        if len(r) <= iD or r[1] not in S: continue
        g = lambda i: (lambda v: None if v is None or v < -50 else v)(num(r[i]))
        s = S[r[1]]; tm = max(tm, r[0])
        out.append({'stn': s['stn'], 'name': s['name'], 'lon': s['lon'], 'lat': s['lat'], 'law': s['law'],
                    're': 1 if g(iRE) == 1 or (g(i15) or 0) > 0 else 0, 'r15': g(i15), 'r60': g(i60), 'r12': g(i12), 'rday': g(iD), 'ta': g(iTA)})
    if not out: print('비 : 경북 지점과 맞는 AWS 번호가 없어요'); return
    json.dump({'tm': tm, 'src': '기상청 API허브 AWS 매분자료(nph-aws2_min)', 'list': out}, open(os.path.join(OUT, 'rain.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    wet = [x for x in out if (x['r60'] or 0) > 0]
    print(f"비 {tm} · 경북 {len(out)}곳 · 1시간 비 온 곳 {len(wet)}곳 · 강수 감지 {sum(1 for x in out if x['re'] == 1)}곳")

if __name__ == '__main__':
    if not KEY: sys.exit('KMA_HUB_KEY 비밀값이 없어요')
    if len(sys.argv) > 1 and sys.argv[1] == 'probe': probe()
    else:
        try: snow()
        except Exception as e: print('이번에는 못 받음 (앞 자료 그대로 둠 · 30분 뒤 다시) :', hide(str(e)))
