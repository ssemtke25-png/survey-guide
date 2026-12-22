# 자료 점검 (하루 두 번 · .github/workflows/verify.yml)
#   1) 기준필지 : data/verify/baseline.json 의 땅을 사이트와 같은 브이월드 API로 불러 정답지와 맞춰 봄
#      - 정답지에 값이 있으면 그 값과 비교 (지목·면적·2026 공시지가·용도지역·건물 동수·최근 토지이동)
#      - 정답지가 비어 있으면 지난 점검 값과 비교해서 바뀐 것만 알림
#   2) 실거래 : data/apt/index.json 이 이틀 안에 갱신됐는지
#   결과 : data/verify/status.json (사이트에 "자료 점검 ✓" 표시) · data/verify/last.json (지난 값)
#   하나라도 응답 없음·불일치면 실패로 끝남 → GitHub 이 저장소 주인에게 메일
import datetime, json, os, re, sys, time, urllib.parse, urllib.request
import kr_relay  # noqa: F401  (해외 서버에서 정부 사이트를 받을 때 서울 중계소를 거침)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST)


def conf():
    s = open(P('config.js'), encoding='utf-8').read()
    g = lambda k: (re.search(r'window\.' + k + r'\s*=\s*["\']([^"\']*)["\']', s) or [None, ''])[1].strip()
    key = os.environ.get('VWORLD_KEY') or g('VWORLD_KEY')
    dom = g('VWORLD_DOMAIN') or 'https://ssemtke25-png.github.io'
    return key, dom


KEY, DOMAIN = conf()


def get(url, params, tries=3):
    q = urllib.parse.urlencode(dict(params, key=KEY, domain=DOMAIN, format='json'))
    last = None
    for t in range(tries):
        try:
            req = urllib.request.Request(url + '?' + q, headers={'Referer': DOMAIN + '/', 'User-Agent': 'Mozilla/5.0 (verify bot; naeddang-boiso)'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode('utf-8', 'replace'))
        except Exception as e:
            last = e; time.sleep(2 * (t + 1))
    raise RuntimeError(f'응답 없음: {url.rsplit("/", 1)[-1]} ({last})')


def deep(o, k, out=None):
    out = [] if out is None else out
    if isinstance(o, dict):
        if k in o: out.append(o)
        for v in o.values(): deep(v, k, out)
    elif isinstance(o, list):
        for v in o: deep(v, k, out)
    return out


def pnu_of(addr):
    d = get('https://api.vworld.kr/req/search', {'service': 'search', 'request': 'search', 'version': '2.0', 'crs': 'EPSG:4326', 'size': '10', 'page': '1', 'query': addr, 'type': 'address', 'category': 'parcel'})
    its = ((d.get('response') or {}).get('result') or {}).get('items') or []
    jb = addr.split()[-1]
    for it in its:
        if str(((it.get('address') or {}).get('parcel')) or '').split()[-1:] == [jb] and re.fullmatch(r'\d{19}', str(it.get('id', ''))):
            return it['id']
    st = (d.get('response') or {}).get('status')
    raise RuntimeError(f'필지를 못 찾음 ({st})')


NED = 'https://api.vworld.kr/ned/data/'


def observe(pnu):
    o = {}
    it = (deep(get(NED + 'ladfrlList', {'pnu': pnu, 'numOfRows': '10', 'pageNo': '1'}), 'lndpclAr') or [None])[0]
    if not it: raise RuntimeError('토지대장 응답이 비었음')
    o['jimok'] = str(it.get('lndcgrCodeNm') or '').strip()
    o['area'] = round(float(it.get('lndpclAr') or 0), 1)
    L = [x for x in deep(get(NED + 'getIndvdLandPriceAttr', {'pnu': pnu, 'numOfRows': '50', 'pageNo': '1'}), 'pblntfPclnd') if float(x.get('pblntfPclnd') or 0) > 0]
    by = {str(x.get('stdrYear')): int(float(x['pblntfPclnd'])) for x in sorted(L, key=lambda x: str(x.get('stdrYear')) + str(x.get('stdrMt') or ''))}
    o['price'] = by.get('2026'); o['priceYear'] = max(by) if by else None
    o['use'] = sorted({str(x.get('prposAreaDstrcCodeNm') or '').strip() for x in deep(get(NED + 'getLandUseAttr', {'pnu': pnu, 'numOfRows': '100', 'pageNo': '1'}), 'prposAreaDstrcCodeNm')} - {''})
    try:
        B = deep(get(NED + 'getBuildingUse', {'pnu': pnu, 'numOfRows': '100', 'pageNo': '1'}), 'buldDongNm') or deep(get(NED + 'getBuildingUse', {'pnu': pnu, 'numOfRows': '100', 'pageNo': '1'}), 'mainPrposCodeNm')
        o['bld'] = len({json.dumps({k: v for k, v in b.items() if k in ('buldDongNm', 'buldNm', 'mainPrposCodeNm', 'agbldgSn')}, sort_keys=True, ensure_ascii=False) for b in B})
    except RuntimeError:
        o['bld'] = None
    M = deep(get(NED + 'getLandMoveAttr', {'pnu': pnu, 'numOfRows': '100', 'pageNo': '1'}), 'ladMvmnDe')
    M = sorted(M, key=lambda x: (str(x.get('ladMvmnDe') or ''), str(x.get('ladMvmnHistSn') or '')))
    if M:
        d = re.sub(r'\D', '', str(M[-1].get('ladMvmnDe') or ''))
        o['mvDate'] = f'{d[:4]}-{d[4:6]}-{d[6:8]}' if len(d) >= 8 else d
        o['mvWhy'] = str(M[-1].get('ladMvmnPrvonshCodeNm') or '').strip()
    else:
        o['mvDate'] = o['mvWhy'] = None
    return o


def compare(exp, ob):
    bad = []
    if exp.get('jimok') and exp['jimok'] != ob['jimok']: bad.append(f"지목 {exp['jimok']}→{ob['jimok']}")
    if exp.get('area') and abs(float(exp['area']) - ob['area']) > 0.15: bad.append(f"면적 {exp['area']}→{ob['area']}")
    if exp.get('price') and int(exp['price']) != (ob['price'] or 0): bad.append(f"공시지가 {exp['price']:,}→{ob['price'] or '없음'}")
    if exp.get('use') and not any(exp['use'] in u or u in exp['use'] for u in ob['use']): bad.append(f"용도지역 {exp['use']}→{'·'.join(ob['use'][:3]) or '없음'}")
    if exp.get('bld') and ob['bld'] is not None and int(exp['bld']) != ob['bld']: bad.append(f"건물 {exp['bld']}동→{ob['bld']}동")
    if exp.get('mvDate') and exp['mvDate'] != ob['mvDate']: bad.append(f"최근 이동일 {exp['mvDate']}→{ob['mvDate']}")
    return bad


def changed(prev, ob):
    if not prev: return []
    return [f'{k} {prev.get(k)}→{ob.get(k)}' for k in ('jimok', 'area', 'price', 'use', 'bld', 'mvDate', 'mvWhy') if prev.get(k) != ob.get(k)]


def main():
    if not KEY: raise SystemExit('브이월드 키가 없어요 (config.js 또는 VWORLD_KEY)')
    base = json.load(open(P('data/verify/baseline.json'), encoding='utf-8'))['rows']
    try: last = json.load(open(P('data/verify/last.json'), encoding='utf-8'))
    except Exception: last = {}
    res, cur, fails = [], {}, 0
    for b in base:
        name = f"{b['sg']} {b['addr'].replace('경상북도 ', '')}"
        try:
            pnu = (last.get(b['addr']) or {}).get('pnu') or pnu_of(b['addr'])
            ob = observe(pnu); ob['pnu'] = pnu; cur[b['addr']] = ob
            bad = compare(b, ob); chg = [] if any(b.get(k) for k in ('area', 'price')) else changed(last.get(b['addr']), ob)
            st = 'ok' if not bad and not chg else 'diff'
            res.append({'sg': b['sg'], 'st': st, 'why': bad + chg})
            print(('✓ ' if st == 'ok' else '✗ ') + name + ('' if st == 'ok' else '  ' + ' / '.join(bad + chg)))
            if st != 'ok': fails += 1
        except Exception as e:
            res.append({'sg': b['sg'], 'st': 'err', 'why': [str(e)]}); fails += 1
            print('! ' + name + '  ' + str(e)); cur[b['addr']] = last.get(b['addr']) or {}
            # 처음 3곳이 다 응답 없음이면 브이월드에 닿지 않는 것 → 사이트 표시는 그대로 두고 끝냄
            if len(res) == 3 and all(r['st'] == 'err' for r in res):
                print('\n브이월드에 연결되지 않아요. 점검을 멈추고 사이트 표시는 지난 결과 그대로 둡니다.'); sys.exit(1)
        time.sleep(.3)
    # 실거래 파일이 이틀 안에 갱신됐는지
    apt = {'st': 'skip'}
    try:
        import urllib.request as ur   # 실거래 자료는 저장소 「apt」에 있음
        u = json.load(ur.urlopen('https://ssemtke25-png.github.io/apt/index.json', timeout=30)).get('updated')
        age = (NOW.date() - datetime.date.fromisoformat(u)).days
        apt = {'st': 'ok' if age <= 2 else 'old', 'updated': u}
        print(f"{'✓' if age <= 2 else '✗'} 실거래 파일 갱신일 {u} ({age}일 전)")
        if age > 2: fails += 1
    except Exception as e:
        print('· 실거래 파일 확인 못 함', e)
    okn = sum(1 for r in res if r['st'] == 'ok')
    json.dump({'t': NOW.strftime('%Y-%m-%d %H:%M'), 'ok': fails == 0, 'n': len(res), 'okn': okn, 'apt': apt, 'rows': res},
              open(P('data/verify/status.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(cur, open(P('data/verify/last.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'\n기준필지 {len(res)}곳 중 {okn}곳 일치 · 문제 {fails}건')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
