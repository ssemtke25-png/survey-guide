# 한국부동산원 부동산통계(R-ONE) Open API → data/reb/*.json  (키 : REB_KEY · GitHub Secrets)
#   브라우저에서는 못 부름(CORS·JSONP 없음) → Actions 가 한 달에 한 번 받아서 파일로 둠
#   지금 받는 것 : (월) 지역별 지가변동률 A_2024_00903 · 항목 100001(변동률) · 최근 36개월 · 전국 모든 지역
#   처음 실행은 '시험' : 응답 모양을 로그에 찍고, 받은 그대로 data/reb/_probe.json 에도 남김
import datetime, json, os, sys, time, urllib.parse, urllib.request

KEY = os.environ.get('REB_KEY', '').strip()
API = 'https://www.reb.or.kr/r-one/openapi/SttsApiTblData.do'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'reb')


def call(params, tries=6):
    q = urllib.parse.urlencode(dict(params, KEY=KEY, Type='json'))
    last = None
    for t in range(tries):
        try:
            req = urllib.request.Request(API + '?' + q, headers={'User-Agent': 'Mozilla/5.0 (naeddang-boiso data bot)'})
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read().decode('utf-8', 'replace')
            return json.loads(raw), raw
        except Exception as e:
            last = e; print(f'  재시도 {t + 1} ({params.get("pIndex")}쪽): {e}'); time.sleep(5 * (t + 1))
    raise SystemExit(f'부동산원 API에 닿지 못했어요: {last}')


def rows_of(d):
    # 응답 모양 : {"SttsApiTblData":[{"head":[...]},{"row":[...]}]} 와 비슷한 꼴 → 어디에 있든 'row' 목록을 찾음
    if isinstance(d, dict):
        for k, v in d.items():
            if k.lower() == 'row' and isinstance(v, list): return v
            r = rows_of(v)
            if r is not None: return r
    elif isinstance(d, list):
        for v in d:
            r = rows_of(v)
            if r is not None: return r
    return None


def head_of(d):
    s = json.dumps(d, ensure_ascii=False)
    return s[:600]


def fetch_all(params):
    out, page, total = [], 1, None
    while True:
        d, raw = call(dict(params, pIndex=page, pSize=1000))
        r = rows_of(d)
        if page == 1:
            print('응답 앞부분:', head_of(d))
            os.makedirs(OUT, exist_ok=True)
            open(os.path.join(OUT, '_probe.json'), 'w', encoding='utf-8').write(raw[:20000])
        if not r: break
        out += r
        if len(r) < 1000: break
        page += 1; time.sleep(1.2)
        if page % 20 == 0: print(f'  {page}쪽까지 · {len(out):,}줄')
        if page > 400: break
    return out


def pick(r, *ks):
    for k in ks:
        if r.get(k) not in (None, ''): return r[k]
    return ''


def main():
    if not KEY: raise SystemExit('REB_KEY 가 없어요')
    now = datetime.date.today()
    start = (now.replace(day=1) - datetime.timedelta(days=365 * 3)).strftime('%Y%m')
    rows = fetch_all({'STATBL_ID': 'A_2024_00903', 'DTACYCLE_CD': 'MM', 'ITM_ID': '100001', 'START_WRTTIME': start, 'END_WRTTIME': now.strftime('%Y%m')})
    print('받은 줄', len(rows))
    if rows: print('첫 줄 항목:', json.dumps(rows[0], ensure_ascii=False))
    if len(rows) < 100:
        print('받은 게 너무 적어서 저장하지 않아요 (위 응답 앞부분을 확인)'); sys.exit(1 if not rows else 0)
    reg, months = {}, set()
    for r in rows:
        cid = str(pick(r, 'CLS_ID', 'cls_id')); ym = str(pick(r, 'WRTTIME_IDTFR_ID', 'WRTTIME', 'wrttime_idtfr_id'))[:6]
        v = pick(r, 'DTA_VAL', 'dta_val')
        if not cid or not ym or v == '': continue
        try: v = round(float(v), 3)
        except ValueError: continue
        g = reg.setdefault(cid, {'nm': pick(r, 'CLS_NM', 'cls_nm'), 'full': pick(r, 'CLS_FULLNM', 'cls_fullnm'), 'v': {}})
        g['v'][ym] = v; months.add(ym)
    ms = sorted(months)
    # 지역 단계 : CLS_FULLNM 의 '>' 수 (0 시도·전국 · 1 시군구 · 2 이상 읍면동) → 시도별 파일로 나눠 저장 (사이트는 한 파일만 받음)
    by, top = {}, {}
    for k, g in reg.items():
        full = g['full'] or g['nm']; parts = [x.strip() for x in str(full).split('>') if x.strip()]
        sido = parts[0] if parts else g['nm']
        rec = {'nm': g['nm'], 'full': full, 'lv': max(len(parts) - 1, 0), 'v': [g['v'].get(m) for m in ms]}
        by.setdefault(sido, {})[k] = rec
        if rec['lv'] <= 1: top[k] = rec
    os.makedirs(os.path.join(OUT, 'land'), exist_ok=True)
    meta = {'updated': now.isoformat(), 'src': '한국부동산원 전국지가변동률조사 (월, 지역별 지가변동률)', 'unit': '%', 'months': ms}
    for sido, R in by.items():
        json.dump(dict(meta, regions=R), open(os.path.join(OUT, 'land', f'{sido}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(dict(meta, regions=top, files=sorted(by)), open(os.path.join(OUT, 'land_rate.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'저장 : 지역 {len(reg):,}곳 (시도·시군구 {len(top)}곳) · 시도 파일 {len(by)}개 · {ms[0]}~{ms[-1]} ({len(ms)}개월)')


if __name__ == '__main__':
    main()
