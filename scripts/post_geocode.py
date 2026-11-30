# 우체국 주소 → 좌표 → data/life/post.json [이름, 전화, 경도, 위도]
#   카카오 주소 검색(KAKAO_REST_KEY)을 먼저 씀 : 브이월드는 깃허브(해외) 서버를 막아서 Actions 에서 실패함
#   카카오 키가 없으면 브이월드로 (한국 PC에서 돌릴 때)
# data/life/src/post.csv(우정사업본부 우체국 현황)가 바뀌었을 때만 다시 만듦
import os, re, csv, json, hashlib, time, urllib.request, urllib.parse, urllib.error
import kr_relay  # noqa: F401  (해외 서버에서 정부 사이트를 받을 때 서울 중계소를 거침)
ROOT = os.path.join(os.path.dirname(__file__), '..')
SRC, OUT = os.path.join(ROOT, 'data/life/src/post.csv'), os.path.join(ROOT, 'data/life/post.json')
cfg = open(os.path.join(ROOT, 'config.js'), encoding='utf-8').read() if os.path.exists(os.path.join(ROOT, 'config.js')) else ''
KEY = (re.search(r'VWORLD_KEY\s*=\s*"([^"]*)"', cfg) or [None, ''])[1]
DOMAIN = (re.search(r'VWORLD_DOMAIN\s*=\s*"([^"]*)"', cfg) or [None, ''])[1] or 'https://ssemtke25-png.github.io'
if not os.path.exists(SRC): raise SystemExit('우체국 파일이 없어요')
h = hashlib.md5(open(SRC, 'rb').read()).hexdigest()
if os.path.exists(OUT) and json.load(open(OUT, encoding='utf-8')).get('src') == h: print('우체국 : 바뀐 게 없어요'); raise SystemExit(0)
KAKAO = os.environ.get('KAKAO_REST_KEY', '').strip()
if not KEY and not KAKAO: raise SystemExit('카카오 키(KAKAO_REST_KEY)도 브이월드 키도 없어요')
print('주소 검색 :', '카카오' if KAKAO else '브이월드', flush=True)
def kakao(q):
    req = urllib.request.Request('https://dapi.kakao.com/v2/local/search/address.json?' + urllib.parse.urlencode({'query': q, 'size': 1}), headers={'Authorization': 'KakaoAK ' + KAKAO})
    for t in range(3):
        try:
            d = json.load(urllib.request.urlopen(req, timeout=10)); doc = (d.get('documents') or [None])[0]
            return (round(float(doc['x']), 5), round(float(doc['y']), 5)) if doc else None
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', 'replace')[:200]
            if e.code in (401, 403): raise SystemExit(f'카카오 키 오류 {e.code} : {body}  (카카오 디벨로퍼스 > 내 앱 > 제품 설정 > 카카오맵 「사용」 확인)')
            print('  재시도', e.code, body, flush=True); time.sleep(1 + t)
        except Exception as e: print('  재시도', e, flush=True); time.sleep(1 + t)
    return None
def geo(addr):
    a = re.sub(r'\s*\(.*?\)\s*$', '', addr).strip()          # 끝의 (동이름) 떼기
    a = re.sub(r'\s+\S*\d+층.*$', '', a)                       # 건물명·층 떼기
    for typ, q in (('road', a), ('road', re.sub(r'(\d+(-\d+)?)\s.*$', r'\1', a))):
        if KAKAO:
            p = kakao(q)
            if p: return p
            continue
        u = 'https://api.vworld.kr/req/address?' + urllib.parse.urlencode({'service': 'address', 'request': 'getcoord', 'version': '2.0', 'crs': 'epsg:4326', 'address': q, 'refine': 'true', 'simple': 'true', 'format': 'json', 'type': typ, 'key': KEY, 'domain': DOMAIN})
        try:
            d = json.load(urllib.request.urlopen(u, timeout=8))['response']
            if d.get('status') == 'OK': p = d['result']['point']; return round(float(p['x']), 5), round(float(p['y']), 5)
            if d.get('status') == 'ERROR': print('  브이월드 오류', d.get('error')); return None
        except Exception as e: print('  재시도', e, flush=True); time.sleep(1)
    return None
rows, miss = [], []; bad = n = 0
with open(SRC, encoding='utf-8-sig', newline='') as f:
    rd = csv.reader(f); hd = [c.strip() for c in next(rd)]; iN, iA, iT = hd.index('우체국명'), hd.index('주소(도로명)'), hd.index('전화번호')
    for r in rd:
        if len(r) <= iA or not r[iA].strip(): continue
        p = geo(r[iA].strip())
        if p: rows.append([r[iN].strip(), r[iT].strip(), p[0], p[1]]); bad = 0
        else: miss.append(r[iN].strip()); bad += 1
        n += 1
        if n % 200 == 0: print(f'  {n}곳 진행 · 찾음 {len(rows)}', flush=True)
        if bad >= 30: raise SystemExit(f'연속 30곳 실패 : 주소 검색이 막힌 것 같아요 (찾음 {len(rows)}곳). 저장 안 하고 멈춰요.')
        time.sleep(0.05)
json.dump({'src': h, 'rows': rows}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'우체국 {len(rows)}곳 좌표 찾음 · 못 찾음 {len(miss)}곳', miss[:20])
