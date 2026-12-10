# 대형마트·슈퍼(SSM) 목록 만들기 : 행정안전부 대규모점포 파일(CSV) → data/life/src/bigmart.json.gz
#   python scripts/make_bigmart.py 생활_대규모점포.csv
#   · 영업/정상만 · 업태가 '대형마트'이거나 점포구분이 '준대규모점포'(대형 유통회사가 운영하는 슈퍼 : GS THE FRESH, 홈플러스 익스프레스, 이마트 에브리데이 등)
#     또는 이름이 마트 상호 (업태 칸이 들쭉날쭉함 : 이마트 포항점은 '복합쇼핑몰', 이마트 구미점은 '그 밖의 대규모점포'로 적혀 있음)
#   · 같은 점포가 두 줄로 들어 있는 곳이 있어(홈플러스 안동점 등) 30m 안의 같은 상호는 하나만
#   · 백화점·쇼핑센터·아울렛·전통시장은 마트가 아니라 뺌 · 좌표는 EPSG:5174 (지방행정 인허가 자료 기준)
#   · 줄 모양 : [이름, 'mart', 경도, 위도]  (생활 시설 칸 파일과 같음)
import csv, sys, os, re, json, gzip
from pyproj import Transformer
src = sys.argv[1]
for enc in ('cp949', 'utf-8-sig'):
    try: rows = list(csv.DictReader(open(src, encoding=enc))); break
    except UnicodeDecodeError: pass
T = Transformer.from_crs(5174, 4326, always_xy=True)
BRAND = re.compile(r'(?i)이마트|홈플러스|롯데마트|롯데슈퍼|롯데프레시|하나로|코스트코|트레이더스|GSTHEFRESH|GS수퍼|GS슈퍼|지에스리테일|GS리테일|탑마트|노브랜드|메가마트|에브리데이|킴스클럽|식자재|파머스마켓|농협|축협')
def clean(n):
    n = re.sub(r'\(주\)|㈜|주\)|\(유\)|주식회사|롯데쇼핑\s*|\(주식회사\)', '', n).strip()
    return re.sub(r'\s+', ' ', n)
out, nopos = [], 0
for r in rows:
    if r['영업상태명'] != '영업/정상': continue
    name = clean(r['사업장명'])
    if not (r['업태구분명'] == '대형마트' or r['점포구분명'] == '준대규모점포' or BRAND.search(name.replace(' ', ''))): continue
    if re.search(r'시장|장터|상가|아울렛|백화점|몰$|쇼핑센터|유통단지', name) and not BRAND.search(name.replace(' ', '')): continue   # 노브랜드 선산시장점처럼 상호가 있으면 둠
    try: x, y = float(r['좌표정보(X)']), float(r['좌표정보(Y)'])
    except ValueError: nopos += 1; continue
    lo, la = T.transform(x, y)
    if not (124 < lo < 132 and 33 < la < 39): nopos += 1; continue
    key = re.sub(r'[^가-힣A-Za-z]', '', name)[:4]
    if any(o[4] == key and abs(o[2] - lo) < 0.0004 and abs(o[3] - la) < 0.0003 for o in out): continue   # 같은 점포 두 줄
    out.append([name, 'mart', round(lo, 5), round(la, 5), key])
out = [o[:4] for o in out]
dst = os.path.join(os.path.dirname(__file__), '..', 'data', 'life', 'src', 'bigmart.json.gz')
with gzip.open(dst, 'wt', encoding='utf-8') as f: json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
print(f'대형마트·슈퍼 {len(out):,}곳 (좌표 없어 뺀 곳 {nopos:,}곳) → {os.path.normpath(dst)}')
