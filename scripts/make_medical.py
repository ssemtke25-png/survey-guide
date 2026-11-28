# 건강보험심사평가원 '전국 병의원 및 약국 현황' zip → data/life/src/medical.json.gz
# 쓰는 법 : python scripts/make_medical.py 내려받은.zip   (분기마다 새 파일로 다시)
import sys, io, csv, re, gzip, json, zipfile, collections, os
AC = {'서울':'02','부산':'051','인천':'032','대구':'053','광주':'062','대전':'042','울산':'052','세종':'044','경기':'031','강원':'033','충북':'043','충남':'041','전북':'063','전남':'061','경북':'054','경남':'055','제주':'064'}
HOSP = {'01','11','21','28','29','41','92','75'}          # 상급종합·종합·병원·요양·정신·치과병원·한방병원·보건의료원
CLIN = {'31','51','93','71','72','73','61'}               # 의원·치과의원·한의원·보건소·보건지소·보건진료소·조산원
z = zipfile.ZipFile(sys.argv[1]); rows = []
def pick(word):
    for n in z.namelist():
        try: u = n.encode('cp437').decode('cp949')
        except Exception: u = n
        if word in u or word in n: return n
def area(sido, sgg):
    if sido.startswith('전남광주'): return '062' if sgg.startswith('광주') else '061'
    return next((v for k, v in AC.items() if sido.startswith(k)), None)
for word, ph in (('병원정보서비스', 0), ('약국정보서비스', 1)):
    n = pick(word) or [x for x in z.namelist() if os.path.basename(x).startswith('1.' if not ph else '2.')][0]
    rd = csv.reader(io.TextIOWrapper(z.open(n), encoding='cp949', errors='replace')); h = next(rd)
    I = {k: h.index(k) for k in ('요양기관명','종별코드','종별코드명','전화번호','좌표(X)','좌표(Y)','시도코드명','시군구코드명')}
    for x in rd:
        try: lon, lat = round(float(x[I['좌표(X)']]), 5), round(float(x[I['좌표(Y)']]), 5)
        except ValueError: continue
        if not (124 < lon < 132 and 33 < lat < 39): continue
        c = x[I['종별코드']]; k = 'pharm' if ph else ('hosp' if c in HOSP else 'clinic' if c in CLIN else None)
        if not k: continue
        t = re.sub(r'[^\d-]', '', x[I['전화번호']])
        if t and not t.startswith('0') and not re.match(r'1[5-9]\d\d', t):
            a = area(x[I['시도코드명']].strip(), x[I['시군구코드명']].strip())
            if a: t = a + '-' + t
        cn = x[I['종별코드명']].strip()
        rows.append([x[I['요양기관명']].strip(), k, lon, lat, t, '' if cn in ('의원', '병원', '약국') else cn])
out = os.path.join(os.path.dirname(__file__), '..', 'data/life/src/medical.json.gz')
json.dump(rows, gzip.open(out, 'wt', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(rows), collections.Counter(r[1] for r in rows))
