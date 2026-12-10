# 전기차 충전소 모으기 (한국환경공단_전기자동차 충전소 정보, 공공데이터포털 15076352 · DATA_GO_KR_KEY 에 활용신청만 따로)
#   getChargerInfo 로 시도마다 충전기 목록을 통째로 받아서 → 충전소(statId) 하나로 묶음
#   설명 한 줄 : 급속 2 · 완속 4 · 24시간 · 주차 무료 · 이용 제한(입주민 전용) · 운영 ○○
#
# 사용법 : python scripts/ev_fetch.py      (매주 한 번 · 전국을 통째로, 한 번에 9,999대씩이라 몇십 번이면 끝)
# 결과   : data/life/e/{위도×20}_{경도×20}.json  ← 생활 시설과 같은 0.05도 칸 · [이름, 'ev', 경도, 위도, 전화, 설명]
#          data/life/e_index.json                ← 받은 날·충전소 수·충전기 수
#          * 바뀐 칸 파일만 덮어써서 저장소 기록이 불어나지 않게 함
import os, sys, json, time, datetime, glob, re, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, os.path.dirname(__file__))
import kr_relay  # noqa: F401  (해외 서버에서 정부 사이트를 받을 때 서울 중계소를 거침)

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
URL = 'https://apis.data.go.kr/B552584/EvCharger/getChargerInfo'
OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'life')
EDIR = os.path.join(OUT, 'e')
G = 20
# 시도 코드 (행정구역코드 앞 2자리) : 강원·전북은 특별자치도로 바뀌며 코드가 51·52가 됨 → 옛 코드(42·45)도 같이 물어보고 충전기 ID로 겹침을 없앰
ZC = ['11', '26', '27', '28', '29', '30', '31', '36', '41', '42', '51', '43', '44', '45', '52', '46', '47', '48', '50']
calls = 0; first = True

def call(z, page):
    global calls, first
    q = urllib.parse.urlencode({'pageNo': page, 'numOfRows': 9999, 'zcode': z, 'dataType': 'JSON'})
    for t in range(4):
        try:
            calls += 1
            with urllib.request.urlopen(f'{URL}?serviceKey={KEY}&{q}', timeout=120) as r: txt = r.read().decode('utf-8', 'replace'); break
        except urllib.error.HTTPError as e:
            body = ''
            try: body = e.read().decode('utf-8', 'replace')
            except Exception: pass
            reason = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', body))[:300]
            if 400 <= e.code < 500: raise SystemExit(f'HTTP {e.code} (활용신청·인증키 확인) {reason}')
            print('  재시도', z, page, e.code, reason, flush=True); time.sleep(5 + 10 * t)
        except Exception as e:
            print('  재시도', z, page, e, flush=True); time.sleep(5 + 10 * t)
    else: raise SystemExit(f'{z} {page}쪽 받기 실패')
    if first: print('첫 응답 예시:', txt[:500], flush=True); first = False
    try: d = json.loads(txt)
    except ValueError:
        if 'LIMITED' in txt or 'EXCEEDS' in txt: raise SystemExit('오늘 호출 한도에 닿았어요')
        raise SystemExit(f'응답이 JSON이 아니에요 (활용신청·인증키 확인) : {txt[:300]}')
    r = d.get('response', d); h = r.get('header', r) or {}; b = r.get('body', r) or {}
    code = str(h.get('resultCode', '00'))
    if code not in ('00', '0', '000', '0000'):
        if code == '03': return [], 0
        raise SystemExit(f'오류 {code} {h.get("resultMsg", "")}')
    it = b.get('items', [])
    if isinstance(it, dict): it = it.get('item', [])
    if isinstance(it, dict): it = [it]
    return it or [], int(b.get('totalCount') or 0)

def s(it, k): return str(it.get(k) or '').strip()

# 충전기 타입 : 02 AC완속 · 08 DC콤보(완속) 은 완속, 나머지(DC차데모·DC콤보·AC3상 …)는 급속
def fast(it):
    t = s(it, 'chgerType')
    if t in ('02', '08'): return False
    try:
        if float(s(it, 'output') or 0) and float(s(it, 'output')) < 30: return False   # 출력이 30kW 아래면 완속으로
    except ValueError: pass
    return True

def main():
    if not KEY: raise SystemExit('DATA_GO_KR_KEY 가 없어요')
    st, seen = {}, set()
    for z in ZC:
        page, got = 1, 0
        while True:
            items, total = call(z, page)
            for it in items:
                if s(it, 'delYn') == 'Y': continue          # 삭제된 충전기
                sid, cid = s(it, 'statId'), s(it, 'chgerId')
                if not sid or (sid, cid) in seen: continue
                seen.add((sid, cid))
                try: la, lo = float(s(it, 'lat')), float(s(it, 'lng'))
                except ValueError: continue
                if not (33 < la < 39 and 124 < lo < 132): continue
                o = st.get(sid)
                if not o:
                    o = st[sid] = {'n': s(it, 'statNm'), 'x': lo, 'y': la, 'f': 0, 'w': 0, 'ut': s(it, 'useTime'), 'pf': s(it, 'parkingFree'),
                                   'lim': s(it, 'limitYn'), 'ld': s(it, 'limitDetail'), 'bn': s(it, 'busiNm'), 'tel': s(it, 'busiCall'), 'kw': 0}
                if fast(it): o['f'] += 1
                else: o['w'] += 1
                try: o['kw'] = max(o['kw'], float(s(it, 'output') or 0))
                except ValueError: pass
            got += len(items)
            if not items or got >= total: break
            page += 1
        print(f'  시도 {z} : 충전기 {got:,}대', flush=True)
    if not st: raise SystemExit('받은 충전소가 없어요 (활용신청·인증키 확인)')
    cells = {}
    for o in st.values():
        p = []
        if o['f']: p.append(f"급속 {o['f']}" + (f" (최대 {int(o['kw'])}kW)" if o['kw'] >= 50 else ''))
        if o['w']: p.append(f"완속 {o['w']}")
        ut = re.sub(r'\s+', ' ', o['ut'])
        if ut: p.append('24시간' if re.search(r'24\s*시간', ut) else ut[:30])
        if o['pf'] == 'Y': p.append('주차 무료')
        elif o['pf'] == 'N': p.append('주차 유료')
        if o['lim'] == 'Y': p.append('이용 제한' + (f"({o['ld'][:20]})" if o['ld'] else ''))
        if o['bn']: p.append(o['bn'][:15])
        r = [o['n'], 'ev', round(o['x'], 5), round(o['y'], 5), o['tel'], ' · '.join(p)]
        cells.setdefault(f"{int(o['y'] * G)}_{int(o['x'] * G)}", []).append(r)
    for rows in cells.values(): rows.sort(key=lambda r: r[0])
    os.makedirs(EDIR, exist_ok=True); ch = 0
    for k, rows in cells.items():
        body = json.dumps(rows, ensure_ascii=False, separators=(',', ':')); p = os.path.join(EDIR, f'{k}.json')
        if os.path.exists(p) and open(p, encoding='utf-8').read() == body: continue
        open(p, 'w', encoding='utf-8').write(body); ch += 1
    for p in glob.glob(os.path.join(EDIR, '*.json')):
        if os.path.basename(p)[:-5] not in cells: os.remove(p); ch += 1
    n = sum(o['f'] + o['w'] for o in st.values())
    json.dump({'updated': datetime.date.today().isoformat(), 'stations': len(st), 'chargers': n}, open(os.path.join(OUT, 'e_index.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'전기차 충전소 {len(st):,}곳 (충전기 {n:,}대) → 칸 {len(cells)}개 (바뀐 칸 {ch}개) · 호출 {calls}번')

if __name__ == '__main__': main()
