# 어린이집 모으기 (보육통합정보시스템 OpenAPI cpmsapi030 : 어린이집 기본정보 조회, 시군구별)
#   운영 중(정상)인 곳만 · 이름·유형(국공립·민간·가정 등)·정원·현원·통학차량·전화·위치
#   ※ 원장 이름 같은 개인 정보는 받아도 저장하지 않음
#
# 사용법 : python scripts/childcare_fetch.py     (매주 한 번 · 시군구마다 한 번씩 = 전국 250번 남짓, 하루 1,000번 한도 안)
# 결과   : data/life/k/{위도×20}_{경도×20}.json  ← 생활 시설과 같은 0.05도 칸 · [이름, 'kid', 경도, 위도, 전화, 설명]
#          data/life/k_index.json
#          * 바뀐 칸 파일만 덮어씀
# 열쇠   : GitHub Secrets 의 CHILDCARE_KEY (보육통합정보시스템에서 받은 인증키 · 공공데이터포털 키와 다름)
import os, re, sys, json, time, glob, datetime, urllib.request, urllib.parse, urllib.error, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kr_relay  # noqa: F401  (해외 서버에서 정부 사이트를 받을 때 서울 중계소를 거침 · 설정 없으면 그냥 바로 받음)

KEY = os.environ.get('CHILDCARE_KEY', '').strip()
URLS = ['http://api.childcare.go.kr/mediate/rest/cpmsapi030/cpmsapi030/request',
        'https://api.childcare.go.kr/mediate/rest/cpmsapi030/cpmsapi030/request']
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'life')
KDIR = os.path.join(OUT, 'k')
G = 20
calls = 0

def sgg_list():
    # 실거래 스크립트의 시군구 목록 (2026.7 개편 전 코드도 같이 물어봄 : 보육 쪽 코드가 늦게 바뀔 수 있어서) · 경북 먼저
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'apt_fetch.py'), encoding='utf-8').read()
    block = src[src.index('SGG = ['):src.index('# 행정구역이 바뀐 곳')]
    cs = list(dict.fromkeys(re.findall(r"'(\d{5})'", block) + ['28125', '28155', '28275', '28290', '41591', '41593', '41595', '41597']))
    return [c for c in cs if c.startswith('47')] + [c for c in cs if not c.startswith('47')]

def txt(e, *names):
    for n in names:
        for c in e:
            if c.tag.lower() == n and (c.text or '').strip(): return c.text.strip()
    return ''

def call(url, sgg):
    global calls
    q = urllib.parse.urlencode({'key': KEY, 'arcode': sgg})
    for t in range(3):
        try:
            calls += 1
            with urllib.request.urlopen(url + '?' + q, timeout=60) as r: raw = r.read(); break
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500: raise SystemExit(f'HTTP {e.code} (인증키 확인)')
            print('  재시도', sgg, e, flush=True); time.sleep(3 + 5 * t)
        except Exception as e:
            print('  재시도', sgg, e, flush=True); time.sleep(3 + 5 * t)
    else: return None
    s = raw.decode('utf-8', 'replace')
    if call.first: print('첫 응답 예시:', re.sub(r'\s+', ' ', s[:500]), flush=True); call.first = False
    try: root = ET.fromstring(raw)
    except ET.ParseError: raise SystemExit(f'응답이 XML이 아니에요 (인증키·주소 확인) : {s[:300]}')
    return root
call.first = True

def num(v):
    try: return int(float(str(v).replace(',', '')))
    except (TypeError, ValueError): return None

def desc(it):
    # 국공립 · 정원 99명(현원 80명) · 통학차량 운영
    p = []
    ty = txt(it, 'crtypename')
    if ty: p.append(ty)
    cap, cur = num(txt(it, 'crcapat')), num(txt(it, 'crchcnt'))
    if cap: p.append(f'정원 {cap}명' + (f'(현원 {cur}명)' if cur is not None else ''))
    car = txt(it, 'crcargbname')
    if car: p.append('통학차량 ' + car)
    return ' · '.join(p)

def main():
    if not KEY: raise SystemExit('CHILDCARE_KEY 가 없어요 (GitHub Settings → Secrets 에 보육통합정보시스템 인증키를 넣어 주세요)')
    url = None
    for u in URLS:
        r = call(u, '47170')
        if r is not None: url = u; break
        print('  안 되는 주소 :', u, flush=True)
    if not url: raise SystemExit('어린이집 API 주소가 모두 안 돼요')
    rows, seen, ok, empty = [], set(), 0, 0
    for sgg in sgg_list():
        if calls >= 950: print('이번 실행 호출 몫을 다 써서 여기까지', flush=True); break
        root = call(url, sgg)
        if root is None: continue
        items = [e for e in root.iter() if e.tag.lower() == 'item']
        if not items: empty += 1; continue
        ok += 1
        for it in items:
            st = txt(it, 'crstatusname')
            if st and st != '정상': continue          # 휴지·폐지는 뺌
            nm = txt(it, 'crname')
            try: y, x = round(float(txt(it, 'la')), 6), round(float(txt(it, 'lo')), 6)
            except ValueError: continue
            if not nm or not (124 < x < 132 and 33 < y < 39): continue
            k = txt(it, 'stcode') or f'{nm}{x}{y}'
            if k in seen: continue
            seen.add(k); rows.append([nm, 'kid', x, y, txt(it, 'crtelno'), desc(it)])
        time.sleep(0.2)
    print(f'시군구 {ok}곳에서 받음 · 자료 없는 코드 {empty}개 (옛 코드·없는 코드) · 호출 {calls}번', flush=True)
    if len(rows) < 1000: raise SystemExit(f'어린이집이 {len(rows)}곳뿐이에요 (자료 모양 확인 필요) · 이번엔 저장하지 않아요')
    cells = {}
    for r in rows: cells.setdefault(f'{int(r[3] * G)}_{int(r[2] * G)}', []).append(r)
    os.makedirs(KDIR, exist_ok=True); changed = 0
    for k, rs in cells.items():
        rs.sort(key=lambda r: r[0])
        body = json.dumps(rs, ensure_ascii=False, separators=(',', ':')); p = os.path.join(KDIR, f'{k}.json')
        if os.path.exists(p) and open(p, encoding='utf-8').read() == body: continue
        open(p, 'w', encoding='utf-8').write(body); changed += 1
    for p in glob.glob(os.path.join(KDIR, '*.json')):
        if os.path.basename(p)[:-5] not in cells: os.remove(p); changed += 1
    json.dump({'updated': datetime.date.today().isoformat(), 'count': len(rows), 'cells': len(cells), 'src': '보육통합정보시스템 어린이집 기본정보'},
              open(os.path.join(OUT, 'k_index.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'어린이집 {len(rows):,}곳 → 칸 {len(cells)}개 (바뀐 칸 {changed}개)')

main()
