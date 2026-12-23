# 전국 아파트 전세·월세 실거래 모으기 (국토교통부_아파트 전월세 실거래가 자료, 공공데이터포털 · 매매와 별도 활용신청)
#
# 사용법
#   python scripts/rent_fetch.py auto   ← 매일 : 처음이면 12개월을 이어 받기(하루 한도 안에서), 다 받았으면 이번 달·지난달만 갱신
#   python scripts/rent_fetch.py 12     ← 처음부터 새로 (최근 12개월)
#
# 결과 : data/apt/rent/{시군구5}/{읍면동5}.json  ← {sgg, umd, updated, cx: {"지번|단지명": [[계약일, 전용㎡, 층, 보증금(만원), 월세(만원), 구분, 종전 보증금, 종전 월세], …]}}
#          · 구분 : 1 신규 · 2 갱신 · 0 적혀 있지 않음 · 종전 보증금·월세는 갱신 계약에만 (신고된 값 그대로)
#          · 단지별로 묶어서 이름·지번을 줄마다 되풀이하지 않음 (사이트 전체 크기가 GitHub Pages 한도 1GB 안에 들게)
#        data/apt/rent/_progress.json  ← 이어 받기 목록 (다 끝나면 지워짐)
#        data/apt/rentgb/{계약월}.json  ← 경북만 달마다 한 파일로 계속 쌓음 (2025년 1월부터 · 소식지와 통합본의 전년 비교용 · 사이트 화면은 안 읽음)
#          {ym, updated, sgg: {시군구5: {"지번|단지명": [줄, …]}}}  · 줄 모양은 위와 같음 · 계약이 없던 시군구도 빈칸으로 적어 두어 다시 받지 않음
# 보관 : RENT_KEEP 개월 (기본 12) · 매매(5년)보다 거래가 훨씬 많아서 짧게 둠
import os, sys, json, time, datetime, glob, re, urllib.request, urllib.parse, xml.etree.ElementTree as ET
import apt_home  # noqa: F401  (실거래 자료는 저장소 「apt」에서 모음 · 옛 자리에서는 바로 끝냄)
sys.path.insert(0, os.path.dirname(__file__))
import kr_relay  # noqa: F401

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
ARG = sys.argv[1] if len(sys.argv) > 1 else 'auto'
KEEP = int(os.environ.get('RENT_KEEP', '12'))
BUDGET = int(os.environ.get('RENT_BUDGET', '6500'))
URLS = ['https://apis.data.go.kr/1613000/RTMSDataSvcAptRent/getRTMSDataSvcAptRent',
        'http://apis.data.go.kr/1613000/RTMSDataSvcAptRent/getRTMSDataSvcAptRent']
URL = URLS[0]
APT = os.path.join(os.path.dirname(__file__), '..', 'data', 'apt')
OUT = os.path.join(APT, 'rent')
PROG = os.path.join(OUT, '_progress.json')
GBD = os.path.join(APT, 'rentgb'); GBFROM = os.environ.get('RENT_GB_FROM', '202501')   # 경북 전월세를 쌓기 시작하는 달
calls = 0; first = True

def sgg_list():
    # 시군구 목록은 매매 스크립트 것을 그대로 (새로 찾은 코드 _codes.json 포함 · 없어진 코드는 뺌)
    src = open(os.path.join(os.path.dirname(__file__), 'apt_fetch.py'), encoding='utf-8').read()
    base = re.findall(r"'(\d{5})'", src[src.index('SGG = ['):src.index('# 행정구역이 바뀐 곳')])
    cf = os.path.join(APT, '_codes.json')
    extra = json.load(open(cf, encoding='utf-8')).get('codes', []) if os.path.exists(cf) else []
    dead = {'28110', '28140', '28260', '41590'} | {c for c in base if c[:2] in ('29', '46')}
    return [c for c in dict.fromkeys(base + extra) if c not in dead]

def months(n):
    d = datetime.date.today().replace(day=1); out = []
    for _ in range(n):
        out.append(d.strftime('%Y%m')); d = (d - datetime.timedelta(days=1)).replace(day=1)
    return out

def g(it, *names):
    for n in names:
        e = it.find(n)
        if e is not None and e.text and e.text.strip(): return e.text.strip()
    return ''

class OutOfBudget(Exception): pass
class Skip(Exception): pass   # 네 번 해도 안 되는 곳 : 건너뛰고 맨 끝에 다시

def call(sgg, ym, page):
    global calls, first, URL
    if calls >= BUDGET: raise OutOfBudget()
    q = urllib.parse.urlencode({'serviceKey': KEY, 'LAWD_CD': sgg, 'DEAL_YMD': ym, 'numOfRows': 1000, 'pageNo': page})
    for t in range(4):
        try:
            calls += 1
            with urllib.request.urlopen(URL + '?' + q, timeout=40) as r: x = r.read(); break
        except Exception as e:
            if first and URL != URLS[-1]: URL = URLS[-1]; print('다른 주소로 다시 :', URL, e, flush=True); continue
            print('  재시도', sgg, ym, e, flush=True); time.sleep(3 + 5 * t)
    else: raise Skip(f'{sgg} {ym}')
    txt = x.decode('utf-8', 'replace')
    if first: print('첫 응답 예시:', txt[:500], flush=True); first = False
    if 'LIMITED' in txt or 'EXCEEDS' in txt: print('오늘 호출 한도에 닿았어요'); raise OutOfBudget()
    try: root = ET.fromstring(x)
    except ET.ParseError: raise SystemExit(f'{sgg} {ym} 응답이 XML이 아니에요 (인증키·활용신청 확인): {txt[:300]}')
    code = g(root, './/resultCode')
    if code == '22': raise OutOfBudget()
    if code not in ('00', '000'): raise SystemExit(f'{sgg} {ym} 오류 {code} {g(root, ".//resultMsg")} {txt[:300]}')
    return root

def fetch(sgg, ym):
    rows, page = [], 1
    while True:
        root = call(sgg, ym, page); items = root.findall('.//item'); rows += items
        if page * 1000 >= int(g(root, './/totalCount') or 0) or not items: return rows
        page += 1; time.sleep(0.2)

def norm_jb(s):
    s = (s or '').replace(' ', '')
    if '-' in s:
        a, b = s.split('-', 1); b = b.lstrip('0') or '0'
        s = (a.lstrip('0') or '0') + ('' if b == '0' else '-' + b)
    else: s = s.lstrip('0') or s
    return s

def man(s):
    s = (s or '').replace(',', '').strip()
    return int(s) if s.isdigit() else 0

def umd_map(sgg):
    # 읍면동 이름 → 코드 : 매매 자료(data/apt/{시군구}/)에 이미 있는 짝을 씀 (전월세 응답에는 이름만 오는 경우가 있어서)
    m = {}
    for f in glob.glob(os.path.join(APT, sgg, '*.json')):
        for r in json.load(open(f, encoding='utf-8')).get('rows', [])[:50]:
            if r.get('umd') and r.get('umdCd'): m[r['umd']] = r['umdCd']
    return m

def rec(it, um):
    y, mo, d = g(it, 'dealYear'), g(it, 'dealMonth'), g(it, 'dealDay')
    umdNm = g(it, 'umdNm').split(' ')[-1]
    ucd = g(it, 'umdCd') or um.get(umdNm, '00000')
    ct = g(it, 'contractType')
    a = g(it, 'excluUseAr')
    try: a = round(float(a), 2)
    except ValueError: a = 0
    row = [f'{y}{int(mo or 0):02d}{int(d or 0):02d}' if y else '', a, g(it, 'floor'), man(g(it, 'deposit')), man(g(it, 'monthlyRent')),
           1 if '신규' in ct else 2 if '갱신' in ct else 0]
    if row[5] == 2 and (g(it, 'preDeposit') or g(it, 'preMonthlyRent')): row += [man(g(it, 'preDeposit')), man(g(it, 'preMonthlyRent'))]
    return ucd, f"{norm_jb(g(it, 'jibun'))}|{g(it, 'aptNm')}", row

def save_sgg(sgg, got, yms):
    # 이번에 받은 달은 갈아 끼우고, KEEP 개월보다 오래된 건 버림
    keep = set(months(KEEP)); d = os.path.join(OUT, sgg); os.makedirs(d, exist_ok=True)
    by, had = {}, {}
    for f in glob.glob(os.path.join(d, '*.json')):
        o = json.load(open(f, encoding='utf-8')); had[os.path.basename(f)[:-5]] = o.get('cx', {})
        for k, rs in o.get('cx', {}).items():
            for r in rs:
                if r[0][:6] in keep and r[0][:6] not in yms: by.setdefault(o['umd'], {}).setdefault(k, []).append(r)
    for ucd, k, r in got:
        if r[0][:6] in keep: by.setdefault(ucd, {}).setdefault(k, []).append(r)
    today = datetime.date.today().isoformat(); n = 0
    key = lambda cx: {k: sorted(json.dumps(r) for r in rs) for k, rs in cx.items()}
    for ucd in had:
        if ucd not in by: os.remove(os.path.join(d, f'{ucd}.json'))
    for ucd, cx in by.items():
        for rs in cx.values(): rs.sort(key=lambda r: r[0], reverse=True); n += len(rs)
        if ucd in had and key(had[ucd]) == key(cx): continue   # 신고가 그대로면 파일도 그대로
        json.dump({'sgg': sgg, 'umd': ucd, 'updated': today, 'cx': cx}, open(os.path.join(d, f'{ucd}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return n

def gb_load(ym):
    f = os.path.join(GBD, f'{ym}.json')
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {'ym': ym, 'updated': '', 'sgg': {}}

def gb_put(sgg, ym, got):   # 경북 한 시군구·한 달을 통째로 갈아 끼움 (그대로면 파일도 그대로)
    cx = {}
    for _, k, r in got:
        if r[0][:6] == ym: cx.setdefault(k, []).append(r)
    cx = {k: sorted(cx[k], key=json.dumps, reverse=True) for k in sorted(cx)}
    o = gb_load(ym)
    if o['sgg'].get(sgg) == cx: return
    o['sgg'][sgg] = cx; o['updated'] = datetime.date.today().isoformat(); os.makedirs(GBD, exist_ok=True)
    json.dump(o, open(os.path.join(GBD, f'{ym}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

def gb_fill():   # 경북에서 아직 못 받은 지난달들 채우기 (처음 한 번 550번쯤 부르고, 그다음부터는 할 일이 없음)
    ms = [m for m in reversed(months(240)) if m >= GBFROM]; codes = [c for c in sgg_list() if c.startswith('47')]
    miss = [(m, c) for m in ms for c in codes if c not in gb_load(m)['sgg']]
    if not miss: return
    print(f'경북 지난 전월세 채우기 : {miss[0][0]}부터 {len(miss)}번 받을 것 남음', flush=True); row = n = 0; bad = []
    for i, (m, c) in enumerate(miss):
        try: got = [rec(it, {}) for it in fetch(c, m)]; row = 0
        except Skip as e:
            row += 1; bad.append(f'{c} {m}')
            if row >= 6: print('국토부 서버가 계속 끊겨서 지난 자료는 여기까지. 다음 실행에서 이어서 받아요', flush=True); return
            continue
        gb_put(c, m, got); n += len(got)
        if i + 1 == len(miss) or miss[i + 1][0] != m: print(f'  {m} 받음 · 지금까지 계약 {n:,}건 · 누적 호출 {calls}', flush=True)
        time.sleep(0.15)
    print(f'경북 지난 전월세 다 받았어요 : {n:,}건' if not bad else f'경북 지난 전월세 {n:,}건 받음 · 못 받은 {len(bad)}번은 다음 실행에서 다시', flush=True)

def one(sgg, yms):
    um = umd_map(sgg); got = []
    for ym in yms:
        got += [rec(it, um) for it in fetch(sgg, ym)]; time.sleep(0.15)
    if sgg.startswith('47'):
        for ym in yms:
            if ym >= GBFROM: gb_put(sgg, ym, got)
    return save_sgg(sgg, got, set(yms)), len(got)

def daily():
    if not KEY: raise SystemExit('DATA_GO_KR_KEY 가 없어요')
    os.makedirs(OUT, exist_ok=True)
    prog = json.load(open(PROG, encoding='utf-8')) if os.path.exists(PROG) else None
    have = [p for p in glob.glob(os.path.join(OUT, '[0-9]' * 5)) if os.listdir(p)]
    if ARG != 'auto': prog = {'months': months(int(ARG)), 'done': []}
    elif not prog: prog = {'months': months(KEEP) if not have else months(3 if datetime.date.today().day == 5 else 2), 'done': []}
    yms = prog['months']; todo = [c for c in sgg_list() if c not in prog['done']]
    print(f'{len(yms)}개월 ({yms[-1]}~{yms[0]}) · 남은 시군구 {len(todo)}곳 · 이번 실행 호출 한도 {BUDGET}', flush=True)
    total = 0; late, left, row = set(), [], 0
    try:
        while todo:
            sgg = todo.pop(0)
            # 아직 한 번도 못 받은 시군구는 보관 기간 전체를 통째로
            ys = yms if os.path.isdir(os.path.join(OUT, sgg)) else months(KEEP)
            if calls + len(ys) > BUDGET: raise OutOfBudget()
            try: n, got = one(sgg, ys); row = 0
            except Skip as e:
                row += 1
                if row >= 6: raise SystemExit('국토부 서버가 계속 끊겨서 멈춰요. 받은 데까지 저장하고 다음 실행에서 이어서 받아요')
                if sgg in late: print(sgg, '이번엔 못 받았어요 (다음 실행에서 다시)', e, flush=True); left.append(sgg); continue
                late.add(sgg); todo.append(sgg); print(sgg, '자꾸 끊겨서 뒤로 미뤄요', e, flush=True); time.sleep(20); continue
            total += got; prog['done'].append(sgg)
            json.dump(prog, open(PROG, 'w', encoding='utf-8'), ensure_ascii=False)
            print(sgg, '새로', got, '건 · 보관', n, '건 · 누적 호출', calls, flush=True)
    except OutOfBudget:
        json.dump(prog, open(PROG, 'w', encoding='utf-8'), ensure_ascii=False)
        print(f'이번엔 여기까지 (호출 {calls}번). 끝낸 시군구 {len(prog["done"])}곳. 다음 실행에서 이어서 받아요.'); return
    if left:
        json.dump(prog, open(PROG, 'w', encoding='utf-8'), ensure_ascii=False)
        print(f'거의 다 받았어요. 못 받은 곳 {len(left)}곳({", ".join(left[:10])})은 다음 실행에서 이어서 받아요. 호출 {calls}번'); return
    os.remove(PROG) if os.path.exists(PROG) else None
    print(f'다 받았어요. 이번에 받은 계약 {total:,}건 · 호출 {calls}번')

def main():
    daily()   # 전국 최근 자료 먼저 (사이트가 읽는 것)
    try: gb_fill()
    except OutOfBudget: print('오늘 호출 한도까지 받았어요. 경북 지난 전월세는 다음 실행에서 이어서 받아요')

if __name__ == '__main__': main()
