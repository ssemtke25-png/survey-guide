# 「경북 부동산 동향」(월간) 재료 모으기 : 부동산원 R-ONE + 통계청 KOSIS → data/brief/
#   · R-ONE (REB_KEY, 지가변동률 받는 키 그대로) : 토지 거래량 · 순수토지 거래량 · 주택 매매 거래량 · 전월세 거래량 · 매매·전월세 가격지수
#   · KOSIS (KOSIS_KEY) : 미분양·인허가·착공·준공 — only=kosis 일 때만 (표 짜임을 먼저 받아 경북·시군만 골라 받음)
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

ROUTE = {}   # 주소(호스트)별로 마지막에 된 길(direct/relay)을 기억해 먼저 씀
def get(url, tries=5, wait=90):
    # 직접 받아 보고, 막히면(해외 서버) 서울 중계소로
    last = None
    host = urllib.parse.urlsplit(url).netloc
    order = ('relay', 'direct') if ROUTE.get(host) == 'relay' else ('direct', 'relay')
    for t in range(tries):
        for via in order:
            if via == 'relay' and not (RELAY and SECRET): continue
            try:
                req = urllib.request.Request(url if via == 'direct' else RELAY + '?u=' + urllib.parse.quote(url, safe=''),
                                             headers={'User-Agent': 'Mozilla/5.0 (naeddang-boiso data bot)', **({'x-relay-secret': SECRET, 'x-region': 'ap-northeast-2'} if via == 'relay' else {})})
                with urllib.request.urlopen(req, timeout=wait) as r:
                    ROUTE[host] = via
                    return r.read().decode('utf-8', 'replace')
            except Exception as e: last = e
        time.sleep(2 + 4 * t)
    safe = re.sub(r'(serviceKey|apiKey|KEY|key)=[^&]+', r'\1=***', url)   # 로그에 인증키가 남지 않게
    raise RuntimeError(f'받기 실패 {safe[:120]} : {str(last)[:120]}')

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

# ───────── 나눠 본 토지거래 (2026-12-11 find 로 찾음) : 매입자 거주지별 · 지목별 · 매입자 연령대별 ─────────
#   이 표들은 지역이 GRP(묶음) 칸에, 나눔(관할시군구내·임야·30대 …)이 CLS 칸에 들어 있어 위와 달리 따로 받음
#   한 달에 2,900~4,640줄이라 달마다 따로 받음 (최근 13개월 : 이번 달·전월·전년 같은 달)
EXTRA = [('buyer_home', 'A_2024_00650', '(월) 매입자거주지별 토지거래현황'),
         ('land_jimok', 'A_2024_00649', '(월) 지목별 토지거래현황'),
         ('buyer_age',  'T255583137857789', '(월) 매입자연령대별 토지매매거래현황')]
def _reg(r):   # 지역 칸 찾기 : 경북·전국이 들어 있는 칸이 지역, 나머지가 나눔
    for f, g in (('GRP_FULLNM', 'CLS_NM'), ('GRP_NM', 'CLS_NM'), ('CLS_FULLNM', 'GRP_NM'), ('CLS_NM', 'GRP_NM')):
        v = str(r.get(f) or '').strip()
        if v and (GB.search(v) or v in ('전국', '지방', '수도권')): return v, str(r.get(g) or '').strip()
    return None, None
def extra_part(yms, chosen):
    if not REB_KEY: print('REB_KEY 가 없어 나눠 본 토지거래는 건너뜀'); return
    for key, sid, name in EXTRA:
        keep, first, regs = [], True, set()
        for m in yms[-13:]:
            try: rows = reb('SttsApiTblData.do', STATBL_ID=sid, DTACYCLE_CD='MM', START_WRTTIME=m, END_WRTTIME=m)
            except Exception as e: print(f'  [{key}] {m} 받기 실패', e, flush=True); continue
            if rows and first:
                first = False; print(f'  [{key}] {sid} 응답 예시 :', json.dumps(rows[0], ensure_ascii=False)[:400], flush=True)
            for r in rows:
                g, c = _reg(r)
                if g is None: continue
                regs.add(g); keep.append({'r': g, 'c': c, 'i': r.get('ITM_NM'), 'm': str(r.get('WRTTIME_IDTFR_ID', ''))[:6], 'v': r.get('DTA_VAL')})
            time.sleep(1)
        if not keep: print(f'  [{key}] 경북 줄이 없어요 (위 응답 예시 확인)', flush=True); continue
        json.dump({'src': '한국부동산원 R-ONE', 'id': sid, 'name': name, 'rows': keep}, open(os.path.join(OUT, f'{key}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        chosen[key] = {'src': 'R-ONE', 'id': sid, 'name': name, 'rows': len(keep)}
        ms = sorted({k['m'] for k in keep})
        print(f'  [{key}] {len(keep):,}줄 저장 · {ms[0]}~{ms[-1]} · 지역 {len(regs)}곳 :', ' / '.join(sorted(regs)[:30]), flush=True)

# ───────── KOSIS ─────────
KOS = 'https://kosis.kr/openapi/'
# 표 번호 고정 (2026-12-11 로그로 확인 : 이름으로 찾으니 「시·군·구」 「공사완료후」 「월계」 같은 표기 차이로 놓쳤음)
KOSIS_WANT = [   # (이름표, 통계표 ID, 설명)
    ('unsold',      'DT_MLTM_2082', '시·군·구별 미분양현황'),
    ('permit',      'DT_MLTM_1946', '부문별 주택건설 인허가실적(월별 누계)'),
    ('start',       'DT_MLTM_5386', '주택건설 착공실적(월계)'),
    ('done',        'DT_MLTM_5372', '주택건설 준공실적(월계)'),
    # 국내인구이동통계 (국가데이터처, orgId 101) : 시군구별 전입·전출·순이동 · 성별·연령은 '계'만 받아 칸 수를 줄임
    ('move',        'DT_1B26001',   '시군구/성/연령(5세)별 이동자수', {'org': '101', 'total': True, 'keep_all': True}),
]

def kos(path, **p):
    txt = get(KOS + path + '?' + urllib.parse.urlencode(dict(p, apiKey=KOSIS_KEY, format='json', jsonVD='Y')))
    try: return json.loads(txt)
    except ValueError: print('  KOSIS 응답이 JSON이 아님 :', txt[:300]); return []

def kos_meta(tbl, org='116'):
    # 표의 나눔(분류) 짜임을 먼저 받음 : 분류가 몇 단계인지, 지역 분류에서 전국·경북·경북 시군 코드가 무엇인지
    m = kos('statisticsData.do', method='getMeta', type='ITM', orgId=org, tblId=tbl)
    if not isinstance(m, list) or not m: print('    짜임(메타) 못 받음 :', json.dumps(m, ensure_ascii=False)[:200]); return None
    lv = {}
    for r in m:
        oid, sn = r.get('OBJ_ID'), str(r.get('OBJ_ID_SN') or '')
        if not oid or oid == 'ITEM' or not sn.isdigit(): continue
        lv.setdefault(int(sn), {'id': oid, 'nm': r.get('OBJ_NM'), 'it': []})['it'].append((str(r.get('ITM_ID')), str(r.get('ITM_NM')), str(r.get('UP_ITM_ID') or '')))
    for k in sorted(lv): print(f"    분류{k} {lv[k]['nm']} {len(lv[k]['it'])}가지 :", ' / '.join(n for _, n, _ in lv[k]['it'][:12]))
    return [lv[k] for k in sorted(lv)]

def kos_data(tbl, yms, org='116', total=False):
    L = kos_meta(tbl, org)
    obj = {}
    if L:
        for i, o in enumerate(L[:8], 1):
            ids = [c for c, n, _ in o['it'] if GB.search(n)]
            if ids:   # 지역 분류 : 전국(계)·경북·경북 아래 시군만 골라 셀 수를 줄임 (4만 셀 넘으면 거절됨)
                g = set(ids); sub = [c for c, n, up in o['it'] if up in g]
                top = [c for c, n, _ in o['it'] if re.search(r'^(전국|계|합계|총계)$', n.strip())]
                obj[f'objL{i}'] = '+'.join(dict.fromkeys(top + ids + sub)) + '+'
                print(f'    지역 분류{i} : 전국 {len(top)} · 경북 {len(ids)} · 경북 시군 {len(sub)}')
            else:
                tot = [c for c, n, _ in o['it'] if re.search(r'^(계|전체|합계|총계|성별\s*계|연령\s*계)$', n.strip())] if total else []
                obj[f'objL{i}'] = (tot[0] + '+') if tot else 'ALL'
                if tot: print(f"    분류{i} {o['nm']} : 계만")
    else: obj = {'objL1': 'ALL'}
    # 한 번에 4만 칸까지라 많으면 기간을 나눠 받음 (25개월 → 12·6·3·1개월씩)
    for step in (len(yms), 12, 6, 3, 1):
        out, bad = [], False
        for i in range(0, len(yms), step):
            part = yms[i:i + step]
            d = kos('Param/statisticsParameterData.do', method='getList', orgId=org, tblId=tbl, itmId='ALL', prdSe='M', startPrdDe=part[0], endPrdDe=part[-1], **obj)
            if isinstance(d, dict):
                print(f'    {tbl} {part[0]}~{part[-1]} 오류 :', json.dumps(d, ensure_ascii=False)[:200]); bad = True; break
            out += d
        if not bad: return out
    return []

def kosis_part(yms, chosen):
    if not KOSIS_KEY: print('KOSIS_KEY 가 없어 KOSIS는 건너뜀'); return
    for key, tbl, desc, *opt in KOSIS_WANT:
        opt = opt[0] if opt else {}
        d = kos_data(tbl, yms, opt.get('org', '116'), opt.get('total', False))
        print(f'  [{key}] {tbl} {desc} : {len(d):,}줄', flush=True)
        if not d: continue
        print(f'  [{key}] 응답 예시 :', json.dumps(d[0], ensure_ascii=False)[:400])
        for k in ('C1_NM', 'C2_NM', 'C3_NM', 'ITM_NM'):
            v = sorted({str(r.get(k)) for r in d if r.get(k)})
            if v: print(f'    {k} {len(v)}가지 :', ' / '.join(v[:25]), flush=True)
        keep = []
        for r in d:
            reg = ' '.join(str(r.get(k, '')) for k in ('C1_NM', 'C2_NM', 'C3_NM'))
            if opt.get('keep_all') or GB.search(reg) or re.search(r'전국|^계$|합계|총계', str(r.get('C1_NM', ''))):
                keep.append({'c1': r.get('C1_NM'), 'c2': r.get('C2_NM'), 'c3': r.get('C3_NM'), 'i': r.get('ITM_NM'), 'u': r.get('UNIT_NM'), 'm': str(r.get('PRD_DE', ''))[:6], 'v': r.get('DT')})
        json.dump({'src': '국가데이터처(KOSIS)' if opt.get('org') == '101' else '국토교통부(KOSIS)', 'id': tbl, 'name': desc, 'rows': keep}, open(os.path.join(OUT, f'{key}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        chosen[key] = {'src': 'KOSIS', 'id': tbl, 'name': desc, 'rows': len(keep)}
        print(f'  [{key}] 경북·전국 {len(keep):,}줄 저장', flush=True)

# ───────── 건축HUB 주택인허가 (주택건설사업계획승인) : 경북 법정동을 한 바퀴 돌며 쓸어 담음 → data/brief/hub/{시군구코드}.json ─────────
#   · 법정동 목록 : 행정안전부 행정표준코드(법정동코드) API → data/brief/hub/_bjd.json (60일마다 새로)
#   · 건축HUB 는 시군구+법정동 코드를 같이 넣어야 답함 (2026-12-15 시험으로 확인) · 하루 1만 번 한도 → 한 바퀴 약 5~6천 번
#   · 개인정보 없음 : 사업 단위 정보(대지 위치·사업명·세대수·승인일·착공일)만 저장
HUB = 'https://apis.data.go.kr/1613000/HsPmsHubService/getHpBasisOulnInfo'
BJD = 'https://apis.data.go.kr/1741000/StanReginCd/getStanReginCdList'
HUB_DIR = os.path.join(OUT, 'hub')
GB_SGG = ['47111', '47113', '47130', '47150', '47170', '47190', '47210', '47230', '47250', '47280', '47290', '47730', '47750', '47760',
          '47770', '47820', '47830', '47840', '47850', '47900', '47920', '47930', '47940']   # 경북 22개 시군 (포항 남·북구)

def bjd_list(key):
    f = os.path.join(HUB_DIR, '_bjd.json')
    if os.path.exists(f):
        o = json.load(open(f, encoding='utf-8'))
        if (datetime.date.today() - datetime.date.fromisoformat(o['made'])).days < 60 and o.get('codes'): return o['codes']
    codes, page = {}, 1
    while True:
        q = urllib.parse.urlencode({'serviceKey': key, 'pageNo': page, 'numOfRows': 1000, 'type': 'json', 'locatadd_nm': '경상북도'}, safe='%')
        d = json.loads(get(BJD + '?' + q))
        rows = []
        for part in d.get('StanReginCd', []): rows += part.get('row', [])
        if page == 1:
            try: print('  법정동 목록 전체', d['StanReginCd'][0]['head'][0]['totalCount'], '개')
            except Exception: print('  법정동 목록 응답 :', json.dumps(d, ensure_ascii=False)[:300])
        for r in rows:
            rc = str(r.get('region_cd', ''))
            if len(rc) == 10 and rc[:5] in GB_SGG and rc[5:8] != '000': codes.setdefault(rc[:5], []).append(rc[5:])
        if len(rows) < 1000: break
        page += 1
    codes = {k: sorted(set(v)) for k, v in codes.items()}
    if not codes: raise RuntimeError('법정동 목록이 비었어요 (법정동코드 API 활용신청 확인)')
    os.makedirs(HUB_DIR, exist_ok=True)
    json.dump({'made': datetime.date.today().isoformat(), 'codes': codes}, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('  법정동', sum(len(v) for v in codes.values()), '곳 (시군구', len(codes), ')')
    return codes

def hub_one(key, sgg, bjd):
    out, page = [], 1
    while True:
        q = urllib.parse.urlencode({'serviceKey': key, 'sigunguCd': sgg, 'bjdongCd': bjd, 'numOfRows': 100, 'pageNo': page, '_type': 'json'}, safe='%')
        d = json.loads(get(HUB + '?' + q))
        b = (d.get('response') or d).get('body') or {}
        it = (b.get('items') or {}).get('item') or [] if isinstance(b.get('items'), dict) else []
        if isinstance(it, dict): it = [it]
        out += it
        if len(it) < 100 or page * 100 >= int(b.get('totalCount') or 0): return out
        page += 1

def hub_part(yms, chosen):
    key = os.environ.get('DATA_GO_KR_KEY', '').strip()
    if not key: print('DATA_GO_KR_KEY 가 없어 건축HUB는 건너뜀'); return
    from concurrent.futures import ThreadPoolExecutor
    codes = bjd_list(key)
    jobs = [(s, b) for s in GB_SGG for b in codes.get(s, [])]
    print(f'  건축HUB 주택인허가 : 법정동 {len(jobs):,}곳 묻기 시작', flush=True)
    res, bad, t0 = {}, [], time.time()
    def work(j):
        try: return j, hub_one(key, *j)
        except Exception as e: return j, e
    with ThreadPoolExecutor(12) as ex:
        for n, (j, r) in enumerate(ex.map(work, jobs), 1):
            if isinstance(r, Exception): bad.append(j)
            else: res.setdefault(j[0], []).extend(r)
            if n % 500 == 0: print(f'    {n:,}/{len(jobs):,} · {int(time.time() - t0)}초 · 못 받음 {len(bad)}', flush=True)
    for j in list(bad):   # 못 받은 곳은 한 번 더 천천히
        try: res.setdefault(j[0], []).extend(hub_one(key, *j)); bad.remove(j)
        except Exception: pass
    if len(bad) > len(jobs) * .05: print(f'  못 받은 곳이 너무 많아({len(bad)}) 저장하지 않음'); return
    os.makedirs(HUB_DIR, exist_ok=True); tot = 0
    for s in GB_SGG:
        seen, rows = set(), []
        for r in res.get(s, []):
            pk = r.get('mgmHsrgstPk')
            if pk in seen: continue
            seen.add(pk)
            g = lambda k: (str(r.get(k) or '').strip())
            rows.append({'pk': pk, 'b': g('bjdongCd'), 'adr': g('platPlc'), 'nm': g('bldNm'), 'u': g('purpsCdNm'), 'dong': r.get('mainBldCnt'),
                         'hh': r.get('totHhldCnt'), 'area': r.get('totArea'), 'ok': g('apprvDay'), 'st': g('stcnsDay'), 'st_p': g('stcnsSchedDay'),
                         'done': g('useInsptDay'), 'del': g('demolExtngGbCdNm'), 'mk': g('crtnDay')})
        json.dump({'src': '국토교통부 건축HUB 주택인허가정보', 'sgg': s, 'made': datetime.date.today().isoformat(), 'rows': rows},
                  open(os.path.join(HUB_DIR, f'{s}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        tot += len(rows)
    print(f'  건축HUB 저장 : {tot:,}건 · 못 받은 법정동 {len(bad)} · {int(time.time() - t0)}초', flush=True)
    chosen['hub'] = {'src': '건축HUB', 'id': 'HsPmsHubService', 'name': '주택인허가 기본개요', 'rows': tot}

# ───────── 건축HUB 건축인허가 (건축허가 전체 · 주택만 골라 저장) → data/brief/arch/{시군구코드}.json ─────────
#   · 2026-12-15 시험 : 시군구+법정동 필수 · 한 번에 100줄까지 · startDate·endDate 로 기간 거르기 됨 (원평동 전체 2,171건 → 39건)
#   · 매달 최근 25개월만 받아 다시 씀 · 주택(단독·공동) 허가만 남김 · 개인정보 없음 (허가 단위 정보)
ARCH = 'https://apis.data.go.kr/1613000/ArchPmsHubService/getApBasisOulnInfo'
ARCH_DIR = os.path.join(OUT, 'arch')
KEEP = re.compile(r'(Day|Cnt|Purps|platPlc|bldNm|Pk$|GbCdNm|totArea|archArea)')

def arch_raw(key, sgg, bjd, d0, d1, page=1, rows=100):
    p = {'serviceKey': key, 'sigunguCd': sgg, 'bjdongCd': bjd, 'numOfRows': rows, 'pageNo': page, '_type': 'json'}
    if d0: p.update(startDate=d0, endDate=d1)
    return get(ARCH + '?' + urllib.parse.urlencode(p, safe='%'), tries=3, wait=25)

def arch_one(key, sgg, bjd, d0, d1):
    out, page = [], 1
    while True:
        txt = arch_raw(key, sgg, bjd, d0, d1, page)
        try: d = json.loads(txt)
        except Exception: raise RuntimeError(f'JSON 아님 ({len(txt)}자) : ' + re.sub(r'\s+', ' ', txt)[:160])
        b = (d.get('response') or d).get('body') or {}
        it = ((b.get('items') or {}).get('item') or []) if isinstance(b.get('items'), dict) else []
        if isinstance(it, dict): it = [it]
        out += it
        if len(it) < 100 or page * 100 >= int(b.get('totalCount') or 0): return out
        page += 1

ARCH_BUDGET = 140 * 60   # 이 시간(초)이 지나면 받은 시군까지만 저장하고 멈춤 → 다음 실행 때 나머지부터 이어받기

def arch_load(s, d0):
    # 앞서 받아 둔 파일 (같은 시작일이거나 더 이른 시작일부터 받은 것) · 없으면 None
    try:
        j = json.load(open(os.path.join(ARCH_DIR, f'{s}.json'), encoding='utf-8'))
        if j.get('from') and j['from'] <= d0: return j
    except Exception: pass
    return None

def arch_save(s, rs, d0, miss=(), old=()):
    # old : 앞서 받아 둔 주택 줄 · miss : 아직 못 받은 법정동 (다음 실행 때 이것만 다시 받음)
    seen, rows, tot = set(), [], 0
    for r in list(rs) + list(old):   # 새로 받은 것 먼저 (같은 허가가 바뀌었으면 새 내용으로)
        pk = r.get('mgmPmsrgstPk') or json.dumps(r, sort_keys=True)[:200]
        if pk in seen: continue
        seen.add(pk); tot += 1
        u = ' '.join(str(r.get(k) or '') for k in r if 'Purps' in k)
        if '주택' not in u: continue   # 단독주택·공동주택만
        rows.append({k: (v.strip() if isinstance(v, str) else v) for k, v in r.items() if KEEP.search(k) and v not in (None, '', ' ')})
    json.dump({'src': '국토교통부 건축HUB 건축인허가정보', 'sgg': s, 'from': d0, 'made': datetime.date.today().isoformat(),
               'miss': sorted(miss), 'rows': rows},
              open(os.path.join(ARCH_DIR, f'{s}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return tot, len(rows)

def arch_part(yms, chosen):
    key = os.environ.get('DATA_GO_KR_KEY', '').strip()
    if not key: print('DATA_GO_KR_KEY 가 없어 건축인허가는 건너뜀'); return
    from concurrent.futures import ThreadPoolExecutor, as_completed
    codes = bjd_list(key)
    d0, d1 = yms[0] + '01', datetime.date.today().strftime('%Y%m%d')
    os.makedirs(ARCH_DIR, exist_ok=True)
    # 시군마다 받는 방법 : 처음(2년치 통째) · 반쯤(못 받은 법정동만) · 다달이(최근 바뀐 것만 받아 합침) · 5일 안에 받음(건너뜀)
    inc0 = (datetime.date.today().replace(day=1) - datetime.timedelta(days=40)).replace(day=1).strftime('%Y%m%d')   # 두 달 전 1일부터 바뀐 것 (넉넉히)
    prev = {s: arch_load(s, d0) for s in GB_SGG}
    def fresh(j): return (datetime.date.today() - datetime.date.fromisoformat(j['made'])).days <= 5
    done_before = [s for s in GB_SGG if prev[s] and not prev[s].get('miss') and fresh(prev[s])]
    todo = [s for s in GB_SGG if s not in done_before]
    want, st, frm, how = {}, {}, {}, {}
    for s in todo:
        p = prev[s]
        if not p: want[s], st[s], frm[s], how[s] = codes.get(s, []), d0, d0, '처음'
        elif p.get('miss'): want[s], st[s], frm[s], how[s] = p['miss'], p['from'], p['from'], '반쯤'
        else: want[s], st[s], frm[s], how[s] = codes.get(s, []), inc0, p['from'], '다달이'
    jobs = [(s, b) for s in todo for b in want[s]]
    hc = {k: sum(1 for s in todo if how[s] == k) for k in ('처음', '반쯤', '다달이')}
    print(f'  건축HUB 건축인허가 : 법정동 {len(jobs):,}곳 · 끝 {d1} · 건너뜀 {len(done_before)} · 처음 {hc["처음"]} · 반쯤 {hc["반쯤"]} · 다달이(변경일 {inc0}부터) {hc["다달이"]}', flush=True)
    if not jobs: chosen['arch'] = {'src': '건축HUB', 'id': 'ArchPmsHubService', 'name': '건축인허가 기본개요(주택)'}; return
    # 먼저 몇 가지로 받아 보고, 안 되면 바로 멈춤 (몇 시간 헛돌지 않게)
    last_m = (datetime.date.today().replace(day=1) - datetime.timedelta(days=1)).strftime('%Y%m%d')
    tests = [('시험(원평동·이번 기간)', '47190', '10100', d0, d1), ('시험(원평동·지난달 말까지)', '47190', '10100', d0, last_m),
             ('시험(원평동·11월 한 달)', '47190', '10100', '20261101', '20261130'), (f'시험(첫 곳 {jobs[0][0]}-{jobs[0][1]})', jobs[0][0], jobs[0][1], d0, d1)]
    ok = {}
    for lab, a, b, x0, x1 in tests:
        t0 = time.time()
        try: txt = arch_raw(key, a, b, x0, x1, rows=10)
        except Exception as e: print(f'  {lab} : 받기 실패 {str(e)[:150]}', flush=True); continue
        try:
            bd = json.loads(txt).get('response', {}); hd = bd.get('header', {}); bb = bd.get('body', {}) or {}
            print(f'  {lab} : {hd.get("resultCode")} {hd.get("resultMsg")} · 전체 {bb.get("totalCount")}건 · {time.time() - t0:.1f}초 · 길 {ROUTE}', flush=True)
            ok[lab] = True
        except Exception:
            print(f'  {lab} : JSON 아님 ({len(txt)}자) {re.sub(chr(92) + "s+", " ", txt)[:200]!r}', flush=True)
    if not ok.get('시험(원평동·이번 기간)'):
        if ok.get('시험(원평동·지난달 말까지)'): d1 = last_m; print(f'  → 끝 날짜를 {d1}로 바꿔 받음', flush=True)
        else: print('  → 시험부터 안 돼서 멈춤'); return
    left = {s: len(want[s]) for s in todo}
    res, bad, err, saved, t0, last, got = {}, {}, {}, [], time.time(), time.time(), {}
    stop = False
    def work(j):
        if time.time() - t0 > ARCH_BUDGET: return j, TimeoutError('시간 다 됨')
        try: return j, arch_one(key, j[0], j[1], st[j[0]], d1)
        except Exception as e: return j, e
    with ThreadPoolExecutor(8) as ex:
        futs = [ex.submit(work, j) for j in jobs]
        for n, f in enumerate(as_completed(futs), 1):
            j, r = f.result(); s = j[0]
            if isinstance(r, Exception):
                bad.setdefault(s, []).append(j[1]); k = str(r)[:90]; err[k] = err.get(k, 0) + 1
                if isinstance(r, TimeoutError): stop = True
            else: res.setdefault(s, []).extend(r); got.setdefault(s, set()).add(j[1])
            left[s] -= 1
            if left[s] == 0 and not bad.get(s):
                tot, h = arch_save(s, res.pop(s, []), frm[s], old=(prev[s] or {}).get('rows', [])); saved.append(s)
            if n % 100 == 0 or time.time() - last > 180:
                last = time.time()
                print(f'    {n:,}/{len(jobs):,} · {int(last - t0)}초 · 저장한 시군 {len(saved)} · 못 받음 {sum(map(len, bad.values()))}', flush=True)
            if n == 200 and sum(map(len, bad.values())) > 150:
                print('  처음 200곳 중 대부분 실패 → 멈춤'); stop = True
                for f2 in futs: f2.cancel()
                break
    # 못 받은 법정동 한 번 더 (시간 남았을 때만)
    for s, bs in list(bad.items()):
        if time.time() - t0 > ARCH_BUDGET or stop: break
        for b in list(bs):
            try: res.setdefault(s, []).extend(arch_one(key, s, b, st[s], d1)); bs.remove(b); got.setdefault(s, set()).add(b)
            except Exception: pass
        if not bs and left.get(s) == 0: arch_save(s, res.pop(s, []), frm[s], old=(prev[s] or {}).get('rows', [])); saved.append(s); del bad[s]
    # 다 못 받은 시군도 받은 만큼 저장하고, 못 받은 법정동은 적어 둠 → 다음 실행 때 그것만
    part = []
    for s in todo:
        if s in saved or not got.get(s): continue
        # 다달이 받다 못 받은 곳은 앞 자료가 있으니 빠진 걸로 적지 않음 (다음 달에 다시 받음)
        arch_save(s, res.pop(s, []), frm[s], miss=[] if how[s] == '다달이' else [b for b in want[s] if b not in got.get(s, ())], old=(prev[s] or {}).get('rows', []))
        part.append(s)
    if part: print(f'  반쯤 받은 시군 {len(part)}곳 저장 (못 받은 법정동 {sum(len([b for b in want[s] if b not in got.get(s, ())]) for s in part)}곳은 다음에)', flush=True)
    for k, v in sorted(err.items(), key=lambda x: -x[1])[:3]: print(f'  실패 사유 {v}건 : {k}')
    allk = {}
    for f in saved[:3]:
        for r in json.load(open(os.path.join(ARCH_DIR, f'{f}.json'), encoding='utf-8'))['rows'][:30]:
            for k, v in r.items(): allk.setdefault(k, str(v)[:16])
    if allk: print('  칸 :', ' / '.join(f'{k}={v}' for k, v in allk.items()), flush=True)
    rest = [s for s in GB_SGG if s not in saved and s not in done_before]   # 반쯤 받은 시군 포함
    print(f'  건축인허가 : 이번에 저장 {len(saved)}개 시군 · 남은 시군 {len(rest)}개 · {int(time.time() - t0)}초', flush=True)
    if rest: print('  → 남은 시군은 같은 실행(only=arch)을 한 번 더 돌리면 이어받음')
    chosen['arch'] = {'src': '건축HUB', 'id': 'ArchPmsHubService', 'name': '건축인허가 기본개요(주택)', 'done': len(saved) + len(done_before)}


# ───────── 건축HUB 건축인허가 시험 (only=arch) : 주소·칸 이름 확인만 (저장 안 함) ─────────
def arch_probe(yms, chosen):
    key = os.environ.get('DATA_GO_KR_KEY', '').strip()
    if not key: print('DATA_GO_KR_KEY 가 없음'); return
    U = 'https://apis.data.go.kr/1613000/ArchPmsHubService/getApBasisOulnInfo'
    for lab, p in [('기본 1000줄', {'numOfRows': 1000}), ('날짜 거르기 startDate·endDate', {'numOfRows': 10, 'startDate': '20260101', 'endDate': '20261130'}),
                   ('날짜 거르기 2', {'numOfRows': 10, 'stDate': '20260101', 'edDate': '20261130'})]:
        q = urllib.parse.urlencode(dict({'serviceKey': key, 'sigunguCd': '47190', 'bjdongCd': '10100', 'pageNo': 1, '_type': 'json'}, **p), safe='%')
        t0 = time.time()
        try: txt = get(U + '?' + q, tries=2)
        except Exception as e: print(f'[{lab}] 실패 :', str(e)[:150]); continue
        try:
            b = json.loads(txt).get('response', {}).get('body', {}); it = (b.get('items') or {}).get('item') or []
            if isinstance(it, dict): it = [it]
            ds = sorted(r.get('archPmsDay') or '' for r in it)
            print(f'[{lab}] 전체 {b.get("totalCount")}건 · 이번에 {len(it)}줄 · {time.time() - t0:.1f}초 · 허가일 {ds[0] if ds else "-"} ~ {ds[-1] if ds else "-"}')
        except Exception as e: print(f'[{lab}] JSON 아님 :', txt[:200])

# ───────── 표 찾기 (only=find) : 새로 넣을 자료가 시군 단위로 나오는지 확인만 (저장 안 함) ─────────
FIND = [('buyer_home', ['거주지']), ('land_jimok', ['지목']), ('buyer_age', ['연령']), ('land_use', ['용도지역'])]
def find_part(yms, chosen):
    if not REB_KEY: print('REB_KEY 가 없어요'); return
    tbl = reb('SttsApiTbl.do'); print(f'R-ONE 통계표 {len(tbl)}개', flush=True)
    for key, must in FIND:
        c = [t for t in tbl if all(m in str(t.get('STATBL_NM', '')) for m in must) and '거래' in str(t.get('STATBL_NM', ''))]
        print(f'\n[{key}] 후보 {len(c)}', flush=True)
        for t in c[:12]: print('   ', t.get('STATBL_ID'), t.get('STATBL_NM'), '|', t.get('DTACYCLE_NM') or t.get('DTACYCLE_CD') or '')
        for t in c[:4]:   # 앞의 4개만 실제로 받아 봄 : 경북 시군이 몇 개 나오는지
            sid = t.get('STATBL_ID')
            rows, got = [], None
            for m in (yms[-2], yms[-3], yms[-1]):   # 지난달은 아직 공표 전일 수 있어 전전달부터
                try: rows = reb('SttsApiTblData.do', STATBL_ID=sid, DTACYCLE_CD='MM', START_WRTTIME=m, END_WRTTIME=m)
                except Exception as e: print('    받기 실패', sid, m, e); rows = []
                if rows: got = m; break
            regs = sorted({str(r.get('CLS_FULLNM') or r.get('CLS_NM')) for r in rows if GB.search(str(r.get('CLS_FULLNM') or r.get('CLS_NM') or ''))})
            itms = sorted({str(r.get('ITM_NM')) for r in rows})
            if rows and not regs: print('      지역 예시 :', ' / '.join(sorted({str(r.get('CLS_FULLNM') or r.get('CLS_NM')) for r in rows})[:15]))
            print(f'    → {sid} {got} : {len(rows)}줄 · 경북 지역 {len(regs)}개 :', ' / '.join(regs[:30]))
            print(f'      항목 {len(itms)} :', ' / '.join(itms[:20]), flush=True)
            time.sleep(1)

def main():
    yms = months(N)
    tf = os.path.join(OUT, '_tables.json')
    chosen = json.load(open(tf, encoding='utf-8')).get('tables', {}) if os.path.exists(tf) else {}   # 일부만 다시 받을 때 앞의 기록은 그대로
    only = os.environ.get('BRIEF_ONLY', '').strip()   # 'kosis' 나 'rone' 이면 그쪽만 (R-ONE은 10분 넘게 걸림) · 'find' 면 표 찾기만 · 'extra' 면 나눠 본 토지거래(거주지·지목·연령)만
    if only == 'find': find_part(yms, {}); return
    if only == 'archtest': arch_probe(yms, {}); return
    print(f'기간 {yms[0]}~{yms[-1]}' + (f' · {only}만' if only else ''), flush=True)
    # 주택 공급(KOSIS 미분양·인허가·착공·준공)과 건축HUB 주택인허가도 매달 같이 받음 (2026-12-15)
    # 인허가(건축HUB hub·arch)는 오래 걸려서 보고서 실행에서 빼고 「인허가 받아놓기」(only=permit)에서 따로 받음 · 보고서에는 아직 안 씀 (2026-12-15 보관만)
    parts = (reb_part, extra_part, kosis_part, hub_part, arch_part)
    if only == 'permit': todo = [arch_part, hub_part]
    elif only: todo = [x for x in parts if only in x.__name__.replace('reb', 'rone')]
    else: todo = [reb_part, extra_part, kosis_part]
    for part in todo:
        try: part(yms, chosen)
        except Exception as e: print('  실패 :', part.__name__, e, flush=True)
    json.dump({'updated': datetime.date.today().isoformat(), 'months': yms, 'tables': chosen}, open(os.path.join(OUT, '_tables.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('고른 표 :', json.dumps(chosen, ensure_ascii=False))
    if not chosen: raise SystemExit('받은 표가 없어요 (로그의 응답 예시 확인)')

if __name__ == '__main__': main()
