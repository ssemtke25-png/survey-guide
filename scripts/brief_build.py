# 「경북 부동산 동향」(월간) 만들기 : 저장소에 모아 둔 자료 → data/brief/out/{기준월}/
#   python scripts/brief_build.py            ← 지가변동률이 나온 가장 최근 달 기준
#   python scripts/brief_build.py 202610     ← 기준월 지정
# 결과
#   경북부동산동향_{기준월}.pdf   ← 미리보기 (게시판용 한글 양식이 정해지면 그 양식에 채움)
#   표_{기준월}.xlsx              ← 시군별 표 (한글 표에 그대로 옮길 수 있게)
#   본문_{기준월}.txt             ← 문장 초안 (한글에 골라붙이기 할 수 있게 표시 기호 없이)
#   그림_*.png                    ← 그래프
# 원칙 : 숫자와 증감만 (원인·전망 같은 해석 문장은 쓰지 않음) · 시군은 직제순 · 대구 제외
import os, sys, json, glob, datetime, statistics, base64
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = lambda *p: os.path.join(ROOT, 'data', *p)

# 경북 시군 직제순 : (이름, 지가변동률 지역 이름, 실거래 시군구 코드들)
SG = [('포항시', '포항시', ['47111', '47113']), ('경주시', '경주시', ['47130']), ('김천시', '김천시', ['47150']), ('안동시', '안동시', ['47170']),
      ('구미시', '구미시', ['47190']), ('영주시', '영주시', ['47210']), ('영천시', '영천시', ['47230']), ('상주시', '상주시', ['47250']),
      ('문경시', '문경시', ['47280']), ('경산시', '경산시', ['47290']), ('의성군', '의성군', ['47730']), ('청송군', '청송군', ['47750']),
      ('영양군', '영양군', ['47760']), ('영덕군', '영덕군', ['47770']), ('청도군', '청도군', ['47820']), ('고령군', '고령군', ['47830']),
      ('성주군', '성주군', ['47840']), ('칠곡군', '칠곡군', ['47850']), ('예천군', '예천군', ['47900']), ('봉화군', '봉화군', ['47920']),
      ('울진군', '울진군', ['47930']), ('울릉군', '울릉군', ['47940'])]
PY = 3.3058

def prev(ym, k=1):
    y, m = int(ym[:4]), int(ym[4:]) - k
    while m < 1: y -= 1; m += 12
    return f'{y}{m:02d}'
def chg(v, d=1, unit='%', up='증가', dn='감소'):   # 문장용 : '30.6% 증가' · '0.4% 감소'
    if v is None: return '비교 불가'
    if round(v, d) == 0: return '변동 없음'
    return f"{abs(v):,.{d}f}{unit} {up if v > 0 else dn}"
def ymk(ym): return f'{ym[:4]}년 {int(ym[4:])}월'
def pct(a, b): return None if not b else (a - b) / b * 100
def sgn(v, d=1, unit='%'):
    if v is None: return '-'
    return f"{'△' if v < 0 else ''}{abs(v):,.{d}f}{unit}"   # 공문서 표기 : 감소는 △

# ───────── 지가변동률 (부동산원, data/reb/land/경북.json · land_rate.json) ─────────
def land(ym):
    g = json.load(open(D('reb', 'land', '경북.json'), encoding='utf-8')); t = json.load(open(D('reb', 'land_rate.json'), encoding='utf-8'))
    ms = g['months']
    if ym not in ms: return None
    i = ms.index(ym); yr = [j for j, m in enumerate(ms) if m[:4] == ym[:4] and j <= i]
    by = {v['nm']: v['v'] for v in g['regions'].values() if v['lv'] <= 1}
    top = {v['nm']: v['v'] for v in t['regions'].values() if v['lv'] == 0}
    def cum(v):   # 올해 1월부터 기준월까지 누계 (월 변동률을 곱으로 이음)
        x = 1.0
        for j in yr:
            if v[j] is None: return None
            x *= 1 + v[j] / 100
        return (x - 1) * 100
    row = lambda v: {'m': v[i], 'p': v[i - 1] if i else None, 'c': cum(v), 's': v[max(0, i - 23):i + 1]}
    out = {'ms': ms[max(0, i - 23):i + 1], '경북': row(by['경북']), '전국': row(top['전국']), '지방': row(top['지방']), 'sg': {}}
    for nm, ln, _ in SG:
        if ln in by: out['sg'][nm] = row(by[ln])
    # 시도 순위 (17개 시도 중 몇 번째로 높은지)
    sido = {k: v[i] for k, v in top.items() if k not in ('전국', '수도권', '지방', '대도시', '시지역', '군지역') and v[i] is not None}
    out['rank'] = sorted(sido, key=lambda k: -sido[k]).index('경북') + 1 if '경북' in sido else None
    out['nsido'] = len(sido)
    return out

# ───────── 아파트 매매 실거래 (국토부, data/apt/{시군구}/) ─────────
def apt(ym):
    yms = [prev(ym, k) for k in range(23, -1, -1)]
    rows = {}
    for nm, _, codes in SG:
        rs = []
        for c in codes:
            for f in glob.glob(D('apt', c, '*.json')):
                rs += [r for r in json.load(open(f, encoding='utf-8')).get('rows', []) if not r.get('c') and r.get('p')]
        rows[nm] = rs
    def stat(rs, m):
        x = [r for r in rs if r['d'][:6] == m]
        per = [r['p'] / float(r['a']) * PY for r in x if float(r.get('a') or 0) > 0]
        return {'n': len(x), 'med': statistics.median(per) if len(per) >= 5 else None}   # 5건 미만이면 중위값을 내지 않음
    out = {'yms': yms, 'sg': {}, 'all': None}
    allr = [r for v in rows.values() for r in v]
    for nm in rows:
        out['sg'][nm] = {'now': stat(rows[nm], ym), 'prev': stat(rows[nm], prev(ym)), 'yago': stat(rows[nm], prev(ym, 12)),
                         'series': [stat(rows[nm], m)['n'] for m in yms]}
    out['all'] = {'now': stat(allr, ym), 'prev': stat(allr, prev(ym)), 'yago': stat(allr, prev(ym, 12)), 'series': [stat(allr, m)['n'] for m in yms],
                  'medser': [stat(allr, m)['med'] for m in yms]}
    x = [dict(r, sg=nm) for nm, v in rows.items() for r in v if r['d'][:6] == ym]
    cx = {}
    for r in x: cx.setdefault((r['sg'], r.get('umd', ''), r['n']), []).append(r)
    out['busy'] = sorted(([k[0], k[1], k[2], len(v), statistics.median([r['p'] for r in v])] for k, v in cx.items()), key=lambda v: (-v[3], -v[4]))[:10]
    out['high'] = [[r['sg'], r.get('umd', ''), r['n'], float(r['a']), r.get('f', ''), r['p'], r['d']] for r in sorted(x, key=lambda r: -r['p'])[:10]]
    return out

def eok(v):
    e, m = divmod(int(round(v)), 10000)
    return (f'{e}억' if e else '') + (f' {m:,}만' if m and e else f'{m:,}만' if m else '') + '원'

# ───────── 부동산원 R-ONE 재료 (data/brief/*.json · scripts/brief_fetch.py) ─────────
def rone(ym):
    out = {}
    for key, item in (('land_tx', '필지수'), ('pure_tx', '필지수'), ('house_tx', '동(호)수'), ('apt_idx', '지수'), ('apt_jidx', '지수')):
        f = D('brief', f'{key}.json')
        if not os.path.exists(f): continue
        V = {}
        for r in json.load(open(f, encoding='utf-8'))['rows']:
            if r['i'] != item or r['v'] in (None, ''): continue
            nm = r['r'].split('>')[-1] if r['r'].count('>') == 1 else r['r'] if '>' not in r['r'] else None
            if nm: V.setdefault(nm, {})[r['m']] = float(r['v'])
        if ym not in V.get('경북', {}): continue
        idx = key.endswith('idx')
        def one(v):
            if ym not in v: return None
            if idx:
                yr0 = v.get(prev(ym, int(ym[4:])))   # 지난해 12월
                return {'v': v[ym], 'm': pct(v[ym], v.get(prev(ym))), 'y': pct(v[ym], v.get(prev(ym, 12))), 'c': pct(v[ym], yr0),
                        's': [pct(v.get(prev(ym, k)), v.get(prev(ym, k + 1))) for k in range(11, -1, -1)]}
            return {'v': v[ym], 'p': v.get(prev(ym)), 'yago': v.get(prev(ym, 12)), 'm': pct(v[ym], v.get(prev(ym))), 'y': pct(v[ym], v.get(prev(ym, 12))),
                    's': [v.get(prev(ym, k)) for k in range(23, -1, -1)]}
        out[key] = {'경북': one(V['경북']), '전국': one(V.get('전국', {})), 'sg': {n: one(V[n]) for n, _, _ in SG if n in V and one(V[n])}}
    out['yms'] = [prev(ym, k) for k in range(23, -1, -1)]
    return out


# ───────── 그림 ─────────
def charts(ym, L, R, od):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in font_manager.findSystemFonts():
        if 'NotoSansCJK' in f or 'NanumGothic' in f or 'malgun' in f.lower(): font_manager.fontManager.addfont(f)
    plt.rcParams['font.family'] = [n for n in ('Malgun Gothic', 'NanumGothic', 'Noto Sans CJK KR', 'Noto Sans CJK JP') if any(n == x.name for x in font_manager.fontManager.ttflist)][:1] or ['sans-serif']
    plt.rcParams['axes.unicode_minus'] = False
    INK, BLUE, LB, GREY, RED = '#1b2340', '#1b64be', '#b7c7e3', '#9aa3b2', '#d7262b'
    out = {}
    def ax0(w=7.2, h=2.6):
        fig, ax = plt.subplots(figsize=(w, h)); ax.spines[['top', 'right']].set_visible(False); ax.tick_params(labelsize=8); return fig, ax
    def xl(ax, ms):
        ax.set_xticks([i for i in range(len(ms)) if i % 3 == 0 or i == len(ms) - 1]); ax.set_xticklabels([f'{ms[i][2:4]}.{ms[i][4:]}' for i in ax.get_xticks()], fontsize=8)
    def save(fig, name):
        p = os.path.join(od, name); fig.savefig(p, dpi=200, bbox_inches='tight'); plt.close(fig); out[name] = p
    if L:
        fig, ax = ax0(); x = range(len(L['ms']))
        ax.plot(x, L['전국']['s'], color=GREY, lw=2, label='전국'); ax.plot(x, L['경북']['s'], color=BLUE, lw=2.4, marker='o', ms=3, label='경북')
        ax.axhline(0, color='#ccc', lw=.8); xl(ax, L['ms']); ax.set_ylabel('%', fontsize=8); ax.legend(frameon=False, fontsize=8, loc='upper left')
        save(fig, '그림_1_지가변동률_추이.png')
        nm = [n for n, _, _ in SG if n in L['sg']]; v = [L['sg'][n]['m'] for n in nm]
        fig, ax = ax0(); ax.bar(range(len(nm)), v, color=[RED if x < 0 else BLUE for x in v]); ax.axhline(0, color='#888', lw=.8)
        ax.axhline(L['경북']['m'], color=INK, lw=1, ls='--'); ax.text(len(nm) - .5, L['경북']['m'], f" 경북 {L['경북']['m']:.3f}", fontsize=7.5, va='bottom', ha='right')
        ax.set_xticks(range(len(nm))); ax.set_xticklabels([n[:-1] for n in nm], fontsize=8); ax.set_ylabel('%', fontsize=8)
        save(fig, '그림_2_시군별_지가변동률.png')
    ms = R['yms']
    if 'land_tx' in R:
        fig, ax = ax0(); x = range(len(ms)); a = R['land_tx']['경북']['s']; b = R.get('pure_tx', {}).get('경북', {}) or {}
        ax.bar(x, [v or 0 for v in a], color=[BLUE if i == len(ms) - 1 else LB for i in x], label='전체 토지')
        if b: ax.plot(x, b['s'], color=INK, lw=2, marker='o', ms=3, label='순수 토지')
        xl(ax, ms); ax.set_ylabel('필지', fontsize=8); ax.legend(frameon=False, fontsize=8, loc='upper left')
        save(fig, '그림_3_토지거래량.png')
    if 'house_tx' in R:
        fig, ax = ax0(); x = range(len(ms)); a = R['house_tx']['경북']['s']
        ax.bar(x, [v or 0 for v in a], color=[BLUE if i == len(ms) - 1 else LB for i in x]); xl(ax, ms); ax.set_ylabel('호', fontsize=8)
        save(fig, '그림_4_주택매매거래량.png')
    if 'apt_idx' in R:
        m12 = ms[-12:]; fig, ax = ax0(); x = range(12)
        for key, lab, c, ls in (('apt_idx', '경북 매매', BLUE, '-'), ('apt_jidx', '경북 전세', RED, '-')):
            if key in R: ax.plot(x, R[key]['경북']['s'], color=c, lw=2.2, ls=ls, marker='o', ms=3, label=lab)
        for key, lab, c in (('apt_idx', '전국 매매', GREY), ('apt_jidx', '전국 전세', '#e6a3a5')):
            if key in R and R[key]['전국']: ax.plot(x, R[key]['전국']['s'], color=c, lw=1.4, ls='--', label=lab)
        ax.axhline(0, color='#ccc', lw=.8); ax.set_xticks(list(x)); ax.set_xticklabels([f'{m[2:4]}.{m[4:]}' for m in m12], fontsize=8)
        ax.set_ylabel('전월 대비 %', fontsize=8); ax.legend(frameon=False, fontsize=7.5, ncol=4, loc='upper left')
        save(fig, '그림_5_아파트가격지수_변동률.png')
    return out

# ───────── 공통 숫자 꾸러미 ─────────
def n0(v): return '-' if v is None else f'{v:,.0f}'
def g(R, k, w='경북'): return (R.get(k) or {}).get(w) if w in ('경북', '전국') else ((R.get(k) or {}).get('sg') or {}).get(w)

def sentences(ym, L, R, A, short=False):
    t = []
    if L:
        e, k = L['경북'], L['전국']
        t.append(f"지가 : {ymk(ym)} 경북 지가변동률은 {sgn(e['m'], 3)}로 전월({sgn(e['p'], 3)})보다 {chg(e['m'] - e['p'], 3, '%p', '높고', '낮고')}, 전국({sgn(k['m'], 3)})보다 {chg(e['m'] - k['m'], 3, '%p', '높다', '낮다')}. {ym[:4]}년 누계는 경북 {sgn(e['c'], 3)}, 전국 {sgn(k['c'], 3)}이다.")
        if not short:
            sg = L['sg']; up = sorted(sg, key=lambda n: -sg[n]['m']); neg = [n for n, _, _ in SG if n in sg and sg[n]['m'] < 0]
            t.append(f"  시군별로는 {', '.join(f'{n}({sgn(sg[n]["m"], 3)})' for n in up[:3])} 순으로 높았고, 하락한 시군은 {len(neg)}곳({', '.join(neg)})이다." if neg else f"  시군별로는 {', '.join(up[:3])} 순으로 높았고, 하락한 시군은 없다.")
    for key, lab, unit in (('land_tx', '토지 거래(전체)', '필지'), ('pure_tx', '순수토지 거래', '필지'), ('house_tx', '주택 매매 거래', '호')):
        x = g(R, key)
        if x: t.append(f"{lab} : {n0(x['v'])}{unit}로 전월({n0(x['p'])}{unit}) 대비 {chg(x['m'])}, 전년 동월({n0(x['yago'])}{unit}) 대비 {chg(x['y'])}하였다.")
        if x and not short:
            sg = R[key]['sg']; top = sorted(sg, key=lambda n: -sg[n]['v'])[:3]
            t.append(f"  거래가 많은 시군은 {', '.join(f'{n}({n0(sg[n]["v"])}{unit})' for n in top)} 순이다.")
    for key, lab in (('apt_idx', '아파트 매매가격지수'), ('apt_jidx', '아파트 전세가격지수')):
        x = g(R, key); k = g(R, key, '전국')
        if x: t.append(f"{lab} : 경북은 전월 대비 {sgn(x['m'], 2)}, 올해 누계 {sgn(x['c'], 2)}이다" + (f" (전국 전월 대비 {sgn(k['m'], 2)}, 누계 {sgn(k['c'], 2)})." if k else '.'))
    if A and not short:
        a = A['all']['now']['med']
        if a: t.append(f"아파트 실거래 : {ymk(ym)} 거래된 경북 아파트의 3.3㎡당 중위 가격은 {a:,.0f}만 원이다" + (f" (전월 {A['all']['prev']['med']:,.0f}만 원)." if A['all']['prev']['med'] else '.'))
        if A['busy']: t.append('  거래가 많은 단지 : ' + ', '.join(f'{b[0]} {b[2]}({b[3]}건)' for b in A['busy'][:5]))
    return t

SRC = '자료 : 한국부동산원(전국지가변동률조사, 부동산거래현황, 전국주택가격동향조사), 국토교통부(아파트 매매 실거래가 공개 자료)'
NOTE = '유의 : 지가 누계는 월 변동률을 이어 계산한 값 · 가격지수 변동률은 지수에서 계산 · 3.3㎡당 중위 가격은 해제 거래를 빼고 거래 5건 이상일 때만 · 아파트 가격지수는 부동산원 공표 지역(경북 11개 시군)만 · △는 감소(하락) · 미분양·인허가 등 주택 공급은 자료 연결 중'

def text(ym, L, R, A, short):
    t = [f"경북 부동산 동향 {ymk(ym)}{' (요약)' if short else ''}", '']
    for x in sentences(ym, L, R, A, short): t += [x] if x.startswith('  ') else ['', x] if t[-1] else [x]
    return '\n'.join(t + ['', SRC, NOTE])

# ───────── 표 (엑셀) ─────────
def tables(ym, L, R, A):
    T = []   # (제목, 머리, 줄들)
    if L:
        T.append(('지가변동률 (단위 %)', ['구분', ymk(ym), '전월', f'{ym[:4]}년 누계'],
                  [[n, sgn(L[n]['m'], 3), sgn(L[n]['p'], 3), sgn(L[n]['c'], 3)] for n in ('전국', '경북')] +
                  [[n, sgn(L['sg'][n]['m'], 3), sgn(L['sg'][n]['p'], 3), sgn(L['sg'][n]['c'], 3)] for n, _, _ in SG if n in L['sg']]))
    if 'land_tx' in R:
        def lr(n):
            a, b = (g(R, 'land_tx', n) or {}), (g(R, 'pure_tx', n) or {})
            return [n, n0(a.get('v')), sgn(a.get('m')), sgn(a.get('y')), n0(b.get('v')), sgn(b.get('m')), sgn(b.get('y'))]
        T.append((f'토지 거래량 (단위 필지, {ymk(ym)})', ['구분', '전체 토지', '전월比', '전년동월比', '순수 토지', '전월比', '전년동월比'],
                  [lr('전국'), lr('경북')] + [lr(n) for n, _, _ in SG]))
    if 'house_tx' in R:
        def hr(n):
            a = g(R, 'house_tx', n) or {}
            return [n, n0(a.get('v')), n0(a.get('p')), n0(a.get('yago')), sgn(a.get('m')), sgn(a.get('y'))]
        T.append((f'주택 매매 거래량 (단위 호, {ymk(ym)})', ['구분', ymk(ym), '전월', '전년 동월', '전월比', '전년동월比'], [hr('전국'), hr('경북')] + [hr(n) for n, _, _ in SG]))
    if 'apt_idx' in R:
        def ir(n):
            a, b = (g(R, 'apt_idx', n) or {}), (g(R, 'apt_jidx', n) or {})
            return [n, sgn(a.get('m'), 2), sgn(a.get('c'), 2), sgn(a.get('y'), 2), sgn(b.get('m'), 2), sgn(b.get('c'), 2), sgn(b.get('y'), 2)]
        names = ['전국', '경북'] + [n for n, _, _ in SG if g(R, 'apt_idx', n)]
        T.append((f'아파트 가격지수 변동률 (단위 %, {ymk(ym)})', ['구분', '매매 전월比', '매매 누계', '매매 전년동월比', '전세 전월比', '전세 누계', '전세 전년동월比'], [ir(n) for n in names]))
    if A:
        T.append((f'아파트 3.3㎡당 중위 가격 (단위 만원, {ymk(ym)} · 거래 5건 이상)', ['구분', ymk(ym), '전월', '전년 동월'],
                  [[n, n0(s['now']['med']), n0(s['prev']['med']), n0(s['yago']['med'])] for n, s in [('경북', A['all'])] + [(n, A['sg'][n]) for n, _, _ in SG] if s['now']['med']]))
        T.append((f'거래가 많은 아파트 단지 ({ymk(ym)})', ['시군', '읍면동', '단지', '거래', '중위 금액'], [[b[0], b[1], b[2], f'{b[3]}건', eok(b[4])] for b in A['busy']]))
        T.append((f'금액이 높은 아파트 거래 ({ymk(ym)})', ['시군', '읍면동', '단지', '전용', '층', '금액'], [[h[0], h[1], h[2], f'{h[3]:.0f}㎡', h[4], eok(h[5])] for h in A['high']]))
    return T

def summary_table(ym, L, R):
    def r(n):
        l = L['경북'] if n == '경북' else L['전국'] if n == '전국' else L['sg'].get(n, {})
        a, b, h = (g(R, 'land_tx', n) or {}), (g(R, 'pure_tx', n) or {}), (g(R, 'house_tx', n) or {})
        return [n, sgn(l.get('m'), 3), n0(a.get('v')), sgn(a.get('m')), n0(b.get('v')), sgn(b.get('m')), n0(h.get('v')), sgn(h.get('m'))]
    return (f'경북 시군 한눈에 보기 ({ymk(ym)})', ['구분', '지가변동률(%)', '토지 거래(필지)', '전월比', '순수토지(필지)', '전월比', '주택 매매(호)', '전월比'],
            [r('전국'), r('경북')] + [r(n) for n, _, _ in SG])

def excel(path, T):
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    wb = Workbook(); wb.remove(wb.active); th = Side(style='thin', color='999999')
    for i, (title, head, rows) in enumerate(T, 1):
        ws = wb.create_sheet(f'{i}_' + title.split(' (')[0][:20].replace('/', '·'))
        ws.append([title]); ws['A1'].font = Font(bold=True, size=12); ws.append([]); ws.append(head)
        for c in ws[3]: c.font = Font(bold=True); c.fill = PatternFill('solid', fgColor='E8ECF3'); c.alignment = Alignment(horizontal='center', wrap_text=True)
        for r in rows: ws.append(r)
        for row in ws.iter_rows(min_row=3, max_row=ws.max_row):
            for j, c in enumerate(row):
                c.border = Border(top=th, bottom=th, left=th, right=th)
                if j and c.row > 3: c.alignment = Alignment(horizontal='right')
        for j in range(len(head)): ws.column_dimensions[chr(65 + j)].width = 26 if head[j] == '단지' else 14
    wb.save(path)

# ───────── PDF ─────────
CSS = '''@page{size:A4;margin:15mm 14mm}body{font-family:"Malgun Gothic","Noto Sans CJK KR",sans-serif;color:#1b2340;font-size:10.3pt;line-height:1.6}
.pb{page-break-before:always}.hd{border-bottom:3px solid #1b2340;padding-bottom:6px;margin-bottom:8px}h1{font-size:21pt;margin:0}.sub{color:#5b6580;font-size:9.5pt}
h2{font-size:13.5pt;margin:14px 0 6px;border-left:5px solid #1b64be;padding-left:8px;page-break-after:avoid}h3{font-size:11pt;margin:10px 0 4px;page-break-after:avoid}
.ks{display:grid;grid-template-columns:repeat(3,1fr);border-top:2px solid #1b2340}.k{padding:7px 10px;border-bottom:1px solid #d9deea}
.k span{display:block;font-size:9pt;color:#5b6580}.k b{font-size:16pt}.k small{display:block;font-size:8.3pt;color:#5b6580}
img{width:100%;margin:3px 0}table{width:100%;border-collapse:collapse;font-size:9pt;margin:3px 0 8px;page-break-inside:avoid}th{background:#e8ecf3;border:1px solid #b9c1d0;padding:3px 4px}
td{border:1px solid #d0d6e2;padding:2px 5px;text-align:right}td:first-child{text-align:left}td.l{text-align:left}tr.hl td{background:#f4f6fa;font-weight:bold}
ul.t{margin:4px 0;padding-left:16px}ul.t li{margin:2px 0}.note{font-size:8.3pt;color:#5b6580;border-top:1px solid #d9deea;padding-top:6px;margin-top:12px}'''

def html_table(title, head, rows, h3=True):
    lefts = {i for i, h in enumerate(head) if h in ('시군', '읍면동', '단지', '구분')}
    tr = ''.join(f'<tr class="{"hl" if r[0] in ("경북", "전국") else ""}">' + ''.join(f'<td class="{"l" if i in lefts else ""}">{c}</td>' for i, c in enumerate(r)) + '</tr>' for r in rows)
    return (f'<h3>{title}</h3>' if h3 else '') + f'<table><thead><tr>{"".join(f"<th>{h}</th>" for h in head)}</tr></thead><tbody>{tr}</tbody></table>'

def cards(ym, L, R):
    def k(t, v, s): return f'<div class="k"><span>{t}</span><b>{v}</b><small>{s}</small></div>'
    K = []
    if L: K.append(k('지가변동률', sgn(L['경북']['m'], 3), f"전국 {sgn(L['전국']['m'], 3)} · 전월 {sgn(L['경북']['p'], 3)}"))
    for key, t, u in (('land_tx', '토지 거래', '필지'), ('pure_tx', '순수토지 거래', '필지'), ('house_tx', '주택 매매', '호')):
        x = g(R, key)
        if x: K.append(k(t, f"{n0(x['v'])}{u}", f"전월比 {sgn(x['m'])} · 전년동월比 {sgn(x['y'])}"))
    for key, t in (('apt_idx', '아파트 매매가격지수'), ('apt_jidx', '아파트 전세가격지수')):
        x = g(R, key)
        if x: K.append(k(t, f"{sgn(x['m'], 2)}", f"전월 대비 · 올해 누계 {sgn(x['c'], 2)}"))
    return '<div class="ks">' + ''.join(K) + '</div>'

def pdf(ym, L, R, A, imgs, path, short):
    def img(n): return f'<img src="data:image/png;base64,{base64.b64encode(open(imgs[n], "rb").read()).decode()}">' if n in imgs else ''
    S = sentences(ym, L, R, A, short)
    head = f'<div class="hd"><h1>경북 부동산 동향{" (요약)" if short else ""}</h1><div class="sub">{ymk(ym)} 기준 · 경상북도 토지정보과 · 시험판</div></div>'
    if short:
        st = summary_table(ym, L, R)
        body = head + '<h2>한눈에 보기</h2>' + cards(ym, L, R) + '<h2>주요 내용</h2><ul class="t">' + ''.join(f'<li>{x}</li>' for x in S) + '</ul>' \
            + html_table(*st) + img('그림_2_시군별_지가변동률.png')
    else:
        T = {t[0].split(' (')[0]: t for t in tables(ym, L, R, A)}
        def para(prefix): return '<ul class="t">' + ''.join(f'<li>{x.strip()}</li>' for x in S if x.strip().startswith(prefix) or (x.startswith('  ') and prefix == '*')) + '</ul>'
        def ps(*pre):   # 해당 절 문장 (들여쓴 보조 문장 포함)
            out, on = [], False
            for x in S:
                if not x.startswith('  '): on = any(x.startswith(p) for p in pre)
                if on: out.append(x.strip())
            return '<ul class="t">' + ''.join(f'<li>{x}</li>' for x in out) + '</ul>'
        body = head + '<h2>한눈에 보기</h2>' + cards(ym, L, R)
        body += '<h2>1. 지가 동향</h2>' + ps('지가') + img('그림_1_지가변동률_추이.png')
        body += '<div class="pb"></div><h3>시군별 지가변동률</h3>' + img('그림_2_시군별_지가변동률.png') + html_table(*T['지가변동률'])
        if '토지 거래량' in T: body += '<div class="pb"></div><h2>2. 토지 거래</h2>' + ps('토지', '순수토지') + img('그림_3_토지거래량.png') + html_table(*T['토지 거래량'])
        if '주택 매매 거래량' in T: body += '<div class="pb"></div><h2>3. 주택 매매 거래</h2>' + ps('주택 매매') + img('그림_4_주택매매거래량.png') + html_table(*T['주택 매매 거래량'])
        if '아파트 가격지수 변동률' in T: body += '<div class="pb"></div><h2>4. 아파트 가격</h2>' + ps('아파트 매매가격', '아파트 전세가격', '아파트 실거래') + img('그림_5_아파트가격지수_변동률.png') + html_table(*T['아파트 가격지수 변동률'])
        if A:
            body += html_table(*T['아파트 3.3㎡당 중위 가격'])
            body += '<div class="pb"></div>' + html_table(*T['거래가 많은 아파트 단지']) + html_table(*T['금액이 높은 아파트 거래'])
        body += '<h2>5. 주택 공급 (인허가·착공·준공·미분양)</h2><p style="color:#5b6580">자료 연결 중 (국토교통부 주택통계)</p>'
    body += f'<p class="note">{SRC}<br>{NOTE}</p>'
    hp = path[:-4] + '.html'; open(hp, 'w', encoding='utf-8').write(f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}</body></html>')
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(); pg.goto('file://' + os.path.abspath(hp)); pg.pdf(path=path, format='A4', print_background=True); b.close()
        os.remove(hp)
    except Exception as e: print('PDF는 못 만들었어요 (HTML로 남김) :', e)

def main():
    gb = json.load(open(D('reb', 'land', '경북.json'), encoding='utf-8'))
    ym = sys.argv[1] if len(sys.argv) > 1 else gb['months'][-1]
    L, A, R = land(ym), apt(ym), rone(ym)
    od = D('brief', 'out', ym); os.makedirs(od, exist_ok=True)
    for f in glob.glob(os.path.join(od, '*')): os.remove(f)
    imgs = charts(ym, L, R, od)
    for short, tag in ((False, '자세히'), (True, '요약')):
        open(os.path.join(od, f'본문_{tag}_{ym}.txt'), 'w', encoding='utf-8').write(text(ym, L, R, A, short))
        pdf(ym, L, R, A, imgs, os.path.join(od, f'경북부동산동향_{tag}_{ym}.pdf'), short)
    excel(os.path.join(od, f'표_{ym}.xlsx'), [summary_table(ym, L, R)] + tables(ym, L, R, A))
    print('만들었어요 :', od, sorted(os.listdir(od)))

if __name__ == '__main__': main()
