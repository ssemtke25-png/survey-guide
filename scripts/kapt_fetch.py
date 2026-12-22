# 아파트 단지 정보 모으기 (국토교통부 공동주택 단지 목록·기본 정보·상세 정보 = 공동주택관리정보시스템 K-apt)
#   세대수 · 동수 · 사용승인일 · 주차대수(지상·지하) · 난방방식 · 승강기 · CCTV
#   ※ K-apt 의무관리 대상 단지(대략 150세대 이상 등)만 있음 → 작은 단지는 정보 없음
#
# 사용법 : python scripts/kapt_fetch.py        (매일 : 한도 안에서 못 받은 단지부터 · 받은 지 120일 지난 단지는 다시)
# 결과   : data/apt/kapt/{시군구}.json  rows = [단지코드, 단지명, 읍면동코드, 지번, 세대수, 동수, 사용승인일, 주차지상, 주차지하, 난방, 승강기, CCTV, 분양형태]
#          data/apt/kapt/_all.json      전체 (이어 받기용)
import os, re, sys, json, time, datetime, urllib.request, urllib.error, urllib.parse, xml.etree.ElementTree as ET
import apt_home  # noqa: F401  (실거래 자료는 저장소 「apt」에서 모음 · 옛 자리에서는 바로 끝냄)
import kr_relay  # noqa: F401  (해외 서버에서 정부 사이트를 받을 때 서울 중계소를 거침)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'data', 'apt', 'kapt'); ALL = os.path.join(OUT, '_all.json')
KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
BUDGET = int(os.environ.get('KAPT_BUDGET', '4800'))      # 기능마다 하루 5,000번 → 조금 남김
MINUTES = float(os.environ.get('KAPT_MINUTES', '150'))
REFRESH = 120                                              # 받은 지 이만큼 지난 단지는 다시
T0 = time.time()
# 주소가 바뀐 적이 있어 버전이 여럿 : 되는 주소를 처음에 골라 씀
#   2026 현재 : 단지 목록은 4판(AptListService4), 기본·상세는 V5 · 옛 주소(목록 3판 등)는 400 '없는 서비스'로 응답
LIST = ['https://apis.data.go.kr/1613000/AptListService4/getSigunguAptList4', 'https://apis.data.go.kr/1613000/AptListService3/getSigunguAptList3',
        'http://apis.data.go.kr/1613000/AptListService4/getSigunguAptList4']
BASS = [f'https://apis.data.go.kr/1613000/AptBasisInfoServiceV{v}/getAphusBassInfoV{v}' for v in (5, 4, 3)]
DTL = [f'https://apis.data.go.kr/1613000/AptBasisInfoServiceV{v}/getAphusDtlInfoV{v}' for v in (5, 4, 3)]
calls = {'list': 0, 'bass': 0, 'dtl': 0}
class Stop(Exception): pass

def sgg_list():
    # 실거래 스크립트의 시군구 목록 (2026.7 개편으로 없어진 코드는 빼고) · 경북 먼저
    src = open(os.path.join(os.path.dirname(__file__), 'apt_fetch.py'), encoding='utf-8').read()
    block = src[src.index('SGG = ['):src.index('# 행정구역이 바뀐 곳')]
    dead = {'28110', '28140', '28260', '41590'}
    cs = [c for c in re.findall(r"'(\d{5})'", block) if c[:2] not in ('29', '46') and c not in dead]
    cs += ['28125', '28155', '28275', '28290', '41591', '41593', '41595', '41597']
    cs = list(dict.fromkeys(cs))
    return [c for c in cs if c.startswith('47')] + [c for c in cs if not c.startswith('47')]

def items_of(raw):
    # JSON·XML 둘 다 : (항목 목록, 전체 수, 결과코드)
    raw = raw.strip()
    if raw.startswith('{'):
        d = json.loads(raw); r = d.get('response', d); h = r.get('header', {}) or {}; b = r.get('body', {}) or {}
        it = b.get('items', b.get('item', []))
        if isinstance(it, dict): it = it.get('item', [it])
        if isinstance(it, dict): it = [it]
        if b.get('item') and not it: it = b['item'] if isinstance(b['item'], list) else [b['item']]
        return it or [], int(b.get('totalCount') or len(it or [])), str(h.get('resultCode', ''))
    root = ET.fromstring(raw)
    code = (root.findtext('.//resultCode') or root.findtext('.//returnReasonCode') or '').strip()
    its = [{c.tag: (c.text or '').strip() for c in e} for e in root.iter('item')]
    return its, int(root.findtext('.//totalCount') or len(its)), code

def get(kind, url, **p):
    if calls[kind] >= BUDGET: raise Stop(f'{kind} 오늘 한도')
    if time.time() - T0 > MINUTES * 60: raise Stop('시간 한도')
    q = urllib.parse.urlencode(dict(serviceKey=KEY, _type='json', **p))
    for t in range(4):
        calls[kind] += 1
        try:
            raw = urllib.request.urlopen(url + '?' + q, timeout=30).read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            body = ''
            try: body = e.read().decode('utf-8', 'replace')
            except Exception: pass
            if e.code == 429 or 'LIMITED' in body or 'EXCEEDS' in body: raise Stop(f'{kind} 한도')
            reason = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', body))[:200]
            print(f'  {kind} HTTP {e.code} :', reason or '(본문 없음)', flush=True)
            if 400 <= e.code < 500: return None      # 주소·키 문제는 다시 해도 같음 → 바로 다음 주소로
            time.sleep(2 + 4 * t); continue
        except Exception as e:
            if '429' in str(e): raise Stop('429 한도')
            print('  재시도', kind, e, flush=True); time.sleep(2 + 4 * t); continue
        if 'LIMITED' in raw or 'EXCEEDS' in raw: raise Stop(f'{kind} 한도 초과')
        try: return items_of(raw)
        except Exception: print('  이상한 응답', raw[:200], flush=True); time.sleep(2)
    return None

def pick(kind, urls, **p):
    for u in urls:
        r = get(kind, u, **p)
        if r and r[2] in ('00', '000', '0') or (r and r[0]):
            print(f'{kind} 주소 :', u, flush=True); return u
        print(f'  {kind} 안 되는 주소 :', u, (r[2] if r else '응답 없음'), flush=True)
    raise SystemExit(f'{kind} 주소가 모두 안 돼요 (활용신청 · 키 확인)')

def jibun(addr):
    # '경상북도 안동시 태화동 920 안동롯데캐슬' → '920' (산은 뗌)
    t = str(addr or '').split()
    for w in t[2:]:
        m = re.fullmatch(r'산?(\d+(?:-\d+)?)', w)
        if m: return m.group(1)
    return ''

def num(v):
    try: return int(float(str(v).replace(',', '')))
    except Exception: return None

def main():
    if not KEY: raise SystemExit('DATA_GO_KR_KEY 가 없어요')
    os.makedirs(OUT, exist_ok=True)
    A = json.load(open(ALL, encoding='utf-8')) if os.path.exists(ALL) else {'listed': '', 'list_done': [], 'apt': {}}
    today = datetime.date.today(); month = today.strftime('%Y%m')
    try:
        # 1) 단지 목록 : 한 달에 한 번 (새로 생긴 단지 찾기)
        if A.get('listed') != month:
            if A.get('list_month') != month: A['list_month'], A['list_done'] = month, []
            lu = pick('list', LIST, sigunguCode='47170', pageNo=1, numOfRows=10)
            for sgg in [c for c in sgg_list() if c not in A['list_done']]:
                page = 1
                while True:
                    r = get('list', lu, sigunguCode=sgg, pageNo=page, numOfRows=1000)
                    if r is None: break
                    its, tot, _ = r
                    for it in its:
                        k = it.get('kaptCode')
                        if k and k not in A['apt']: A['apt'][k] = {'n': it.get('kaptName', ''), 'b': it.get('bjdCode', ''), 'got': ''}
                    if page * 1000 >= tot or not its: break
                    page += 1
                A['list_done'].append(sgg)
            A['listed'] = month
            print('단지 목록', len(A['apt']), '곳', flush=True)
        # 2) 단지마다 기본·상세 정보 : 못 받은 곳 먼저, 오래된 곳 다음
        old = (today - datetime.timedelta(days=REFRESH)).isoformat()
        todo = sorted([k for k, v in A['apt'].items() if not v.get('got') or v['got'] < old],
                      key=lambda k: (bool(A['apt'][k].get('got')), not A['apt'][k].get('b', '').startswith('47'), k))
        print('정보 받을 단지', len(todo), '곳', flush=True)
        if todo:
            bu = pick('bass', BASS, kaptCode=todo[0]); du = pick('dtl', DTL, kaptCode=todo[0])
            n = 0
            for k in todo:
                r1 = get('bass', bu, kaptCode=k); r2 = get('dtl', du, kaptCode=k)
                b = (r1[0][0] if r1 and r1[0] else {}) or {}; d = (r2[0][0] if r2 and r2[0] else {}) or {}
                v = A['apt'][k]
                v.update({'n': b.get('kaptName') or v.get('n', ''), 'b': b.get('bjdCode') or v.get('b', ''), 'jb': jibun(b.get('kaptAddr')),
                          'hh': num(b.get('kaptdaCnt')), 'dong': num(b.get('kaptDongCnt')), 'use': str(b.get('kaptUsedate') or '')[:8],
                          'heat': b.get('codeHeatNm', ''), 'sale': b.get('codeSaleNm', ''),
                          'pk1': num(d.get('kaptdPcnt')), 'pk2': num(d.get('kaptdPcntu')), 'ev': num(d.get('kaptdEcnt')), 'cctv': num(d.get('kaptdCccnt')),
                          'got': today.isoformat()})
                n += 1
                if n % 200 == 0:
                    print(f'  {n}곳 · 호출 {calls}', flush=True); json.dump(A, open(ALL, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
                time.sleep(0.05)
    except Stop as e:
        print('이번엔 여기까지 :', e, '· 다음 실행에서 이어서 받아요', flush=True)
    json.dump(A, open(ALL, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    # 3) 시군구별 파일 (사이트는 고른 시군구 파일 하나만 받음)
    by = {}
    for k, v in A['apt'].items():
        b = v.get('b', '')
        if len(b) < 10 or not v.get('got'): continue
        by.setdefault(b[:5], []).append([k, v.get('n', ''), b[5:10], v.get('jb', ''), v.get('hh'), v.get('dong'), v.get('use', ''),
                                          v.get('pk1'), v.get('pk2'), v.get('heat', ''), v.get('ev'), v.get('cctv'), v.get('sale', '')])
    for f in os.listdir(OUT):
        if re.fullmatch(r'\d{5}\.json', f) and f[:5] not in by: os.remove(os.path.join(OUT, f))
    for sgg, rows in by.items():
        p = os.path.join(OUT, f'{sgg}.json')
        if os.path.exists(p) and json.load(open(p, encoding='utf-8')).get('rows') == rows: continue   # 그대로면 다시 쓰지 않음
        json.dump({'updated': today.isoformat(), 'src': '국토교통부 공동주택 기본·상세 정보(K-apt)', 'rows': rows},
                  open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    got = sum(1 for v in A['apt'].values() if v.get('got'))
    print(f'저장 : 단지 {got:,} / {len(A["apt"]):,}곳 정보 · 시군구 파일 {len(by)}개 · 호출 {calls}')

main()
