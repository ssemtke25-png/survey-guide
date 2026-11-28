# 우체국 주소 → 좌표 (브이월드 주소 검색) → data/life/post.json [이름, 전화, 경도, 위도]
# data/life/src/post.csv(우정사업본부 우체국 현황)가 바뀌었을 때만 다시 만듦
import os, re, csv, json, hashlib, time, urllib.request, urllib.parse
ROOT = os.path.join(os.path.dirname(__file__), '..')
SRC, OUT = os.path.join(ROOT, 'data/life/src/post.csv'), os.path.join(ROOT, 'data/life/post.json')
cfg = open(os.path.join(ROOT, 'config.js'), encoding='utf-8').read()
KEY = (re.search(r'VWORLD_KEY\s*=\s*"([^"]*)"', cfg) or [None, ''])[1]
DOMAIN = (re.search(r'VWORLD_DOMAIN\s*=\s*"([^"]*)"', cfg) or [None, ''])[1] or 'https://ssemtke25-png.github.io'
if not os.path.exists(SRC): raise SystemExit('우체국 파일이 없어요')
h = hashlib.md5(open(SRC, 'rb').read()).hexdigest()
if os.path.exists(OUT) and json.load(open(OUT, encoding='utf-8')).get('src') == h: print('우체국 : 바뀐 게 없어요'); raise SystemExit(0)
if not KEY: raise SystemExit('config.js 에 브이월드 키가 없어요')
def geo(addr):
    a = re.sub(r'\s*\(.*?\)\s*$', '', addr).strip()          # 끝의 (동이름) 떼기
    a = re.sub(r'\s+\S*\d+층.*$', '', a)                       # 건물명·층 떼기
    for typ, q in (('road', a), ('road', re.sub(r'(\d+(-\d+)?)\s.*$', r'\1', a))):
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
        if bad >= 30: raise SystemExit(f'연속 30곳 실패 : 브이월드가 깃허브 서버 요청을 막는 것 같아요 (찾음 {len(rows)}곳). 저장 안 하고 멈춰요.')
        time.sleep(0.05)
json.dump({'src': h, 'rows': rows}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'우체국 {len(rows)}곳 좌표 찾음 · 못 찾음 {len(miss)}곳', miss[:20])
