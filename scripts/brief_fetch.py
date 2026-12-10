# 「경북 부동산 동향」(월간) 재료 모으기 : 부동산원 R-ONE + 통계청 KOSIS → data/brief/
#   · R-ONE (REB_KEY, 지가변동률 받는 키 그대로) : 토지 거래량 · 순수토지 거래량 · 주택 매매 거래량 · 전월세 거래량 · 매매·전월세 가격지수
#   · KOSIS (KOSIS_KEY) : 미분양 주택 · 주택 인허가 · 착공 · 준공 (국토교통부 주택통계, 시군구별)
#   통계표 번호를 미리 박아 두지 않고 이름으로 찾음 (기관이 번호를 바꿔도 버티게) → 고른 표는 로그와 data/brief/_tables.json 에 남김
#   경북(시군 포함)·전국 줄만 남김 · 최근 25개월 (전년 동월 비교용)
#   처음 몇 번은 '시험' 성격 : 응답 모양을 로그에 찍음 → 맞으면 그대로 매달 자동
import os, sys, json, re, time, datetime, urllib.request, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))

REB_KEY = os.environ.get('REB_KEY', '').strip()
KOSIS_KEY = os.environ.get('KOSIS_KEY', '').strip()
RELAY = os.environ.get('RELAY_URL', '').strip().rstrip('/'); SECRET = os.environ.get('RELAY_SECRET', '').strip()
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'brief'); os.makedirs(OUT, exist_ok=True)
N = 25
GB = re.compile(r'경북|경상북도')

def months(n):
    d = datetime.date.today().replace(day=1); out = []
    for _ in range(n):
        d = (d - datetime.timedelta(days=1)).replace(day=1); out.append(d.strftime('%Y%m'))
    return out[::-1]   # 지난달까지 (이번 달은 아직 공표 전)

def get(url, tries=5):
    # 직접 받아 보고, 막히면(해외 서버) 서울 중계소로
    last = None
    for t in range(tries):
        for via in ('direct', 'relay'):
            if via == 'relay' and not (RELAY and SECRET): continue
            try:
                req = urllib.request.Request(url if via == 'direct' else RELAY + '?u=' + urllib.parse.quote(url, safe=''),
                                             headers={'User-Agent': 'Mozilla/5.0 (naeddang-boiso data bot)', **({'x-relay-secret': SECRET, 'x-region': 'ap-northeast-2'} if via == 'relay' else {})})
                with urllib.request.urlopen(req, timeout=90) as r: return r.read().decode('utf-8', 'replace')
            except Exception as e: last = e
        time.sleep(2 + 4 * t)
    raise RuntimeError(f'받기 실패 {url[:120]} : {last}')

# ───────── R-ONE ─────────
REB = 'https://www.reb.or.kr/r-one/openapi/'
def reb_rows(d):
    if isinstance(d, dict):
        for k, v in d.items():
            if k.lower() == 'row' and isinstance(v, list): return v
            r = reb_rows(v)
            if r is not None: return r
    elif isinstance(d, list):
        for v in d:
            r = reb_rows(v)
            if r is not None: return r
    return None

def reb(path, **p):
    out, page = [], 1
    while True:
        txt = get(REB + path + '?' + urllib.parse.urlencode(dict(p, KEY=REB_KEY, Type='json', pIndex=page, pSize=1000)))
        try: rows = reb_rows(json.loads(txt)) or []
        except ValueError: print('  R-ONE 응답이 JSON이 아님 :', txt[:200]); return out
        out += rows
        if len(rows) < 1000 or page > 60: return out
        page += 1; time.sleep(1)

# 찾을 통계표 : (이름표, 꼭 들어갈 말들, 빼야 할 말) · 월간(MM)만 · 여러 개면 이름이 가장 짧은 것
REB_WANT = [
    ('land_tx',   ['토지', '거래', '행정구역'], r'순수|외국인|허가|지목|용도|규모|매입자|매도자|거주지|연령|건물'),
    ('pure_tx',   ['순수토지', '거래', '행정구역'], r'외국인|허가|지목|용도|규모|매입자|매도자|거주지|연령'),
    ('house_tx',  ['주택', '매매', '거래', '행정구역'], r'외국인|규모|매입자|매도자|거주지|연령|건물'),
    ('rent_tx',   ['전월세', '거래'], r'규모|연령|전환율'),
    ('apt_idx',   ['매매가격지수', '아파트'], r'주간|규모|연령|실거래'),
    ('apt_jidx',  ['전세가격지수', '아파트'], r'주간|규모|연령'),
]

def reb_part(yms, chosen):
    if not REB_KEY: print('REB_KEY 가 없어 R-ONE은 건너뜀'); return
    tbl = reb('SttsApiTbl.do')
    print(f'R-ONE 통계표 {len(tbl)}개', flush=True)
    if tbl: print('  예시 :', json.dumps(tbl[0], ensure_ascii=False)[:300])
    for key, must, bad in REB_WANT:
        c = [t for t in tbl if all(m in str(t.get('STATBL_NM', '')) for m in must) and not re.search(bad, str(t.get('STATBL_NM', '')))
             and ('MM' in json.dumps(t) or '(월)' in str(t.get('STATBL_NM', '')))]
        c.sort(key=lambda t: (not str(t.get('STATBL_NM', '')).startswith('(월)'), len(str(t.get('STATBL_NM', '')))))
        print(f'  [{key}] 후보 {len(c)} :', ' / '.join(f"{t.get('STATBL_ID')} {t.get('STATBL_NM')}" for t in c[:6]), flush=True)
        if not c: continue
        t = c[0]; sid = t.get('STATBL_ID')
        rows = reb('SttsApiTblData.do', STATBL_ID=sid, DTACYCLE_CD='MM', START_WRTTIME=yms[0], END_WRTTIME=yms[-1])
        if rows: print(f'  [{key}] {sid} 응답 예시 :', json.dumps(rows[0], ensure_ascii=False)[:300])
        keep = [{'r': r.get('CLS_FULLNM') or r.get('CLS_NM'), 'i': r.get('ITM_NM'), 'u': r.get('UI_NM'), 'm': str(r.get('WRTTIME_IDTFR_ID', ''))[:6], 'v': r.get('DTA_VAL')}
                for r in rows if GB.search(str(r.get('CLS_FULLNM') or r.get('CLS_NM') or '')) or str(r.get('CLS_NM', '')).strip() in ('전국', '지방', '수도권')]
        json.dump({'src': '한국부동산원 R-ONE', 'id': sid, 'name': t.get('STATBL_NM'), 'rows': keep}, open(os.path.join(OUT, f'{key}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        chosen[key] = {'src': 'R-ONE', 'id': sid, 'name': t.get('STATBL_NM'), 'rows': len(keep)}
        print(f'  [{key}] 경북·전국 {len(keep):,}줄 저장', flush=True)

# ───────── KOSIS ─────────
KOS = 'https://kosis.kr/openapi/'
KOSIS_WANT = [   # (이름표, 검색어, 표 이름에 꼭 들어갈 말, 빼야 할 말)
    ('unsold',     '미분양주택현황', ['미분양', '시군구'], r'공사완료|준공후|규모|사업주체'),
    ('unsold_done', '준공후 미분양', ['준공후', '미분양'], r'규모|사업주체'),
    ('permit',     '주택건설인허가실적', ['인허가', '시군구'], r'규모|유형|사업주체|연도'),
    ('start',      '주택 착공실적', ['착공', '시군구'], r'규모|유형|사업주체|연도'),
    ('done',       '주택 준공실적', ['준공', '시군구'], r'규모|유형|사업주체|연도|미분양'),
]

def kos(path, **p):
    txt = get(KOS + path + '?' + urllib.parse.urlencode(dict(p, apiKey=KOSIS_KEY, format='json', jsonVD='Y')))
    try: return json.loads(txt)
    except ValueError: print('  KOSIS 응답이 JSON이 아님 :', txt[:300]); return []

def kosis_part(yms, chosen):
    if not KOSIS_KEY: print('KOSIS_KEY 가 없어 KOSIS는 건너뜀'); return
    for key, q, must, bad in KOSIS_WANT:
        res = kos('statisticsSearch.do', method='getList', searchNm=q, orgId='116', resultCount='50', startCount='1', sort='RANK')
        if isinstance(res, dict): print(f'  [{key}] 검색 오류 :', json.dumps(res, ensure_ascii=False)[:300]); continue
        c = [r for r in res if all(m in str(r.get('TBL_NM', '')) for m in must) and not re.search(bad, str(r.get('TBL_NM', '')))]
        print(f'  [{key}] 검색 {len(res)} · 후보 {len(c)} :', ' / '.join(f"{r.get('TBL_ID')} {r.get('TBL_NM')}" for r in c[:6]) or ' / '.join(f"{r.get('TBL_ID')} {r.get('TBL_NM')}" for r in res[:6]), flush=True)
        if not c: continue
        t = c[0]
        d = kos('Param/statisticsParameterData.do', method='getList', orgId=t.get('ORG_ID', '116'), tblId=t['TBL_ID'], itmId='ALL', objL1='ALL', objL2='ALL', objL3='ALL',
                prdSe='M', startPrdDe=yms[0], endPrdDe=yms[-1])
        if isinstance(d, dict): print(f'  [{key}] 자료 오류 :', json.dumps(d, ensure_ascii=False)[:300]); continue
        if d: print(f'  [{key}] {t["TBL_ID"]} 응답 예시 :', json.dumps(d[0], ensure_ascii=False)[:300])
        keep = []
        for r in d:
            reg = ' '.join(str(r.get(k, '')) for k in ('C1_NM', 'C2_NM', 'C3_NM'))
            if GB.search(reg) or re.search(r'전국|^계$|합계', str(r.get('C1_NM', ''))):
                keep.append({'r': reg.strip(), 'i': r.get('ITM_NM'), 'u': r.get('UNIT_NM'), 'm': str(r.get('PRD_DE', ''))[:6], 'v': r.get('DT')})
        json.dump({'src': '국토교통부(KOSIS)', 'id': t['TBL_ID'], 'name': t.get('TBL_NM'), 'rows': keep}, open(os.path.join(OUT, f'{key}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        chosen[key] = {'src': 'KOSIS', 'id': t['TBL_ID'], 'name': t.get('TBL_NM'), 'rows': len(keep)}
        print(f'  [{key}] 경북·전국 {len(keep):,}줄 저장', flush=True)

def main():
    yms = months(N); chosen = {}
    print(f'기간 {yms[0]}~{yms[-1]}', flush=True)
    for part in (reb_part, kosis_part):
        try: part(yms, chosen)
        except Exception as e: print('  실패 :', part.__name__, e, flush=True)
    json.dump({'updated': datetime.date.today().isoformat(), 'months': yms, 'tables': chosen}, open(os.path.join(OUT, '_tables.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('고른 표 :', json.dumps(chosen, ensure_ascii=False))
    if not chosen: raise SystemExit('받은 표가 없어요 (로그의 응답 예시 확인)')

if __name__ == '__main__': main()
