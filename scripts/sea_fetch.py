# 바다 물때·수온 모으기 (해양수산부 국립해양조사원, 공공데이터포털 · DATA_GO_KR_KEY 에 활용신청만 따로)
#   · 조석예보(고, 저조) 15156018 : tideFcstHghLw  → 오늘부터 사흘 만조·간조 시각과 물 높이
#   · 조위관측소 최신 관측데이터 15155508 : dtRecent → 지금 수온·기온·바람 (관측소에서 마지막으로 잰 값)
#   관측소 목록은 공개 목록이 따로 없어서, 관측소 코드(DT_0001~)를 한 번씩 물어보고 답이 오는 곳만 적어 둠 (매달 1일 새로)
#
# 사용법 : python scripts/sea_fetch.py     (하루 네 번 · 관측소 60곳쯤이면 한 번에 250번 안팎, 하루 한도 10,000번)
# 결과   : data/sea/tide.json  ← {updated, st:[{c 코드, n 이름, y 위도, x 경도, t:[[시각, 물높이cm, 'H'만조|'L'간조]…], o:{dt 관측 시각, wt 수온, at 기온, ws 풍속, wd 풍향}}]}
#          data/sea/stations.json ← 찾은 관측소 (코드·이름·위치)
import os, sys, json, time, datetime, re, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, os.path.dirname(__file__))
import kr_relay  # noqa: F401

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
TIDE = 'https://apis.data.go.kr/1192136/tideFcstHghLw/GetTideFcstHghLwApiService'
OBS = 'https://apis.data.go.kr/1192136/dtRecent/GetDTRecentApiService'
OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'sea'); os.makedirs(OUT, exist_ok=True)
STF = os.path.join(OUT, 'stations.json')
KST = datetime.timezone(datetime.timedelta(hours=9))
calls = 0; shown = set(); fails = 0

def call(url, **p):
    global calls, fails
    q = urllib.parse.urlencode({**p, 'type': 'json'})
    for t in range(3):
        try:
            calls += 1
            with urllib.request.urlopen(f'{url}?serviceKey={KEY}&{q}', timeout=40) as r: txt = r.read().decode('utf-8', 'replace')
            if url not in shown: shown.add(url); print('첫 응답 :', url.split('/')[-2], txt[:500], flush=True)   # 응답 모양 확인용
            d = json.loads(txt); fails = 0
            r = d.get('response', d); h = r.get('header', {}) or {}; b = r.get('body', r) or {}
            if str(h.get('resultCode', '00')) not in ('00', '0', '0000'): return [], 0
            it = b.get('items', [])
            if isinstance(it, dict): it = it.get('item', [])
            if isinstance(it, dict): it = [it]
            return it or [], int(b.get('totalCount') or len(it or []))
        except urllib.error.HTTPError as e:
            body = ''
            try: body = e.read().decode('utf-8', 'replace')[:300]
            except Exception: pass
            if e.code in (401, 403): raise SystemExit(f'HTTP {e.code} (활용신청·인증키 확인) {body}')
            if 400 <= e.code < 500: return [], 0
            time.sleep(2 + 4 * t)
        except ValueError:
            return [], 0     # JSON 아님 (자료 없음 안내 등)
        except Exception as e:
            print('  다시', e, flush=True); time.sleep(2 + 4 * t)
    fails += 1
    if fails >= 8: raise SystemExit('연달아 실패해서 멈춰요 (주소·인증키·중계소 확인)')
    return [], 0

def num(v):
    try: return float(str(v).strip())
    except (TypeError, ValueError): return None

def pos(it):   # 위도·경도 칸 이름이 정해져 있지 않아 이름으로 찾음 (lat · lot/lon/lng)
    y = x = None
    for k, v in it.items():
        kl = k.lower()
        if y is None and 'lat' in kl: y = num(v)
        elif x is None and re.search(r'lot|lon|lng', kl): x = num(v)
    return (y, x) if y and x and 32 < y < 39 and 124 < x < 132 else (None, None)

def name(it): return str(it.get('obsvtrNm') or it.get('obsPostName') or it.get('obsNm') or '').strip()

def when(v):   # '2026-12-10 03:21' · '202612100321' · '2026-12-10T03:21:00' → '2026-12-10 03:21'
    s = re.sub(r'\D', '', str(v or ''))
    return f'{s[:4]}-{s[4:6]}-{s[6:8]} {s[8:10]}:{s[10:12]}' if len(s) >= 12 else ''

def find_stations(today):
    st = []
    for i in range(1, 120):
        c = f'DT_{i:04d}'
        it, _ = call(OBS, obsCode=c, reqDate=today, pageNo=1, numOfRows=1)
        if not it:
            it, _ = call(TIDE, obsCode=c, reqDate=today, pageNo=1, numOfRows=1)
        if not it: continue
        y, x = pos(it[0])
        if y: st.append({'c': c, 'n': name(it[0]), 'y': round(y, 5), 'x': round(x, 5)}); print('  관측소', c, name(it[0]), flush=True)
    return st

def tide(c, days):
    out = []
    for d in days:
        for it in call(TIDE, obsCode=c, reqDate=d, pageNo=1, numOfRows=20)[0]:
            t = when(it.get('predcDt')); h = num(it.get('predcTdlvVl')); e = str(it.get('extrSe') or '').strip()
            if t and h is not None and e in ('1', '2', '3', '4'): out.append([t, round(h), 'H' if e in ('1', '3') else 'L'])   # 1·3 고조 · 2·4 저조
    return sorted(set(map(tuple, out)))

def obs(c, today):
    it, n = call(OBS, obsCode=c, reqDate=today, pageNo=1, numOfRows=1)
    if not it: return None
    if n > 1:   # 순서가 정해져 있지 않아 첫 줄과 마지막 줄 중 늦은 쪽
        last, _ = call(OBS, obsCode=c, reqDate=today, pageNo=n, numOfRows=1)
        it = it + (last or [])
    it = max(it, key=lambda r: when(r.get('obsrvnDt') or r.get('obsTime') or ''))
    o = {'dt': when(it.get('obsrvnDt') or it.get('obsTime'))}
    for k, v in (('wt', 'wtem'), ('at', 'artmp'), ('ws', 'wspd'), ('wd', 'wndrct')):
        x = num(it.get(v))
        if x is not None and x > -50: o[k] = round(x, 1)
    return o if len(o) > 1 else None

def main():
    if not KEY: raise SystemExit('DATA_GO_KR_KEY 가 없어요')
    now = datetime.datetime.now(KST); today = now.strftime('%Y%m%d')
    st = json.load(open(STF, encoding='utf-8')) if os.path.exists(STF) else []
    if not st or now.day == 1 and now.hour < 6:
        print('관측소 찾는 중…', flush=True); st = find_stations(today) or st
        json.dump(st, open(STF, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    days = [(now + datetime.timedelta(days=i)).strftime('%Y%m%d') for i in range(3)]
    rows = []
    for s in st:
        r = dict(s); r['t'] = tide(s['c'], days); o = obs(s['c'], today)
        if o: r['o'] = o
        if r['t'] or o: rows.append(r)
    if not rows: raise SystemExit('받은 바다 자료가 없어요 (활용신청·인증키 확인)')
    json.dump({'updated': now.strftime('%Y-%m-%d %H:%M'), 'st': rows}, open(os.path.join(OUT, 'tide.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'관측소 {len(st)}곳 → 물때 {sum(1 for r in rows if r["t"])}곳 · 관측 {sum(1 for r in rows if "o" in r)}곳 · 호출 {calls}번')

if __name__ == '__main__': main()
