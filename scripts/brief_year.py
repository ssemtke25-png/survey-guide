# 「경북 부동산 통합본」 만들기 : 여러 달 통계를 한 권으로 (월간호와 같은 자료·같은 모양)
#   python scripts/brief_year.py 202601 202610   ← 1~10월 누계 (작년 같은 기간과 비교)
#   python scripts/brief_year.py 202601 202612   ← 12월까지 나오면 이 한 줄로 「2026 연간」
# 결과 : data/brief/out/통합_{시작}_{끝}/ 에 PDF(통합본) · 엑셀(숫자 확인)
# 원칙은 월간호와 같음 : 숫자와 증감만 (원인·전망은 쓰지 않음) · 시군은 직제순 · 대구 제외 · 지가변동률·미분양·인허가는 싣지 않음
import os, sys, json, glob, statistics, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brief_build as B
from brief_build import SG, PY, D, prev, rnd, chg, pct, sgn, ts, n0, eok

NM = [n for n, _, _ in SG]
# 농어촌 기본소득 시범지역 인구 이동 (한 쪽) : YEAR_PILOT=1 일 때만 「우리 시군」 끝에 넣음 · 선정일은 농림축산식품부 발표 · 직제순
PILOT, PN = [('청송군', '2026. 6. 11.'), ('영양군', '2025. 10. 20.')], 5   # PN : 선정된 달부터 몇 달을 앞의 같은 개월 수와 견줄지
def step(ym, k): q = int(ym[:4]) * 12 + int(ym[4:]) - 1 + k; return f'{q // 12}{q % 12 + 1:02d}'

def rng(a, b):
    out = [b]
    while out[0] > a: out.insert(0, prev(out[0]))
    return out

def load(key, item, cat=False):   # 부동산원 한 파일 → {지역: {달: 값}} (cat 이면 {지역: {항목: {달: 값}}})
    V = {}
    for r in json.load(open(D('brief', f'{key}.json'), encoding='utf-8'))['rows']:
        if r['i'] != item or r['v'] in (None, ''): continue
        nm = r['r'].split('>')[-1] if r['r'].count('>') == 1 else r['r'] if '>' not in r['r'] else None
        if not nm: continue
        if cat: V.setdefault(nm, {}).setdefault(r['c'], {})[r['m']] = float(r['v'])
        else: V.setdefault(nm, {})[r['m']] = float(r['v'])
    return V

def data(a, b):
    ms = rng(a, b); py = [prev(m, 12) for m in ms]; X = {'ms': ms, 'py': py, 'miss': []}
    def cum(V, key, names):
        o = {}
        for n in names:
            v = V.get(n) or {}
            for m in ms + py:
                if m not in v: X['miss'].append((key, n, m))
            s, p = [v.get(m) for m in ms], [v.get(m) for m in py]
            t, q = sum(x or 0 for x in s), sum(x or 0 for x in p)
            o[n] = {'s': s, 'p': p, 't': t, 'q': q, 'y': pct(t, q)}
        return o
    for key, item in (('land_tx', '필지수'), ('pure_tx', '필지수'), ('house_tx', '동(호)수')): X[key] = cum(load(key, item), key, ['전국', '경북'] + NM)
    # 가격지수 : 지난해 12월 = 0 으로 놓은 누적 변동률
    base = prev(a)
    for key in ('apt_idx', 'apt_jidx'):
        V = load(key, '지수'); o = {}
        for n in ['전국', '경북'] + NM:
            v = V.get(n)
            if not v or b not in v: continue
            o[n] = {'c': pct(v[b], v[base]), 'y': pct(v[b], v[prev(b, 12)]), 'pc': pct(v[prev(b, 12)], v[prev(base, 12)]) if prev(base, 12) in v else None,
                    's': [pct(v[m], v[base]) for m in ms], 'm': [pct(v[m], v[prev(m)]) for m in ms]}
        X[key] = o
    # 나눠 보기 : 달별 필지를 더한 뒤 비중
    X['split'] = {}
    for key, lab, tot, cats in B.SPL:
        V = load(key, '필지수', True); o = {}
        for n in ['전국', '경북'] + NM:
            o[n] = {c: sum(V.get(n, {}).get(c, {}).get(m, 0) for m in ms) for c in [tot] + [c for c, _ in cats]}
            for m in ms:
                if m not in V.get(n, {}).get(tot, {}): X['miss'].append((key, n, m))
        X['split'][key] = {'lab': lab, 'tot': tot, 'cats': cats, 'v': o, 'raw': V}
    # 인구 이동
    V = {}
    for r in json.load(open(D('brief', 'move.json'), encoding='utf-8'))['rows']:
        if r['v'] not in (None, ''): V.setdefault('경북' if r['c1'] == '경상북도' else r['c1'], {}).setdefault(r['i'], {})[r['m']] = float(r['v'])
    X['move'] = {}; X['mv'] = V
    for n in ['경북'] + NM:
        v = V.get(n) or {}; S = lambda k, q: sum((v.get(k) or {}).get(m) or 0 for m in q)
        for k in ('총전입', '총전출', '순이동', '시도간전입', '시도간전출'):
            for m in ms + py:
                if m not in (v.get(k) or {}): X['miss'].append(('move ' + k, n, m))
        X['move'][n] = {'in': S('총전입', ms), 'out': S('총전출', ms), 'net': S('순이동', ms), 'pnet': S('순이동', py), 'ext': S('시도간전입', ms) - S('시도간전출', ms),
                        's': [(v.get('순이동') or {}).get(m) for m in ms], 'p': [(v.get('순이동') or {}).get(m) for m in py]}
    # 아파트 매매 실거래 (해제 제외)
    T, K = {}, {}
    for nm, _, codes in SG:
        rs = []
        for c in codes:
            for f in glob.glob(os.path.join(B.APT_DIR, c, '*.json')): rs += [r for r in json.load(open(f, encoding='utf-8')).get('rows', []) if not r.get('c') and r.get('p')]
        T[nm] = rs
    sm, sp = set(ms), set(py)
    def med(rs): return statistics.median([r['p'] / float(r['a']) * PY for r in rs if float(r.get('a') or 0) > 0]) if len(rs) >= 5 else None
    def ap(rs):
        x, y = [r for r in rs if r['d'][:6] in sm], [r for r in rs if r['d'][:6] in sp]
        return {'n': len(x), 'pn': len(y), 'med': med(x), 'pmed': med(y), 's': [sum(1 for r in x if r['d'][:6] == m) for m in ms], 'p': [sum(1 for r in y if r['d'][:6] == m) for m in py]}
    allr = [dict(r, sg=n) for n, v in T.items() for r in v]
    X['apt'] = {'경북': ap(allr), **{n: ap(T[n]) for n in NM}}
    cur = [r for r in allr if r['d'][:6] in sm]; cx = {}
    for r in cur: cx.setdefault((r['sg'], r.get('umd', ''), r['n']), []).append(r)
    X['busy'] = sorted(([k[0], k[1], k[2], len(v), statistics.median([r['p'] for r in v])] for k, v in cx.items()), key=lambda v: (-v[3], -v[4]))
    X['high'] = sorted(cur, key=lambda r: -r['p'])
    X['best'] = {n: max((r for r in cur if r['sg'] == n), key=lambda r: r['p'], default=None) for n in NM}
    X['raw_apt'] = T
    # 아파트 전월세 (작년 치는 경북만 쌓아 둔 rentgb 에 다 있을 때만 견줌)
    rr, full = B.rent_rows(ms + py); hp = all(m in full for m in py); X['rent_gap'] = ''
    if not hp and os.environ.get('YEAR_PARTIAL') == '1':   # 샘플용 : 작년 치가 몇 곳만 빠졌으면 빠진 곳을 밝히고 견줌 (정식본에는 쓰지 않음)
        cd = {c: n for n, _, cs in SG for c in cs}; cd.update({'47111': '포항시 남구', '47113': '포항시 북구'}); gap = []
        for m in py:
            f = os.path.join(B.RENT_GB, f'{m}.json'); o = json.load(open(f, encoding='utf-8'))['sgg'] if os.path.exists(f) else {}
            gap += [(m, c) for c in cd if c not in o]
        if 0 < len(gap) <= 5: hp = True; X['rent_gap'] = ', '.join(f'{m[:4]}년 {int(m[4:])}월 {cd[c]}' for m, c in gap)
    X['rent_prev'] = hp
    X['raw_rent'] = {n: [(q, r) for q, r in rr[n] if r[0][:6] in sm or (hp and r[0][:6] in sp)] for n in NM}
    def rt(rs):
        cur, old = [r for r in rs if r[0][:6] in sm], [r for r in rs if r[0][:6] in sp]
        def st(x):
            j = [r for r in x if not r[4]]; per = [r[3] / float(r[1]) * PY for r in j if float(r[1] or 0) > 0]
            return {'n': len(x), 'j': len(j), 'w': len(x) - len(j), 'jr': len(j) / len(x) * 100 if x else None, 'jp': statistics.median(per) if len(per) >= 5 else None}
        o = st(cur); q = st(old) if hp else {}; J = lambda m, z: sum(1 for r in cur if r[0][:6] == m and bool(r[4]) == z)
        return {**o, 'rn': sum(1 for r in cur if r[5] == 2) / len(cur) * 100 if cur else None, 'sj': [J(m, False) for m in ms], 'sw': [J(m, True) for m in ms],
                'pn': q.get('n'), 'pj': q.get('j'), 'pw': q.get('w'), 'pjr': q.get('jr'), 'pjp': q.get('jp'), 'y': pct(o['n'], q['n']) if hp else None, 'ps': [sum(1 for r in old if r[0][:6] == m) for m in py] if hp else None}
    X['rent'] = {'경북': rt([r for n in NM for _, r in X['raw_rent'][n]]), **{n: rt([r for _, r in X['raw_rent'][n]]) for n in NM}}
    return X


# ───────── 그림 (월간호와 같은 색·글꼴) ─────────
INK, BLUE, LB, GREY, RED, LAST = '#1b2340', '#1b64be', '#b7c7e3', '#9aa3b2', '#d7262b', '#cdd5e3'
def mpl():
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    for f in fm.findSystemFonts():
        if 'NotoSansCJK' in f or 'NanumGothic' in f or 'malgun' in f.lower(): fm.fontManager.addfont(f)
    plt.rcParams['font.family'] = [n for n in ('Malgun Gothic', 'NanumGothic', 'Noto Sans CJK KR', 'Noto Sans CJK JP') if any(n == x.name for x in fm.fontManager.ttflist)][:1] or ['sans-serif']
    plt.rcParams['axes.unicode_minus'] = False
    return plt
MO = lambda ms: [f'{int(m[4:])}월' for m in ms]
YR = lambda ms: f'{ms[0][:4]}년'

def bars2(plt, ax, X, s, p, u, lab=True, small=False):   # 작년(연한 막대) · 올해(파랑) 나란히
    import matplotlib.patheffects as pe
    x = range(len(X['ms'])); w = .4
    ax.spines[['top', 'right']].set_visible(False); ax.tick_params(labelsize=9 if small else 10)
    ax.bar([i - w / 2 for i in x], p, width=w, color=LAST, label=YR(X['py'])); ax.bar([i + w / 2 for i in x], s, width=w, color=BLUE, label=YR(X['ms']))
    ax.set_xticks(list(x)); ax.set_xticklabels(MO(X['ms']), fontsize=9 if small else 10); ax.axhline(0, color='#888', lw=.8)
    if lab:
        for i, v in zip(x, s): ax.text(i + w / 2, v, f'{v:,.0f}', ha='center', va='bottom', fontsize=7.7 if len(s) <= 10 else 6.9, color=INK, fontweight='bold', path_effects=[pe.withStroke(linewidth=2.2, foreground='white')])
        ax.margins(y=.12)
    ax.get_yaxis().set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:,.0f}'))
    ax.annotate(f'({u})', xy=(0, 1.03), xycoords='axes fraction', fontsize=9.5, color='#5d6a66', ha='center', va='bottom')

def draw(X, od):
    plt = mpl(); G = B.GK; out = {}
    def save(fig, n): p = os.path.join(od, n); fig.savefig(p, dpi=200, bbox_inches='tight'); plt.close(fig); out[n] = p
    leg = dict(frameon=False, fontsize=9.5, loc='lower right', bbox_to_anchor=(1, 1.0), borderaxespad=0)
    # 한눈에 : 작은 그림 넷
    fig, axs = plt.subplots(2, 2, figsize=(7.2 * G, 3.7 * G))
    for ax, (t, s, p, u) in zip(axs.flat, (('토지 거래', X['land_tx']['경북']['s'], X['land_tx']['경북']['p'], '필지'), ('주택 매매', X['house_tx']['경북']['s'], X['house_tx']['경북']['p'], '호'),
                                         (None, None, None, None), ('인구 순이동', X['move']['경북']['s'], X['move']['경북']['p'], '명'))):
        if t:
            bars2(plt, ax, X, s, p, u, False, True); ax.texts[-1].set_visible(False)
            ax.set_title(f'{t} ({u})', fontsize=10.5, fontweight='bold', loc='left', pad=5)
        else:
            j, w = X['rent']['경북']['sj'], X['rent']['경북']['sw']; x = range(len(j)); ax.spines[['top', 'right']].set_visible(False); ax.tick_params(labelsize=9)
            ax.bar(x, j, color=BLUE, width=.7, label='전세'); ax.bar(x, w, bottom=j, color=LB, width=.7, label='월세')
            if X['rent_prev']:
                ps = X['rent']['경북']['ps']; ax.plot(x, ps, color='#5d6a66', lw=1.3, marker='o', ms=2.6)
                ax.annotate(YR(X['py']), (len(ps) - 1, ps[-1]), xytext=(6, 6), textcoords='offset points', ha='right', va='bottom', fontsize=8.2, color='#5d6a66')
            ax.set_xticks(list(x)); ax.set_xticklabels(MO(X['ms']), fontsize=9)
            ax.get_yaxis().set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:,.0f}')); ax.set_title('아파트 전월세 (건)', fontsize=10.5, fontweight='bold', loc='left', pad=5)
            ax.legend(frameon=False, fontsize=8.2, loc='lower right', bbox_to_anchor=(1.03, 1.02), ncol=3, borderaxespad=0, handlelength=.9, columnspacing=.6, handletextpad=.3)
        for l in ax.get_xticklabels()[1::2]: l.set_visible(False)
    axs[0][0].legend(frameon=False, fontsize=8.2, loc='lower right', bbox_to_anchor=(1.03, 1.02), ncol=2, borderaxespad=0, handlelength=.9, columnspacing=.7, handletextpad=.35)
    fig.tight_layout(h_pad=1.3, w_pad=1.5); save(fig, '그림_1_한눈에.png')
    for key, u, n, h in (('land_tx', '필지', '그림_2_토지거래.png', 1.42), ('house_tx', '호', '그림_4_주택매매.png', 1.85)):
        fig, ax = plt.subplots(figsize=(7.2 * G, h * G)); bars2(plt, ax, X, X[key]['경북']['s'], X[key]['경북']['p'], u); ax.legend(ncol=2, **leg); save(fig, n)
    # 도 밖 매입자 비중 (달별)
    r = X['split']['buyer_home']['raw']['경북']; T = [r['합계'][m] for m in X['ms']]; a = [r['관할시도외_서울'].get(m, 0) / t * 100 for m, t in zip(X['ms'], T)]; b = [r['관할시도외_기타'].get(m, 0) / t * 100 for m, t in zip(X['ms'], T)]
    X['out'] = {'s': [i + j for i, j in zip(a, b)], 'seoul': a, 'etc': b}
    fig, ax = plt.subplots(figsize=(7.2 * G, 1.9 * G)); ax.spines[['top', 'right']].set_visible(False); ax.tick_params(labelsize=10); x = range(len(a))
    ax.bar(x, a, color=BLUE, width=.62, label='서울'); ax.bar(x, b, bottom=a, color=LB, width=.62, label='그 밖의 시도')
    for i in x: ax.text(i, a[i] + b[i] + .6, f'{rnd(a[i] + b[i], 1):.1f}', ha='center', va='bottom', fontsize=9.5, color=INK, fontweight='bold')
    ax.set_ylim(0, max(X['out']['s']) * 1.2); ax.set_xticks(list(x)); ax.set_xticklabels(MO(X['ms']), fontsize=10); B.unit(ax, '%'); ax.legend(ncol=2, **leg); save(fig, '그림_3_도밖_매입자.png')
    # 아파트 가격지수 : 작년 12월 = 0
    fig, ax = plt.subplots(figsize=(7.2 * G, 2.7 * G)); ax.spines[['top', 'right']].set_visible(False); ax.tick_params(labelsize=10); x = range(len(X['ms']) + 1)
    for key, nm, lab, c, lw, ls in (('apt_idx', '경북', '경북 매매', BLUE, 2.4, '-'), ('apt_jidx', '경북', '경북 전세', RED, 2.4, '-'), ('apt_idx', '전국', '전국 매매', GREY, 1.5, '--'), ('apt_jidx', '전국', '전국 전세', '#e6a3a5', 1.5, '--')):
        ax.plot(x, [0] + X[key][nm]['s'], color=c, lw=lw, ls=ls, marker='o' if ls == '-' else None, ms=3.5, label=lab)
    ends = sorted(((X[k][n]['s'][-1], c) for k, n, c in (('apt_idx', '경북', BLUE), ('apt_jidx', '경북', RED), ('apt_idx', '전국', '#6d7688'), ('apt_jidx', '전국', '#c9686c'))), reverse=True); y0, y1 = ax.get_ylim(); gap = (y1 - y0) * .085; last = None
    for v, c in ends:
        yy = v if last is None or last - v >= gap else last - gap; last = yy; ax.text(len(X['ms']) + .15, yy, f'{sgn(v, 2, "")}', fontsize=9.5, color=c, fontweight='bold', va='center', path_effects=[__import__('matplotlib.patheffects', fromlist=['x']).withStroke(linewidth=3, foreground='white')])
    ax.axhline(0, color='#999', lw=.8); ax.set_xlim(-.3, len(X['ms']) + .85); ax.set_xticks(list(x)); ax.set_xticklabels(['작년\n12월'] + MO(X['ms']), fontsize=10); B.unit(ax, '%')
    ax.legend(ncol=4, handlelength=1.5, columnspacing=1.1, handletextpad=.5, **leg); save(fig, '그림_5_아파트가격_누적.png')
    # 전월세
    j, w = X['rent']['경북']['sj'], X['rent']['경북']['sw']; fig, ax = plt.subplots(figsize=(7.2 * G, 2.0 * G)); ax.spines[['top', 'right']].set_visible(False); ax.tick_params(labelsize=10); x = range(len(j))
    ax.bar(x, j, color=BLUE, width=.8, label='전세'); ax.bar(x, w, bottom=j, color=LB, width=.8, label='월세')
    import matplotlib.patheffects as pe; edge = lambda c: [pe.withStroke(linewidth=2.6, foreground=c)]
    for i in x: ax.text(i, j[i] / 2, f'{j[i]:,}', ha='center', va='center', color='white', fontsize=8.2, fontweight='bold', zorder=6, path_effects=edge(BLUE)); ax.text(i, j[i] + w[i] / 2, f'{w[i]:,}', ha='center', va='center', color=INK, fontsize=8.2, fontweight='bold', zorder=6, path_effects=edge(LB))
    if X['rent_prev']: ax.plot(x, X['rent']['경북']['ps'], color='#5d6a66', lw=1.8, marker='o', ms=4, label=f"{YR(X['py'])} 합계")
    ax.get_yaxis().set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:,.0f}')); ax.set_xticks(list(x)); ax.set_xticklabels(MO(X['ms']), fontsize=10); B.unit(ax, '건'); ax.legend(ncol=3, **leg); save(fig, '그림_6_전월세.png')
    # 순이동
    fig, ax = plt.subplots(figsize=(4.6 * G, 3.6 * G)); bars2(plt, ax, X, X['move']['경북']['s'], X['move']['경북']['p'], '명', False); ax.texts[-1].set_visible(False)
    ax.annotate('경북 순이동(명)', xy=(0, 1.02), xycoords='axes fraction', fontsize=9.5, color='#5d6a66', ha='left', va='bottom'); ax.legend(ncol=2, handlelength=1, columnspacing=.9, handletextpad=.4, **leg)
    for l in ax.get_xticklabels()[1::2]: l.set_visible(False)
    save(fig, '그림_7_순이동.png')
    B.split_chart(X['split'], od, out)
    out['지도_표지.png'] = B.sg_map({n: X['land_tx'][n]['y'] for n in NM}, od, '지도_표지.png', '%', 1)
    out['지도_토지.png'] = B.sg_map({n: X['land_tx'][n]['y'] for n in NM}, od, '지도_토지.png', '%', 1, small=True)
    out['지도_주택.png'] = B.sg_map({n: X['house_tx'][n]['y'] for n in NM}, od, '지도_주택.png', '%', 1, small=True)
    out['지도_순이동.png'] = B.sg_map({n: X['move'][n]['net'] for n in NM}, od, '지도_순이동.png', '명', 0, small=True)
    return out

# ───────── 문장 (사실만) ─────────
def pn(v): return '0' if round(v) == 0 else f'{v:+,.0f}'
def top(d, k=3, u='필지', key='t'): return ', '.join(f'{n}({d[n][key]:,.0f}{u})' for n in sorted(NM, key=lambda n: -d[n][key])[:k])
def span(ms): return f'{ms[0][:4]}년 {int(ms[0][4:])}~{int(ms[-1][4:])}월'

def lines(X):
    ms = X['ms']; P = span(ms); S = []
    def vol(key, name, u, nm2=None):
        v = X[key]['경북']; hi, lo = max(range(len(ms)), key=lambda i: v['s'][i]), min(range(len(ms)), key=lambda i: v['s'][i]); up = [n for n in NM if X[key][n]['t'] > X[key][n]['q']]
        return [(f"{P} 경북 {name}는 {v['t']:,.0f}{u}로 전년 동기({v['q']:,.0f}{u}) 대비 {chg(v['y'])}하였다.", 0),
                (f"한 달 평균 {v['t'] / len(ms):,.0f}{u}이며, 가장 많은 달은 {int(ms[hi][4:])}월({v['s'][hi]:,.0f}{u}), 가장 적은 달은 {int(ms[lo][4:])}월({v['s'][lo]:,.0f}{u})이다.", 1),
                (f"거래가 많은 시군은 {top(X[key], u=u)} 순이며, 전년 동기보다 늘어난 시군은 {len(up)}곳이다.", 1)]
    L, U, H = X['land_tx']['경북'], X['pure_tx']['경북'], X['house_tx']['경북']; a, j = X['apt_idx'], X['apt_jidx']; R, M, A = X['rent']['경북'], X['move']['경북'], X['apt']['경북']
    D_ = {'land': vol('land_tx', '토지 거래(전체)', '필지') + [(f"순수토지 거래는 {U['t']:,.0f}필지로 전년 동기({U['q']:,.0f}필지) 대비 {chg(U['y'])}하였다.", 0), (f"거래가 많은 시군은 {top(X['pure_tx'])} 순이다.", 1)],
          'house': vol('house_tx', '주택 매매 거래(아파트·단독·연립·다세대 등 모든 주택)', '호'),
          'price': [(f"경북 아파트 매매가격지수는 작년 12월 대비 {ts(a['경북']['c'], 2)}이다 (전국 {ts(a['전국']['c'], 2)}).", 0), (f"경북 아파트 전세가격지수는 작년 12월 대비 {ts(j['경북']['c'], 2)}이다 (전국 {ts(j['전국']['c'], 2)}).", 0),
                    (f"매매가격지수가 오른 시군은 부동산원 공표 11개 시군 중 {sum(1 for n in NM if n in a and a[n]['c'] > 0)}곳, 전세가격지수가 오른 시군은 {sum(1 for n in NM if n in j and j[n]['c'] > 0)}곳이다.", 1)],
          'apt': [(f"신고된 아파트 매매는 {A['n']:,}건이며 3.3㎡당 중위 가격은 {rnd(A['med'], 0):,.0f}만 원이다 (전년 동기 {rnd(A['pmed'], 0):,.0f}만 원).", 0)],
          'rent': [(f"{P} 경북 아파트 전월세 계약은 {R['n']:,}건으로 전년 동기({R['pn']:,}건) 대비 {chg(R['y'])}하였다.", 0), (f"전세 {R['j']:,}건, 월세 {R['w']:,}건으로 전세 비중은 {rnd(R['jr'], 1):.1f}%이다 (전년 동기 {rnd(R['pjr'], 1):.1f}%).", 1)] if X['rent_prev'] else
                  [(f"{P} 경북 아파트 전월세 계약은 {R['n']:,}건(전세 {R['j']:,}건, 월세 {R['w']:,}건)으로 한 달 평균 {R['n'] / len(ms):,.0f}건이며, 전세 비중은 {rnd(R['jr'], 1):.1f}%이다.", 0)],
          'rent2': [
                   (f"전세 계약의 3.3㎡당 보증금 중위값은 {rnd(R['jp'], 0):,.0f}만 원이고, 갱신 계약은 전체의 {rnd(R['rn'], 1):.1f}%이다.", 1)],
          'move': [(f"{P} 경북 인구 이동은 전입 {M['in']:,.0f}명, 전출 {M['out']:,.0f}명으로 순이동 {M['net']:,.0f}명(전년 동기 {M['pnet']:,.0f}명)이다.", 0)]}
    plus = [n for n in NM if X['move'][n]['net'] > 0]; D_['move'].append((f"순유입 시군은 {len(plus)}곳({', '.join(f'{n} {pn(X['move'][n]['net'])}명' for n in plus)})이다.", 1))
    b = X['split']['buyer_home']; t = b['v']['경북']; w = lambda k, c: rnd(X['split'][k]['v']['경북'][c] / X['split'][k]['v']['경북'][X['split'][k]['tot']] * 100, 1)
    D_['split'] = [(f"매입자 거주지별로 보면 {t['합계']:,.0f}필지 중 같은 시군 {w('buyer_home', '관할시군구내'):.1f}%, 도내 다른 시군 {w('buyer_home', '관할시도내'):.1f}%, 서울 {w('buyer_home', '관할시도외_서울'):.1f}%, 그 밖의 시도 {w('buyer_home', '관할시도외_기타'):.1f}%이다.", 0),
                   ('지목별로는 ' + ', '.join(f"{l} {w('land_jimok', c):.1f}%" for c, l in X['split']['land_jimok']['cats']) + '이다.', 1),
                   (f"토지 매매 {X['split']['buyer_age']['v']['경북']['합계']:,.0f}필지의 매입자 연령대는 " + ', '.join(f"{l} {w('buyer_age', c):.1f}%" for c, l in X['split']['buyer_age']['cats']) + '이다.', 1)]
    o = (t['관할시도외_서울'] + t['관할시도외_기타']) / t['합계'] * 100; s = X['out']['s']; hi, lo = s.index(max(s)), s.index(min(s))
    D_['out'] = [(f"{P} 경북 토지 거래 중 도 밖 매입자(서울·그 밖의 시도) 비중은 {rnd(o, 1):.1f}%이다.", 0), (f"가장 높은 달은 {int(ms[hi][4:])}월({rnd(s[hi], 1):.1f}%), 가장 낮은 달은 {int(ms[lo][4:])}월({rnd(s[lo], 1):.1f}%)이다.", 1)]
    D_['rent'] += D_.pop('rent2')
    D_['all'] = [D_['land'][0], (D_['land'][3][0], 0), (f"주택 매매는 {H['t']:,.0f}호로 전년 동기({H['q']:,.0f}호) 대비 {chg(H['y'])}하였다.", 0),
                 (f"아파트 가격지수는 작년 12월 대비 매매 {ts(a['경북']['c'], 2)}, 전세 {ts(j['경북']['c'], 2)}이다 (전국 매매 {ts(a['전국']['c'], 2)}, 전세 {ts(j['전국']['c'], 2)}).", 0),
                 (f"아파트 전월세 계약은 {R['n']:,}건으로 전년 동기({R['pn']:,}건) 대비 {chg(R['y'])}하였으며 전세 비중은 {rnd(R['jr'], 1):.1f}%이다." if X['rent_prev'] else f"아파트 전월세 계약은 {R['n']:,}건이며 전세 비중은 {rnd(R['jr'], 1):.1f}%이다.", 0), (f"인구 순이동은 {M['net']:,.0f}명이다 (전년 동기 {M['pnet']:,.0f}명).", 0)]
    return D_

# ───────── 표 ─────────
CSS = B.CSS + """
.cv .toc{gap:4mm}.cv .toc a{color:inherit;text-decoration:none;flex:none;white-space:nowrap}.cv .toc i{font-size:14pt}
table.mx{font-size:9.7pt;line-height:1.16;margin-bottom:0;table-layout:fixed}table.mx th{font-size:9.4pt;padding:2px 3px;text-align:right}table.mx th:first-child{text-align:left;width:15.5mm}table.mx th:last-child{width:17mm}
table.mx td{padding:.9px 3px}table.mx td:first-child{text-align:left;font-weight:700;white-space:nowrap}table.mx td:last-child{font-weight:700;background:#f2f6f5}
table.mx.y{font-size:9.1pt}table.mx.y th{font-size:8.9pt}
table.mx td.hi{background:#fbdcd8;font-weight:700;color:#a30d24}table.mx td.lo{background:#dbe7f8;color:#164f98;font-weight:700}
.key{font-size:10.5pt;color:#3e4b47;margin:0 0 2px;font-weight:700}.key i{font-style:normal;display:inline-block;width:12px;height:12px;vertical-align:-1px;margin:0 4px 0 0}.key span{margin-right:12px}
table.ol{font-size:10.6pt;line-height:1.1;margin-bottom:0}table.ol th{font-size:9.8pt;line-height:1.2;text-align:right;vertical-align:bottom;padding:2px 4px}table.ol td{padding:1.2px 4px;vertical-align:middle;white-space:nowrap}
table.ol td:first-child,table.ol th:first-child{text-align:left;font-weight:700}table.ol td.sp{padding:0 6px 0 2px;width:25mm}table.ol svg{display:block;width:24mm;height:5.2mm}
.pc{font-size:9.6pt;font-weight:700}.pc.u{color:#c8102e}.pc.d{color:#1b64be}.pc.z{color:#5d6a66}
table.mo{font-size:11pt;line-height:1.25}table.mo th{font-size:9.8pt;line-height:1.2;vertical-align:bottom;white-space:nowrap;padding:3px 3px}table.mo td{white-space:nowrap;padding:1px 4px}table.mo td:first-child,table.mo th:first-child{text-align:left;font-weight:700}table.mo tr.sum td{font-weight:700;background:#f2f6f5}table.mo tr.sum.f td{border-top:1.5px solid #1d2a26}
.sm{font-size:11pt;font-weight:400;color:#5d6a66}
table.pl{font-size:11pt;line-height:1.2;margin-bottom:4px}table.pl th{font-size:10.2pt;line-height:1.2;vertical-align:bottom}table.pl th.g{text-align:center;border-bottom:1px solid #b9c5c1;font-size:11pt}table.pl tr+tr th{border-top:0}
table.pl td:first-child,table.pl th:first-child{text-align:left}table.pl td:first-child{padding-left:16px;color:#3e4b47;white-space:nowrap}table.pl tr.b td{font-weight:700;background:#f2f6f5}table.pl tr.b td:first-child{padding-left:4px;color:inherit}table.pl .g1{padding-left:16px}
"""
def esc(x): return str(x).replace('&', '&amp;').replace('<', '&lt;')
def pc(v, d=1, unit='%'):   # 증감 : +빨강 · -파랑
    if v is None: return '-'
    t = sgn(v, d, unit); return f'<span class="pc {"z" if rnd(v, d) == 0 else "u" if v > 0 else "d"}">{t}</span>'

def matrix(X, key, title, u):   # 시군 × 달 : 그 시군에서 가장 많은 달 · 가장 적은 달에 색
    th = '<tr><th>구분</th>' + ''.join(f'<th>{m}</th>' for m in MO(X['ms'])) + '<th>누계</th></tr>'; tr = ''
    for n in ['경북'] + NM:
        v = X[key][n]; a, b = max(v['s']), min(v['s'])
        tr += f'<tr class="{"hl" if n == "경북" else ""}"><td>{n}</td>' + ''.join(f'<td class="{"" if a == b else "hi" if x == a else "lo" if x == b else ""}">{x:,.0f}</td>' for x in v['s']) + f'<td>{v["t"]:,.0f}</td></tr>'
    return f'<h3>{title} <span class="sm">· 단위 {u}</span></h3><table class="mx{" y" if len(X["ms"]) > 10 else ""}"><thead>{th}</thead><tbody>{tr}</tbody></table>'

def spark(v):   # 달별 막대 (가장 많은 달만 진하게)
    m = max(v) or 1; w = 100 / len(v); k = v.index(max(v))
    return '<svg viewBox="0 0 100 24" preserveAspectRatio="none">' + ''.join(f'<rect x="{i * w + w * .14:.2f}" y="{24 - max(x / m * 22, .8):.2f}" width="{w * .72:.2f}" height="{max(x / m * 22, .8):.2f}" fill="{BLUE if i == k else LB}"/>' for i, x in enumerate(v)) + '</svg>'

def onelines(X):   # 우리 시군 한 줄 요약
    a, b = int(X['ms'][0][4:]), int(X['ms'][-1][4:])
    th = f'<tr><th>시군</th><th>토지 거래<br>(필지)</th><th>전년<br>동기比</th><th style="text-align:center">달별 ({a}~{b}월)</th><th>주택 매매<br>(호)</th><th>전년<br>동기比</th><th style="text-align:center">달별 ({a}~{b}월)</th><th>아파트값<br>누계</th><th>전월세<br>(건)</th><th>순이동<br>(명)</th></tr>'; tr = ''
    for n in NM:
        L, H, I = X['land_tx'][n], X['house_tx'][n], X['apt_idx'].get(n)
        tr += f'<tr><td>{n}</td><td>{L["t"]:,.0f}</td><td>{pc(L["y"])}</td><td class="sp">{spark(L["s"])}</td><td>{H["t"]:,.0f}</td><td>{pc(H["y"])}</td><td class="sp">{spark(H["s"])}</td><td>{sgn(I["c"], 2) if I else "-"}</td><td>{X["rent"][n]["n"]:,}</td><td>{pn(X["move"][n]["net"])}</td></tr>'
    return f'<table class="ol"><thead>{th}</thead><tbody>{tr}</tbody></table>'

def monthly(X):   # 한눈에 : 달 × 지표
    L, U, H, A, R, M, a, j = X['land_tx']['경북'], X['pure_tx']['경북'], X['house_tx']['경북'], X['apt']['경북'], X['rent']['경북'], X['move']['경북'], X['apt_idx']['경북'], X['apt_jidx']['경북']
    th = '<tr>' + ''.join(f'<th>{h}</th>' for h in ('구분', '토지 거래<br>(필지)', '순수토지<br>(필지)', '주택 매매<br>(호)', '아파트<br>매매(건)', '아파트<br>전월세(건)', '전세<br>비중(%)', '아파트값<br>매매(%)', '아파트값<br>전세(%)', '인구<br>순이동(명)')) + '</tr>'
    r = lambda c, v: f'<tr class="{c}">' + ''.join(f'<td>{x}</td>' for x in v) + '</tr>'; tr = ''
    for i, m in enumerate(MO(X['ms'])):
        q = R['sj'][i] + R['sw'][i]
        tr += r('', [m, f"{L['s'][i]:,.0f}", f"{U['s'][i]:,.0f}", f"{H['s'][i]:,.0f}", f"{A['s'][i]:,}", f'{q:,}' if q else '-', f"{rnd(R['sj'][i] / q * 100, 1):.1f}" if q else '-', sgn(a['m'][i], 2, ''), sgn(j['m'][i], 2, ''), pn(M['s'][i])])
    tr += r('sum f', ['누계', f"{L['t']:,.0f}", f"{U['t']:,.0f}", f"{H['t']:,.0f}", f"{A['n']:,}", f"{R['n']:,}", f"{rnd(R['jr'], 1):.1f}", sgn(a['c'], 2, ''), sgn(j['c'], 2, ''), pn(M['net'])])
    tr += r('sum', ['전년 동기', f"{L['q']:,.0f}", f"{U['q']:,.0f}", f"{H['q']:,.0f}", f"{A['pn']:,}", *([f"{R['pn']:,}", f"{rnd(R['pjr'], 1):.1f}"] if X['rent_prev'] else ['-', '-']), sgn(a['pc'], 2, ''), sgn(j['pc'], 2, ''), pn(M['pnet'])])
    tr += r('sum', ['증감', pc(L['y']), pc(U['y']), pc(H['y']), pc(pct(A['n'], A['pn'])), *([pc(R['y']), pc(R['jr'] - R['pjr'], 1, '%p')] if X['rent_prev'] else ['-', '-']), pc(None if a['pc'] is None else a['c'] - a['pc'], 2, '%p'), pc(None if j['pc'] is None else j['c'] - j['pc'], 2, '%p'), pc(M['net'] - M['pnet'], 0, '명')])
    return f'<table class="mo"><thead>{th}</thead><tbody>{tr}</tbody></table>'

def tabs(X):
    T = {}; ALL = ['전국', '경북'] + NM; F = lambda v: f'{v:,.0f}'; y0, y1 = X['py'][0][:4], X['ms'][0][:4]
    T['tx'] = ('시군별 토지 거래량 (단위 필지)', ['구분', f'전체 {y1}년', f'{y0}년', '전년 동기比', f'순수토지 {y1}년', f'{y0}년', '전년 동기比'],
               [[n, F(X['land_tx'][n]['t']), F(X['land_tx'][n]['q']), sgn(X['land_tx'][n]['y']), F(X['pure_tx'][n]['t']), F(X['pure_tx'][n]['q']), sgn(X['pure_tx'][n]['y'])] for n in ALL])
    k = len(X['ms'])
    T['house'] = ('시군별 주택 매매 거래량 (단위 호 · 아파트·단독·다가구·연립·다세대 모두)', ['구분', f'{y1}년', f'{y0}년', '증감', '전년 동기比', '한 달 평균'],
                  [[n, F(X['house_tx'][n]['t']), F(X['house_tx'][n]['q']), pn(X['house_tx'][n]['t'] - X['house_tx'][n]['q']), sgn(X['house_tx'][n]['y']), F(X['house_tx'][n]['t'] / k)] for n in ALL])
    ix = [n for n in ALL if n in X['apt_idx']]
    T['idx'] = ('시군별 아파트 가격지수 변동률 (단위 %)', ['구분', '매매 누계', '전년 동기 누계', '매매 전년동월比', '전세 누계', '전년 동기 누계', '전세 전년동월比'],
                [[n] + [sgn(X[q][n][z], 2) for q in ('apt_idx', 'apt_jidx') for z in ('c', 'pc', 'y')] for n in ix])
    T['apt'] = ('시군별 아파트 매매 신고 건수와 3.3㎡당 중위 가격', ['구분', f'신고 {y1}년(건)', f'{y0}년(건)', '전년 동기比', f'중위 가격 {y1}년(만원)', f'{y0}년(만원)'],
                [[n, F(X['apt'][n]['n']), F(X['apt'][n]['pn']), sgn(pct(X['apt'][n]['n'], X['apt'][n]['pn'])), n0(X['apt'][n]['med']), n0(X['apt'][n]['pmed'])] for n in ['경북'] + NM])
    T['rent'] = ('시군별 아파트 전월세 계약', ['구분', f'계약 {y1}년(건)', f'{y0}년(건)', '전년 동기比', '전세', '월세', '전세 비중(%)', '3.3㎡당 전세(만원)'],
                 [[n, F(v['n']), F(v['pn']), sgn(v['y']), F(v['j']), F(v['w']), f"{rnd(v['jr'], 1):.1f}" if v['jr'] is not None else '-', n0(v['jp'])] for n, v in ((n, X['rent'][n]) for n in ['경북'] + NM)]) if X['rent_prev'] else ('시군별 아파트 전월세 계약', ['구분', '계약(건)', '전세', '월세', '전세 비중(%)', '3.3㎡당 전세(만원)', '한 달 평균(건)'],
                 [[n, F(v['n']), F(v['j']), F(v['w']), f"{rnd(v['jr'], 1):.1f}" if v['jr'] is not None else '-', n0(v['jp']), F(v['n'] / k)] for n, v in ((n, X['rent'][n]) for n in ['경북'] + NM)])
    T['busy'] = ('거래가 많은 아파트 단지', ['시군', '읍면동', '단지', '거래', '중위 금액'], [[b[0], b[1], esc(b[2]), f'{b[3]}건', eok(b[4])] for b in X['busy'][:20]])
    T['high'] = ('금액이 높은 아파트 매매', ['시군', '읍면동', '단지', '전용', '층', '계약', '금액'], [[r['sg'], r.get('umd', ''), esc(r['n']), f"{float(r['a']):.0f}㎡", r.get('f', ''), f"{int(r['d'][4:6])}월", eok(r['p'])] for r in X['high'][:15]])
    bz = {n: next((b for b in X['busy'] if b[0] == n), None) for n in NM}
    T['bz'] = ('시군별 거래가 가장 많은 아파트 단지', ['시군', '읍면동', '단지', '거래', '중위 금액'], [[n, bz[n][1], esc(bz[n][2]), f'{bz[n][3]}건', eok(bz[n][4])] if bz[n] else [n, '-', '거래 없음', '-', '-'] for n in NM])
    T['best'] = ('시군별 최고가 아파트 매매', ['시군', '읍면동', '단지', '전용', '층', '계약', '금액'],
                 [[n, r.get('umd', ''), esc(r['n']), f"{float(r['a']):.0f}㎡", r.get('f', ''), f"{int(r['d'][4:6])}월", eok(r['p'])] if (r := X['best'][n]) else [n, '-', '거래 없음', '-', '-', '-', '-'] for n in NM])
    s = X['split']; q = lambda k_, n, c: f"{rnd(s[k_]['v'][n].get(c, 0) / s[k_]['v'][n][s[k_]['tot']] * 100, 1):.1f}"
    T['split'] = (f'시군별 토지 거래 나눠 보기 (비중 %)', ['구분'] + [''] * 8, [[n, F(s['buyer_home']['v'][n]['합계'])] + [q('buyer_home', n, c) for c, _ in s['buyer_home']['cats']] + [q('land_jimok', n, '대지'), f"{rnd((s['land_jimok']['v'][n]['전'] + s['land_jimok']['v'][n]['답']) / s['land_jimok']['v'][n]['지목별합계'] * 100, 1):.1f}", q('land_jimok', n, '임야')] for n in ALL])
    T['age'] = ('시군별 토지 매매 매입자 연령대 (비중 %)', ['구분', '토지 매매(필지)'] + [l for _, l in s['buyer_age']['cats']], [[n, F(s['buyer_age']['v'][n]['합계'])] + [q('buyer_age', n, c) for c, _ in s['buyer_age']['cats']] for n in ALL])
    m = X['move']; T['move'] = ('시군별 인구 이동 (명)', ['구분', '총전입', '총전출', '순이동', '전년 동기'], [[n, F(m[n]['in']), F(m[n]['out']), pn(m[n]['net']), pn(m[n]['pnet'])] for n in ['경북'] + NM])
    return T

# ───────── 농어촌 기본소득 시범지역 인구 이동 (선정일과 숫자만) ─────────
IN, OUT, IN2, OUT2, SAME = '시도간전입', '시도간전출', '시도내이동-시군구간 전입', '시도내이동-시군구간 전출', '시도내이동-시군구내'
PROW = [('전입', ['총전입'], [], 1), ('도 밖에서', [IN], [], 0), ('도내 다른 시군에서', [IN2], [], 0), ('군 안에서', [SAME], [], 0),
        ('전출', ['총전출'], [], 1), ('도 밖으로', [OUT], [], 0), ('도내 다른 시군으로', [OUT2], [], 0), ('군 안에서', [SAME], [], 0),
        ('순이동', ['순이동'], [], 1), ('도 밖과', [IN], [OUT], 0), ('도내 다른 시군과', [IN2], [OUT2], 0)]
def mspan(q): return f'{q[0][:4]}년 {int(q[0][4:])}~{int(q[-1][4:])}월' if q[0][:4] == q[-1][:4] else f'{q[0][:4]}년 {int(q[0][4:])}월~{q[-1][:4]}년 {int(q[-1][4:])}월'
def pilot(X):
    out = []
    for n, d in PILOT:
        y, m = d.split('. ')[:2]; s = f'{y}{int(m):02d}'; A, Z = [step(s, k) for k in range(-PN, 0)], [step(s, k) for k in range(PN)]; v = X['mv'][n]
        g = lambda q, p, o: sum(v[i][t] for i in p for t in q) - sum(v[i][t] for i in o for t in q)
        out.append({'n': n, 'd': d, 's': s, 'A': A, 'Z': Z, 'r': [(l, g(A, p, o), g(Z, p, o), b) for l, p, o, b in PROW]})   # 달이 모자라면 여기서 멈춤 (KeyError)
    return out

def pilot_chart(X, od):
    plt = mpl(); import matplotlib.patheffects as pe; G = B.GK; MS = rng(X['py'][0], X['ms'][-1]); x = range(len(MS))
    fig, axs = plt.subplots(len(PILOT), 1, figsize=(7.2 * G, 4.1 * G), sharex=True, sharey=True)
    for ax, o in zip(axs, pilot(X)):
        v = X['mv'][o['n']]; a, b = [v['총전입'][m] for m in MS], [v['총전출'][m] for m in MS]; k = MS.index(o['s'])
        ax.spines[['top', 'right']].set_visible(False); ax.tick_params(labelsize=9)
        ax.bar([i - .21 for i in x], a, width=.42, color=BLUE, label='전입'); ax.bar([i + .21 for i in x], b, width=.42, color=LB, label='전출')
        ax.axvline(k - .5, color='#5d6a66', lw=1.1, ls=(0, (4, 3))); ax.annotate(o['d'] + ' 선정', (k - .5, .8), xycoords=('data', 'axes fraction'), xytext=(-5, 0), textcoords='offset points', ha='right', va='top', fontsize=9.3, color='#3e4b47', fontweight='bold')
        for i in range(k, k + PN): ax.text(i - .21, a[i], f'{a[i]:,.0f}', ha='center', va='bottom', fontsize=8.6, color=INK, fontweight='bold', path_effects=[pe.withStroke(linewidth=2.2, foreground='white')])
        ax.set_title(f"{o['n']} (명)", fontsize=10.5, fontweight='bold', loc='left', pad=6); ax.margins(x=.01, y=.17)
        ax.get_yaxis().set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:,.0f}'))
    axs[0].legend(ncol=2, frameon=False, fontsize=9.5, loc='lower right', bbox_to_anchor=(1, 1.0), borderaxespad=0)
    axs[-1].set_xticks(list(x)); axs[-1].set_xticklabels([f'{int(m[4:])}' + (f'\n{m[:4]}년' if m[4:] == '01' else '월' if i == len(MS) - 1 else '') for i, m in enumerate(MS)], fontsize=9)
    fig.tight_layout(h_pad=1.4); p = os.path.join(od, '그림_8_기본소득.png'); fig.savefig(p, dpi=200, bbox_inches='tight'); plt.close(fig); return p

def pilot_lines(X):   # 달마다의 전입은 그림에, 나머지는 표에 있으므로 문장은 짧게
    P = pilot(X); net = lambda o, k, z: pn(o['r'][k][2 if z else 1]); ex = lambda n, ms: sum(X['mv'][n][IN][m] - X['mv'][n][OUT][m] for m in ms); n = P[0]['n']; M = X['move']['경북']
    return [(f"{o['n']}({o['d']} 선정)은 선정 달부터 {PN}개월 순이동이 {net(o, 8, 1)}명이다 (앞 {PN}개월 {net(o, 8, 0)}명).", 0) for o in P] + [
            ('이 가운데 도 밖과의 순이동은 ' + ', '.join(f"{o['n']} {net(o, 9, 1)}명" for o in P) + '이다.', 1),
            (f"{span(X['ms'])} 도 밖과의 순이동은 {n} {pn(ex(n, X['ms']))}명(전년 동기 {pn(ex(n, X['py']))}명), 경북 {pn(M['net'])}명(전년 동기 {pn(M['pnet'])}명)이다.", 1)]

def pilot_table(X):
    P = pilot(X); sh = lambda q: f'{q[0][:4]}년<br>{int(q[0][4:])}~{int(q[-1][4:])}월' if q[0][:4] == q[-1][:4] else f'{q[0][:4]}년 {int(q[0][4:])}월~<br>{q[-1][:4]}년 {int(q[-1][4:])}월'
    th = '<tr><th rowspan="2">구분</th>' + ''.join(f'<th colspan="3" class="g">{o["n"]} ({o["d"]} 선정)</th>' for o in P) + '</tr><tr>' + ''.join(f'<th class="g1">{sh(o["A"])}</th><th>{sh(o["Z"])}</th><th>증감</th>' for o in P) + '</tr>'; tr = ''
    for i, (l, _, _, b) in enumerate(PROW):
        f = pn if i >= 8 else lambda v: f'{v:,.0f}'
        tr += f'<tr class="{"b" if b else ""}"><td>{l}</td>' + ''.join(f'<td class="g1">{f(o["r"][i][1])}</td><td>{f(o["r"][i][2])}</td><td>{pn(o["r"][i][2] - o["r"][i][1])}</td>' for o in P) + '</tr>'
    return f'<h3>선정 앞뒤 {PN}개월 비교 <span class="sm">· 단위 명</span></h3><table class="pl"><thead>{th}</thead><tbody>{tr}</tbody></table>'

# ───────── 통합본 (PDF) ─────────
def notes(X):
    P0, P1 = span(X['py']), span(X['ms'])
    return ['자료 : 한국부동산원(부동산거래현황(행정구역·매입자 거주지·지목·매입자 연령대별), 전국주택가격동향조사), 국토교통부(아파트 매매·전월세 실거래가 공개 자료), 국가데이터처(국내인구이동통계)',
            '유의 : ' + ' · '.join([f'전년 동기는 {P0}이며, 증감은 {P1} 누계와 비교한 값임', '가격지수 누계는 작년 12월 대비이며 부동산원 공표 지역(경북 11개 시군)만 있음', '실거래 가격은 해제 거래를 빼고, 3.3㎡당 중위값은 5건 이상일 때만 냄',
                                '전월세는 아파트만이며 갱신 계약을 포함함(갱신이 몰린 달은 전세 비중이 높게 나타날 수 있음)' + ('' if X['rent_prev'] else ', 전년 동기 자료는 모으지 않아 비교하지 않음'), '토지 거래 나눠 보기의 매입자 거주지·지목은 토지 거래(전체), 매입자 연령대는 토지 매매 기준',
                                '인구 이동은 주민등록 전입신고 기준으로 실제 이동과 다를 수 있음', '+는 상승·증가, -는 하락·감소', f'실거래(아파트 매매·전월세)는 {X["txd"]}까지 신고된 자료'])]

def pdf(X, G, path, tag):
    ms = X['ms']; P = span(ms); Y = ms[0][:4]; S = lines(X); T = tabs(X); H = B.html_table
    img = lambda n: f'<img src="data:image/png;base64,{B.base64.b64encode(open(G[n], "rb").read()).decode()}">' if G.get(n) else ''
    def ps(k):
        out, first = [], True
        for x, sub in S[k]: out.append(f'<li class="{"s" if sub else ""}">{B.hl(x, bool(sub), first and not sub)}</li>'); first = first and bool(sub)
        return '<ul class="t">' + ''.join(out) + '</ul>'
    def part(i, n, t, src): return f'<div class="part" id="p{i}"><i>{n}</i><h2>{t}</h2><span>{src}</span></div>'
    blk = lambda *x: '<div class="blk">' + ''.join(x) + '</div>'; pb = '<div class="pb"></div>'; sm = lambda t: f' <span class="sm">· {t}</span>'
    def k(t, v, s_): return f'<div><span>{t}</span><b>{v}</b><small>{s_}</small></div>'
    L, U, Hs, R = X['land_tx']['경북'], X['pure_tx']['경북'], X['house_tx']['경북'], X['rent']['경북']
    TOC = [('Ⅰ', '한눈에', '달마다 · 누계'), ('Ⅱ', '땅', '토지 거래 · 시군별 월별 · 나눠 보기'), ('Ⅲ', '집', '주택 매매 · 아파트 가격 · 전월세 · 단지'), ('Ⅳ', '우리 시군', '한 줄 요약 · 인구 이동'), ('Ⅴ', '붙임', '담당자가 붙이는 칸')]
    key = '<p class="key"><span><i style="background:#fbdcd8"></i>가장 많은 달</span><span><i style="background:#dbe7f8"></i>가장 적은 달</span><span style="font-weight:400;color:#5d6a66">시군마다 따로 표시</span></p>'
    body = f"""<div class="cv toca"><div class="t1">경상북도 부동산 통계 통합본</div><h1>{Y} <em>경북</em> 부동산</h1>
<div class="t2">{P} 누계{" · " + tag if tag else ""} · 토지 거래 · 주택 매매 · 아파트 가격 · 전월세 · 인구 이동</div>
<div class="map">{img('지도_표지.png')}</div><div class="mc">시군별 토지 거래량 전년 동기 대비({P}, %) · 빨강 증가 · 파랑 감소 · 자료 한국부동산원</div>
<div class="strip">{k('토지 거래', f"{L['t']:,.0f}필지", '전년 동기 대비 ' + B.arw(L['y']))}{k('순수토지 거래', f"{U['t']:,.0f}필지", '전년 동기 대비 ' + B.arw(U['y']))}{k('주택 매매(전체 유형)', f"{Hs['t']:,.0f}호", '전년 동기 대비 ' + B.arw(Hs['y']))}{k('아파트 전월세', f"{R['n']:,}건", '전년 동기 대비 ' + B.arw(R['y']) if X['rent_prev'] else f"전세 비중 {rnd(R['jr'], 1):.1f}%")}</div>
<div class="toc">{''.join(f'<a href="#p{i}"><i>{n}</i>{t}<b>{{{{P{i}}}}}쪽</b></a>' for i, (n, t, _) in enumerate(TOC, 1))}</div><div class="org"><span>경상북도 건설도시국 토지정보과</span><span>{X['made']} 작성</span></div></div>"""
    p = lambda i: part(i, *TOC[i - 1])
    body += pb + p(1) + blk(ps('all')) + monthly(X) + blk(img('그림_1_한눈에.png'))
    body += pb + p(2) + blk(f'<h3>토지 거래{sm(P)}</h3>', ps('land'), img('그림_2_토지거래.png')) + H(T['tx'], True, 'tx1')
    body += pb + '<div class="un">' + key + matrix(X, 'land_tx', '시군별 월별 토지 거래', '필지') + '</div>' + matrix(X, 'pure_tx', '시군별 월별 순수토지 거래', '필지')
    body += pb + blk(f'<h3>토지 거래 나눠 보기{sm(P + " · 필지 기준")}</h3>', ps('split'), img('그림_7_토지거래_나눠보기.png')) + B.fold_split(T['split'])
    body += pb + blk(f'<h3>도 밖 매입자 비중{sm("경북 토지 거래 · 필지 기준")}</h3>', ps('out'), img('그림_3_도밖_매입자.png')) + H(T['age'], True, 'sgl')
    body += pb + p(3) + blk(f'<h3>주택 매매{sm(P)}</h3>', ps('house'), img('그림_4_주택매매.png')) + H(T['house'], True, 'tx1')
    body += pb + '<div class="un">' + key + matrix(X, 'house_tx', '시군별 월별 주택 매매', '호') + '</div>' + H(T['apt'], True, 'tx1')
    body += pb + blk(f'<h3>아파트 가격{sm("그래프는 작년 12월을 0으로 놓은 누적 변동률")}</h3>', ps('price'), img('그림_5_아파트가격_누적.png')) + H(T['idx'], True, 'big')
    body += pb + blk(f'<h3>아파트 전월세{sm(X["txd"] + " 신고분까지")}</h3>', ps('rent'), img('그림_6_전월세.png')) + H(T['rent'], True, 'tx1') + (f'<p class="mc2" style="text-align:left">샘플 : {X["rent_gap"]} 자료는 아직 받는 중이라 작년 값에서 빠져 있음</p>' if X['rent_gap'] else '')
    body += pb + H(T['busy']) + H(T['high'])
    body += pb + H(T['bz'], True, 'tx1') + H(T['best'], True, 'tx1')
    body += pb + p(4) + f'<div class="two mp"><div><p class="mt">토지 거래량 전년 동기 대비 (%)</p>{img("지도_토지.png")}</div><div><p class="mt">주택 매매 거래량 전년 동기 대비 (%)</p>{img("지도_주택.png")}</div></div><p class="mc2">{P} 누계 · 빨강 증가 · 파랑 감소</p>' + onelines(X)
    body += pb + blk(f'<h3>인구 이동{sm("전입·전출 · " + P)}</h3>', ps('move')) + '<div class="two mv"><div>' + H(T['move'], True, 'sgl tight') + '</div><div>' + img('지도_순이동.png') + '<p class="mc">시군별 순이동(명) · 빨강 순유입 · 파랑 순유출</p>' + img('그림_7_순이동.png') + '</div></div>'
    if os.environ.get('YEAR_PILOT') == '1':
        G['그림_8_기본소득.png'] = pilot_chart(X, os.path.dirname(path)); S['pilot'] = pilot_lines(X)
        body += pb + blk(f'<h3>농어촌 기본소득 시범지역 인구 이동{sm("·".join(n for n, _ in PILOT))}</h3>', ps('pilot'), img('그림_8_기본소득.png')) + pilot_table(X) + '<p class="mc2" style="text-align:left">자료 : 국가데이터처 국내인구이동통계, 선정일은 농림축산식품부 발표 · 주민등록 전입신고 기준이며 이동 사유를 나누지 않은 전체 인원임</p>'
    body += pb + p(5) + '<div class="memo">토지정보과 자료를 담당자가 붙이는 칸입니다.</div>' + ''.join(f'<p class="note" style="{"border-top:0;padding-top:0;margin-top:2px" if i else ""}">{t}</p>' for i, t in enumerate(notes(X)))
    pages = {i: 2 for i in range(1, 6)}; foot = f'{Y} 경북 부동산 통합본 · {P}{" (" + tag + ")" if tag else ""}'
    from pypdf import PdfReader
    for _ in range(3):
        bd = body
        for i, v in pages.items(): bd = bd.replace('{{P%d}}' % i, str(v))
        fl = render(bd, path, foot); txt = [q.extract_text() or '' for q in PdfReader(path).pages]
        found = {i: next((j + 1 for j, t in enumerate(txt) if j and TOC[i - 1][2] in t), 0) for i in range(1, 6)}
        if found == pages: break
        pages = found
    print('쪽수', len(txt), '· 목차', pages); return fl

def render(body, path, foot):
    hp = path[:-4] + '.html'; open(hp, 'w', encoding='utf-8').write(f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>경북 부동산 통합본</title><style>{CSS}</style></head><body>{body}<script>{B.EQJS}</script></body></html>')
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(**({'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {})); pg = b.new_page(); pg.goto('file://' + os.path.abspath(hp)); pg.emulate_media(media='print')
        fl = pg.evaluate(B.FILLJS)
        pg.pdf(path=path, format='A4', print_background=True, display_header_footer=True, header_template='<span></span>', outline=True, tagged=True,
               footer_template=f'<div style="width:100%;font-size:9pt;color:#5d6a66;padding:0 15mm;display:flex;justify-content:space-between;font-family:sans-serif"><span>{foot}</span><span class="pageNumber"></span></div>')
        b.close()
    if not os.environ.get('KEEP_HTML'): os.remove(hp)
    return fl

# ───────── 숫자 확인 엑셀 : 달별 원자료를 엑셀 수식으로 더해 통합본에 찍힌 숫자와 견줌 ─────────
def verify(X, path):
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill
    from openpyxl.worksheet.formula import ArrayFormula
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.utils import get_column_letter as CL
    ms, py = X['ms'], X['py']; T = tabs(X); wb = Workbook(); BD = Font(bold=True); HF = PatternFill('solid', fgColor='E3EEEA'); GF = PatternFill('solid', fgColor='EAF5EA'); RF = PatternFill('solid', fgColor='FBE3E3'); k = len(ms)
    dot = lambda m: f'{m[:4]}.{m[4:]}'
    def num(v):   # 통합본에 찍힌 글자 → 수
        v = str(v).replace(',', '').replace('%', '').replace('+', '').replace('p', '').replace('명', '')
        try: return float(v)
        except ValueError: return '-'
    def sheet(name, title, src, head, w=11):
        ws = wb.create_sheet(name); ws['A1'] = title; ws['A1'].font = Font(bold=True, size=13); ws['A2'] = src; ws['A2'].font = Font(color='555555'); ws.append([]); ws.append(head)
        for c in ws[4]: c.font = BD; c.fill = HF; c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        ws.freeze_panes = 'B5'; ws.column_dimensions['A'].width = 12
        for i in range(2, len(head) + 1): ws.column_dimensions[CL(i)].width = w
        return ws
    CK = []   # 일치 칸 목록 → 첫 시트에서 셈
    def ok(ws, *cols):
        for col in cols:
            r = f'{col}5:{col}{ws.max_row}'; CK.append(f"'{ws.title}'!{r}")
            ws.conditional_formatting.add(r, CellIsRule(operator='equal', formula=['"일치"'], fill=GF)); ws.conditional_formatting.add(r, CellIsRule(operator='equal', formula=['"확인"'], fill=RF))
    same = lambda a, b, d: f'=IF(OR({b}="",{b}="-"),"-",IF(ABS(ROUND({a},{d})-ROUND({b},{d}))<=10^-{d}*0.5+1E-9,"일치","확인"))'
    def bold(ws, r, n):
        if n in ('경북', '전국', '시군 합'):
            for c in ws[r]: c.font = BD
    def fmt(ws, f='#,##0'):
        for row in ws.iter_rows(min_row=5):
            for c in row[1:]:
                if c.number_format == 'General': c.number_format = f
    # 1~3. 거래량
    src = {'land_tx': '(월) 행정구역별 토지거래현황', 'pure_tx': '(월) 행정구역별 순수토지거래현황', 'house_tx': '(월) 행정구역별 주택매매거래현황'}
    tx = {r[0]: r for r in T['tx'][2]}; hs = {r[0]: r for r in T['house'][2]}
    for key, nm, u, rep in (('land_tx', '1 토지거래', '필지', lambda n: tx[n][1:4]), ('pure_tx', '2 순수토지', '필지', lambda n: tx[n][4:7]), ('house_tx', '3 주택매매', '호', lambda n: [hs[n][1], hs[n][2], hs[n][4]])):
        ws = sheet(nm, f'{nm[2:]} ({u})', f'자료 : 한국부동산원 R-ONE 「{src[key]}」 · 달별 값은 받은 그대로 · 누계와 증감률은 엑셀 수식', ['구분'] + [dot(m) for m in ms] + ['누계(계산)'] + [dot(m) for m in py] + ['전년 동기(계산)', '전년 동기比 %(계산)', '통합본 누계', '통합본 전년 동기', '통합본 比 %', '누계', '전년 동기', '比'])
        a, b = 2, 2 + k + 1; A, Z, C1, Y0, Y9, C2 = CL(a), CL(a + k - 1), CL(a + k), CL(b), CL(b + k - 1), CL(b + k); q = b + k + 1
        for n in ['전국', '경북'] + NM + ['시군 합']:
            r = ws.max_row + 1
            if n == '시군 합': row = [n] + [f'=SUM({CL(c)}7:{CL(c)}{r - 1})' for c in range(a, a + k)] + [f'=SUM({A}{r}:{Z}{r})'] + [f'=SUM({CL(c)}7:{CL(c)}{r - 1})' for c in range(b, b + k)] + [f'=SUM({Y0}{r}:{Y9}{r})', f'=({C1}{r}-{C2}{r})/{C2}{r}*100'] + [num(x) for x in rep('경북')]
            else: v = X[key][n]; row = [n] + v['s'] + [f'=SUM({A}{r}:{Z}{r})'] + v['p'] + [f'=SUM({Y0}{r}:{Y9}{r})', f'=({C1}{r}-{C2}{r})/{C2}{r}*100'] + [num(x) for x in rep(n)]
            ws.append(row + [same(f'{C1}{r}', f'{CL(q + 1)}{r}', 0), same(f'{C2}{r}', f'{CL(q + 2)}{r}', 0), same(f'{CL(q)}{r}', f'{CL(q + 3)}{r}', 1)]); ws.cell(r, q).number_format = '0.0'; ws.cell(r, q + 3).number_format = '0.0'; bold(ws, r, n)
        fmt(ws); ok(ws, CL(q + 4), CL(q + 5), CL(q + 6))
    # 4. 가격지수
    b0, b1, a1 = prev(ms[0]), prev(prev(ms[0]), 12), prev(ms[-1], 12); ix = {r[0]: r for r in T['idx'][2]}
    ws = sheet('4 아파트가격지수', '아파트 가격지수', '자료 : 한국부동산원 R-ONE 「(월) 매매가격지수_아파트」 「(월) 전세가격지수_아파트」 · 지수는 받은 그대로 · 변동률은 엑셀 수식',
               ['구분', '나눔', dot(b1), dot(a1), dot(b0)] + [dot(m) for m in ms] + ['누계 %(계산)', '전년 동기 누계 %(계산)', '전년동월比 %(계산)', '통합본 누계', '통합본 전년 동기', '통합본 전년동월比', '누계', '전년 동기', '전년동월比']); e = 5 + k; IR = {}
    for j, (key, lab) in enumerate((('apt_idx', '매매'), ('apt_jidx', '전세'))):
        V = load(key, '지수')
        for n in ['전국', '경북'] + NM:
            if n not in ix: continue
            r = ws.max_row + 1; IR[(lab, n)] = r; E = CL(e); rp = [num(x) for x in ix[n][1 + 3 * j:4 + 3 * j]]
            ws.append([n, lab, V[n].get(b1), V[n].get(a1), V[n].get(b0)] + [V[n].get(m) for m in ms] + [f'=({E}{r}-E{r})/E{r}*100', f'=IF(C{r}="","-",(D{r}-C{r})/C{r}*100)', f'=({E}{r}-D{r})/D{r}*100'] + rp + [same(f'{CL(e + 1 + i)}{r}', f'{CL(e + 4 + i)}{r}', 2) for i in range(3)]); bold(ws, r, n)
            for c in range(e + 1, e + 7): ws.cell(r, c).number_format = '0.00'
    fmt(ws, '0.00'); ok(ws, CL(e + 7), CL(e + 8), CL(e + 9))
    # 5~7. 나눠 보기
    ws = sheet('5 나눠보기_원자료', '토지 거래 나눠 보기 원자료 (필지수)', '자료 : 한국부동산원 R-ONE · 달별 값은 받은 그대로', ['표', '지역', '나눔'] + [dot(m) for m in ms] + ['누계(계산)'])
    for key, s_ in X['split'].items():
        for n in ['전국', '경북'] + NM:
            for c in [s_['tot']] + [c for c, _ in s_['cats']]: r = ws.max_row + 1; ws.append([s_['lab'], n, c] + [s_['raw'][n].get(c, {}).get(m) for m in ms] + [f'=SUM(D{r}:{CL(3 + k)}{r})'])
    N = ws.max_row; fmt(ws); ws.column_dimensions['A'].width = 15; ws.column_dimensions['C'].width = 18; ws.auto_filter.ref = f'A4:{CL(4 + k)}{N}'; g = lambda c: f"'5 나눠보기_원자료'!${c}$5:${c}${N}"
    sf = lambda lab, r, *cs: '(' + '+'.join(f'SUMIFS({g(CL(4 + k))},{g("A")},"{lab}",{g("B")},$A{r},{g("C")},"{c}")' for c in cs) + ')'
    for nm, title, rows, cols, tot in (('6 나눠보기_집계', '거주지·지목 비중 (%)', T['split'][2], [('같은 시군', '매입자 거주지', ['관할시군구내']), ('도내 다른 시군', '매입자 거주지', ['관할시도내']), ('서울', '매입자 거주지', ['관할시도외_서울']), ('그 밖의 시도', '매입자 거주지', ['관할시도외_기타']), ('대지', '지목', ['대지']), ('전·답', '지목', ['전', '답']), ('임야', '지목', ['임야'])], {'매입자 거주지': '합계', '지목': '지목별합계'}),
                                       ('7 연령대_집계', '토지 매매 매입자 연령대 비중 (%)', T['age'][2], [(l, '매입자 연령대', [c]) for c, l in X['split']['buyer_age']['cats']], {'매입자 연령대': '합계'})):
        ws = sheet(nm, title, '「5 나눠보기_원자료」 누계를 SUMIFS 로 더해 비중을 다시 계산', ['구분', '필지(계산)'] + [c[0] for c in cols] + ['통합본 필지'] + ['통합본 ' + c[0] for c in cols] + ['필지'] + [c[0] for c in cols]); w = len(cols); t0 = list(tot)[0]
        for row in rows:
            r = ws.max_row + 1; ws.append([row[0], '=' + sf(t0, r, tot[t0])] + [f'={sf(lb, r, *cs)}/{sf(lb, r, tot[lb])}*100' for _, lb, cs in cols] + [num(x) for x in row[1:]] + [same(f'B{r}', f'{CL(3 + w)}{r}', 0)] + [same(f'{CL(3 + i)}{r}', f'{CL(4 + w + i)}{r}', 1) for i in range(w)]); bold(ws, r, row[0]); ws.cell(r, 2).number_format = ws.cell(r, 3 + w).number_format = '#,##0'
        fmt(ws, '0.0'); ok(ws, *[CL(4 + 2 * w + i) for i in range(w + 1)])
    # 8. 인구 이동
    V = {}
    for r in json.load(open(D('brief', 'move.json'), encoding='utf-8'))['rows']:
        if r['v'] not in (None, ''): V.setdefault('경북' if r['c1'] == '경상북도' else r['c1'], {}).setdefault(r['i'], {})[r['m']] = float(r['v'])
    ws = sheet('8 인구이동', '인구 이동 (명)', '자료 : 국가데이터처 국내인구이동통계 (KOSIS DT_1B26001) · 성별·연령 계 · 달별 값은 받은 그대로', ['구분'] + [f'전입 {dot(m)}' for m in ms] + ['전입 누계'] + [f'전출 {dot(m)}' for m in ms] + ['전출 누계', '순이동(계산)'] + [f'순이동 {dot(m)}' for m in py] + ['전년 동기(계산)', '통합본 전입', '통합본 전출', '통합본 순이동', '통합본 전년 동기', '전입', '전출', '순이동', '전년 동기'])
    i1, o0, o1, nt, p0, p1, z = k + 2, k + 3, 2 * k + 3, 2 * k + 4, 2 * k + 5, 3 * k + 5, 3 * k + 6
    for row in T['move'][2]:
        n = row[0]; r = ws.max_row + 1
        ws.append([n] + [V[n]['총전입'][m] for m in ms] + [f'=SUM(B{r}:{CL(k + 1)}{r})'] + [V[n]['총전출'][m] for m in ms] + [f'=SUM({CL(o0)}{r}:{CL(o1 - 1)}{r})', f'={CL(i1)}{r}-{CL(o1)}{r}'] + [V[n]['순이동'][m] for m in py] + [f'=SUM({CL(p0)}{r}:{CL(p1 - 1)}{r})'] + [num(x) for x in row[1:]] + [same(f'{CL(c)}{r}', f'{CL(z + i)}{r}', 0) for i, c in enumerate((i1, o1, nt, p1))]); bold(ws, r, n)
    fmt(ws); ok(ws, *[CL(z + 4 + i) for i in range(4)])
    # 9~10. 아파트 매매 실거래
    ws = sheet('9 매매_원자료', '아파트 매매 실거래 원자료', f'자료 : 국토교통부 아파트 매매 실거래 공개 자료 · {dot(ms[0])}~{dot(ms[-1])} 와 전년 같은 달 · 해제 거래 제외 · {X["txd"]} 신고분까지', ['시군', '읍면동', '단지', '계약일', '계약월', '구분', '전용㎡', '층', '금액(만원)', '3.3㎡당(만원)'])
    sm, sp = set(ms), set(py); r = 4
    for n in NM:
        for x in sorted(X['raw_apt'][n], key=lambda x: x['d']):
            y = '올해' if x['d'][:6] in sm else '작년' if x['d'][:6] in sp else None
            if y: r += 1; ws.append([n, x.get('umd', ''), x['n'], x['d'], x['d'][:6], y, float(x['a'] or 0), x.get('f', ''), x['p'], f'=IF(G{r}>0,I{r}/G{r}*3.3058,"")'])
    N9 = ws.max_row; ws.column_dimensions['C'].width = 26; ws.auto_filter.ref = f'A4:J{N9}'; h = lambda c: f"'9 매매_원자료'!${c}$5:${c}${N9}"
    ws = sheet('10 매매_집계', '아파트 매매 신고 건수와 3.3㎡당 중위 가격', '「9 매매_원자료」를 COUNTIFS·MEDIAN 으로 다시 셈 · 중위 가격은 5건 이상일 때만', ['구분', '올해(계산)', '작년(계산)', '比 %(계산)', '중위 올해(계산)', '중위 작년(계산)', '통합본 올해', '통합본 작년', '통합본 比', '통합본 중위 올해', '통합본 중위 작년', '올해', '작년', '比', '중위 올해', '중위 작년'])
    for row in T['apt'][2]:
        r = ws.max_row + 1; n = row[0]; cd = '' if n == '경북' else f'{h("A")},$A{r},'; mk = '' if n == '경북' else f'*({h("A")}=$A{r})'
        ws.append([n, f'=COUNTIFS({cd}{h("F")},"올해")', f'=COUNTIFS({cd}{h("F")},"작년")', f'=IF(C{r}=0,"-",(B{r}-C{r})/C{r}*100)', None, None] + [num(x) for x in row[1:]] + [same(f'{CL(2 + i)}{r}', f'{CL(7 + i)}{r}', 1 if i == 2 else 0) for i in range(5)]); bold(ws, r, n)
        for c, y, q in (('E', '올해', 'B'), ('F', '작년', 'C')): ws[f'{c}{r}'] = ArrayFormula(f'{c}{r}', f'=IF({q}{r}>=5,MEDIAN(IF(({h("F")}="{y}"){mk},{h("J")})),"-")')
        ws[f'D{r}'].number_format = ws[f'I{r}'].number_format = '0.0'
    fmt(ws); ok(ws, 'L', 'M', 'N', 'O', 'P')
    # 11~12. 아파트 전월세
    hp = X['rent_prev']
    ws = sheet('11 전월세_원자료', '아파트 전월세 실거래 원자료', f'자료 : 국토교통부 아파트 전월세 실거래 공개 자료 · 월세 0 = 전세 · {X["txd"]} 신고분까지', ['시군', '단지', '계약일', '계약월', '전용㎡', '층', '보증금(만원)', '월세(만원)', '구분', '전세 3.3㎡당(만원)', '해']); r = 4
    for n in NM:
        for nm, x in sorted(X['raw_rent'][n], key=lambda x: x[1][0]): r += 1; ws.append([n, nm, x[0], x[0][:6], float(x[1] or 0), x[2], x[3], x[4], {1: '신규', 2: '갱신'}.get(x[5], ''), f'=IF(AND(H{r}=0,E{r}>0),G{r}/E{r}*3.3058,"")', '올해' if x[0][:6] in sm else '작년'])
    N11 = ws.max_row; ws.column_dimensions['B'].width = 26; ws.auto_filter.ref = f'A4:K{N11}'; h2 = lambda c: f"'11 전월세_원자료'!${c}$5:${c}${N11}"
    nm_ = ['계약'] + (['작년 계약', '比 %'] if hp else []) + ['전세', '월세', '전세 비중 %', '3.3㎡당 전세']; w = len(nm_)
    ws = sheet('12 전월세_집계', '아파트 전월세 집계', '「11 전월세_원자료」를 COUNTIFS·MEDIAN 으로 다시 셈 · 3.3㎡당 전세는 전세 5건 이상일 때만', ['구분'] + [x + '(계산)' for x in nm_] + ['통합본 ' + x for x in nm_] + nm_)
    for row in T['rent'][2]:
        r = ws.max_row + 1; n = row[0]; cd = '' if n == '경북' else f'{h2("A")},$A{r},'; mk = '' if n == '경북' else f'*({h2("A")}=$A{r})'; o = 2 if hp else 0; cj = CL(3 + o)
        f = [f'=COUNTIFS({cd}{h2("K")},"올해")'] + ([f'=COUNTIFS({cd}{h2("K")},"작년")', f'=IF(C{r}=0,"-",(B{r}-C{r})/C{r}*100)'] if hp else []) + [f'=COUNTIFS({cd}{h2("K")},"올해",{h2("H")},0)', f'=B{r}-{cj}{r}', f'=IF(B{r}=0,"-",{cj}{r}/B{r}*100)', None]
        ws.append([n] + f + [num(x) for x in row[1:1 + w]] + [same(f'{CL(2 + i)}{r}', f'{CL(2 + w + i)}{r}', 1 if '%' in nm_[i] else 0) for i in range(w)]); bold(ws, r, n); e_ = CL(1 + w)
        ws[f'{e_}{r}'] = ArrayFormula(f'{e_}{r}', f'=IF({cj}{r}>=5,MEDIAN(IF(({h2("K")}="올해")*({h2("H")}=0){mk},{h2("J")})),"-")')
        for i in range(w):
            if '%' in nm_[i]: ws.cell(r, 2 + i).number_format = ws.cell(r, 2 + w + i).number_format = '0.0'
    fmt(ws); ok(ws, *[CL(2 + 2 * w + i) for i in range(w)])
    # 13. 한눈에 표 (2쪽) : 앞 시트를 끌어와 다시 셈
    import re as _re
    cells = [[_re.sub('<[^>]+>', '', c) for c in _re.findall(r'<td>(.*?)</td>', t)] for t in _re.findall(r'<tr class="[^"]*">(.*?)</tr>', monthly(X).split('<tbody>')[1])]
    hd = ['토지 거래', '순수토지', '주택 매매', '아파트 매매', '전월세', '전세 비중', '매매지수', '전세지수', '순이동']
    ws = sheet('13 한눈에', '「한눈에」 표 (2쪽)', '앞 시트의 값을 끌어와 달마다 다시 계산', ['구분'] + [x + '(계산)' for x in hd] + ['통합본 ' + x for x in hd] + hd); jm, jj = IR[('매매', '경북')], IR[('전세', '경북')]
    for i, m in enumerate(ms):
        r = ws.max_row + 1; c = CL(2 + i); I0, I1 = CL(5 + i), CL(6 + i); g4 = lambda rr: f"=('4 아파트가격지수'!{I1}{rr}-'4 아파트가격지수'!{I0}{rr})/'4 아파트가격지수'!{I0}{rr}*100"
        ws.append([cells[i][0]] + [f"='{t}'!{c}6" for t in ('1 토지거래', '2 순수토지', '3 주택매매')] + [f'=COUNTIFS({h("E")},"{m}")', f'=COUNTIFS({h2("D")},"{m}")', f'=IF(F{r}=0,"-",COUNTIFS({h2("D")},"{m}",{h2("H")},0)/F{r}*100)', g4(jm), g4(jj), f"='8 인구이동'!{CL(2 + i)}5-'8 인구이동'!{CL(o0 + i)}5"] + [num(x) for x in cells[i][1:]] + [same(f'{CL(2 + q)}{r}', f'{CL(11 + q)}{r}', {5: 1, 6: 2, 7: 2}.get(q, 0)) for q in range(9)])
        for q, f in ((7, '0.0'), (8, '0.00'), (9, '0.00'), (16, '0.0'), (17, '0.00'), (18, '0.00')): ws.cell(r, q).number_format = f
    fmt(ws); ok(ws, *[CL(20 + q) for q in range(9)])
    # 14. 기본소득 시범지역 인구 이동
    if os.environ.get('YEAR_PILOT') == '1':
        MS = rng(X['py'][0], ms[-1]); w = len(MS); q = 3 + w
        ws = sheet('14 기본소득_인구이동', '농어촌 기본소득 시범지역 인구 이동 (명)', '자료 : 국가데이터처 국내인구이동통계 (KOSIS DT_1B26001) · 달별 값은 받은 그대로 (도 밖과·도내 다른 시군과 순이동은 전입 − 전출) · 선정일은 농림축산식품부 발표', ['구분', '항목'] + [dot(m) for m in MS] + ['앞 5개월(계산)', '뒤 5개월(계산)', '증감(계산)', '통합본 앞', '통합본 뒤', '통합본 증감', '앞', '뒤', '증감'], 9)
        ws.column_dimensions['B'].width = 24; r = 4
        for o in pilot(X):
            r0 = r + 1; v = X['mv'][o['n']]; at = lambda m: CL(3 + MS.index(m))
            for i, (l, a_, b_, _) in enumerate(PROW):
                r += 1; val = [f'={CL(3 + j)}{r0 + {9: 1, 10: 2}[i]}-{CL(3 + j)}{r0 + {9: 5, 10: 6}[i]}' for j in range(w)] if b_ else [v[a_[0]][m] for m in MS]; rp = o['r'][i]
                ws.append([o['n'], l] + val + [f'=SUM({at(o["A"][0])}{r}:{at(o["A"][-1])}{r})', f'=SUM({at(o["Z"][0])}{r}:{at(o["Z"][-1])}{r})', f'={CL(q + 1)}{r}-{CL(q)}{r}', rp[1], rp[2], rp[2] - rp[1]] + [same(f'{CL(q + j)}{r}', f'{CL(q + 3 + j)}{r}', 0) for j in range(3)])
        fmt(ws); ok(ws, *[CL(q + 6 + j) for j in range(3)])
    # 읽는 법
    ws = wb['Sheet'] if 'Sheet' in wb.sheetnames else wb.active; ws.title = '읽는 법'; ws.column_dimensions['A'].width = 34; ws.column_dimensions['B'].width = 14; ws.column_dimensions['C'].width = 80
    tot = lambda w: '=' + '+'.join(f'COUNTIF({c},"{w}")' for c in CK)
    for row in [[f'경북 부동산 통합본 숫자 확인 ({span(ms)})'], [], ['맞는 칸 (일치)', tot('일치')], ['다시 볼 칸 (확인)', tot('확인')], [],
                ['달별 원자료는 받은 그대로 적었고, 누계·증감률·건수·중위값은 엑셀 수식으로 다시 계산합니다 (칸을 누르면 수식이 보입니다).'], ['「통합본」 칸은 PDF에 찍힌 값이고, 끝 칸들이 「일치」(초록) 또는 「확인」(빨강)입니다.'], [],
                ['부동산원과 견주는 법', None, '부동산통계정보시스템 R-ONE (www.reb.or.kr/r-one) → 통계표 이름은 시트마다 둘째 줄 → 지역 경북, 기간 선택'], ['실거래와 견주는 법', None, '국토교통부 실거래가 공개시스템 (rt.molit.go.kr) → 조건별 자료제공 → 아파트 → 경상북도, 계약일 기간 선택'], [None, None, f'신고 기한(계약 후 30일) 때문에 받는 날에 따라 건수가 조금 다를 수 있습니다 (통합본 기준 {X["txd"]} 신고분).']]: ws.append(row)
    ws['A1'].font = Font(bold=True, size=14); ws['A3'].font = ws['A4'].font = ws['A9'].font = ws['A10'].font = BD; ws['B3'].fill = GF; ws['B4'].fill = RF; ws['B3'].font = ws['B4'].font = Font(bold=True, size=13)
    from openpyxl.styles.fonts import DEFAULT_FONT
    wb.save(path)

def asof():   # 실거래 기준일 : 매매·전월세 중 먼저 받은 날
    ds = []
    f = os.path.join(B.APT_DIR, 'index.json')
    if os.path.exists(f): at = json.load(open(f, encoding='utf-8')).get('at', {}); ds += [min(at[c] for _, _, cs in SG for c in cs if c in at)]
    r = [json.load(open(f, encoding='utf-8')).get('updated', '') for _, _, cs in SG for c in cs for f in glob.glob(os.path.join(B.RENT_DIR, c, '*.json'))]
    if r: ds.append(max(r))
    return '. '.join(str(int(x)) if i else x for i, x in enumerate(min(ds).split('-'))) + '.' if ds else ''

# ───────── 온라인 통계 현황판 (누계판) : 월간호 화면(brief_dash.html)을 그대로 쓰고 전월 → 전년 동기, 한 달 → 누계로 ─────────
def ydash(X, path, tag):
    ms, py = X['ms'], X['py']; al = rng(py[0], ms[-1]); r_ = lambda v, d=1: None if v is None else rnd(v, d); NN = ['경북'] + NM
    def tx(key, item):
        V = load(key, item); f = lambda n: {'v': X[key][n]['t'], 'm': r_(X[key][n]['y']), 'y': None, 's': [V.get(n, {}).get(m) for m in al]}
        return {'경북': f('경북'), 'sg': {n: f(n) for n in NM}}
    raw = X['raw_apt']; allr = [r for v in raw.values() for r in v]; ap = X['apt']
    cnt = lambda rs: [sum(1 for r in rs if r['d'][:6] == m) for m in al]
    def med(m): x = [r['p'] / float(r['a']) * PY for r in allr if r['d'][:6] == m and float(r.get('a') or 0) > 0]; return r_(statistics.median(x), 0) if len(x) >= 5 else None
    rr, full = B.rent_rows(al); hy = X['rent_prev']; use = al if all(m in full for m in al) else ms; rent = X['rent']
    def rs(rows):
        o = []
        for m in use: q = [r for r in rows if r[0][:6] == m]; j = sum(1 for r in q if not r[4]); o.append({'n': len(q), 'j': j, 'w': len(q) - j, 'jr': r_(j / len(q) * 100) if q else None})
        return o
    rows = {n: [r for _, r in rr[n]] for n in NM}; ix = X['apt_idx']['경북']; mv = X['move']
    M = lambda n: {'in': mv[n]['in'], 'out': mv[n]['out'], 'net': mv[n]['net'], 'ext': mv[n]['ext'], 'pnet': mv[n]['pnet'], 's': [X['mv'][n]['순이동'].get(m) for m in al]}
    O = {'ym': ms[-1], 'lab': span(ms) + ' 누계', 'nc': len(ms), 'yms': al, 'sg': NM, 'tx': tx('land_tx', '필지수'), 'pure': tx('pure_tx', '필지수'), 'house': tx('house_tx', '동(호)수'),
         'idx': {'경북': {'c': r_(ix['c'], 2), 'pc': r_(ix['pc'], 2)}},
         'apt': {'yms': al, 'n': cnt(allr), 'med': [med(m) for m in al], 'now': {'n': ap['경북']['n'], 'med': r_(ap['경북']['med'], 0)}, 'prev': {'n': ap['경북']['pn']},
                 'sg': {n: {'n': ap[n]['n'], 'p': ap[n]['pn'], 'med': r_(ap[n]['med'], 0), 's': cnt(raw[n])} for n in NM},
                 'high': [[r['sg'], r.get('umd', ''), r['n'], round(float(r['a'])), r.get('f'), r['p']] for r in X['high'][:60]]},
         'rent': {'yms': use, 'hy': False, 's': rs([r for n in NM for r in rows[n]]), 'now': {k: r_(rent['경북'][k]) for k in ('n', 'j', 'w', 'jr')}, 'prev': {'n': rent['경북']['pn']},
                  'sg': {n: {'n': rent[n]['n'], 'p': rent[n]['pn'], 'jr': r_(rent[n]['jr']), 's': rs(rows[n])} for n in NM}},
         'move': {'yms': al, '경북': M('경북'), 'sg': {n: M(n) for n in NM}}}
    h = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'brief_dash.html'), encoding='utf-8').read()
    def S(a, b, n=1):   # 월간 화면이 바뀌어 못 찾으면 틀린 채로 나가지 않게 멈춤
        nonlocal h
        assert h.count(a) == n, (h.count(a), a[:70]); h = h.replace(a, b)
    yr = YR(ms)[:-1]; two = f"{YR(al)} 연한색 · {YR(ms)} 진한색"
    S("function ymk(m){return ", "function ymk(m){if(m===D.ym)return D.lab;return ")
    for k in ('tx', 'pu', 'ho'): S("chg(%s.m)+' · 전년 동월 대비 '+chg(%s.y)" % (k, k), "chg(%s.m)" % k)
    h = h.replace('전월 대비', '전년 동기 대비'); S("'전월 '+(mv.pnet", "'전년 동기 '+(mv.pnet")
    S("""h+=k('아파트 매매가격지수 (경북)',ix.v.toFixed(2),'','전년 동기 대비 '+chg(ix.m,'%',2)+' · 올해 '+chg(ix.c,'%',2));""", """h+=k('아파트 매매가격지수 누계 (경북)',chg(ix.c,' ',2),'%','작년 12월 대비 · 전년 동기 '+chg(ix.pc,'%',2));""")
    S("i===n-1&&!x.flat?", "(i>=n-D.nc)&&!x.flat?"); S("x.cf(v,i===n-1)", "x.cf(v,i>=n-D.nc)")
    for u in ('필지', '호', '명'): h = h.replace(f"'24개월 · {u}'", f"'{u} · {two}'")
    S("'24개월 · 건':'24개월 · 만 원'", f"'건 · {two}':'월별 · 만 원'"); assert '24개월' not in h
    S("'이달의 경북 부동산'", f"'{yr} 경북 부동산'"); S("$('iho').textContent=ho(D.ym)", "$('iho').textContent=%s" % json.dumps('통합본' + (f' {tag}' if tag else ''), ensure_ascii=False))
    S("이 시군은 상위 5건에 없어요", "이 시군은 상위 60건에 없어요"); S("<title>경북 부동산 통계</title>", f"<title>{yr} 경북 부동산 통합본</title>")
    S("실거래는 신고 기한(30일) 때문에 최근 달이 늘어날 수 있음", f"실거래는 {X['txd']}까지 신고된 자료"); assert '전년 동월 대비' not in h.replace("(D.rent.hy?' · 전년 동월 대비 '", '')
    mp = open(D('brief', 'sgg_map.json'), encoding='utf-8').read()
    open(path, 'w', encoding='utf-8').write(h.replace('%DATA%', json.dumps(O, ensure_ascii=False, separators=(',', ':'))).replace('%MAP%', mp))

def main():
    a, b = sys.argv[1], sys.argv[2]; tag = sys.argv[3] if len(sys.argv) > 3 else ''
    X = data(a, b); X['txd'] = asof(); d = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))); X['made'] = f'{d.year}. {d.month}. {d.day}.'
    if X['miss']: print('빠진 값 :', len(X['miss']), X['miss'][:10])
    od = D('brief', 'out', f'통합_{a}_{b}'); os.makedirs(od, exist_ok=True)
    G = draw(X, od); fl = pdf(X, G, os.path.join(od, f'경북부동산_통합본_{a}_{b}.pdf'), tag); print(fl) if os.environ.get('KEEP_HTML') else None
    verify(X, os.path.join(od, f'경북부동산_통합본_숫자확인_{a}_{b}.xlsx'))
    ydash(X, os.path.join(od, f'경북부동산_통합본_통계현황판_{a}_{b}.html'), tag)
    print('만들었어요 :', od)

def show():
    X = data(sys.argv[1], sys.argv[2]); print('빠진 값', len(X['miss']), X['miss'][:12])
    for k in ('land_tx', 'pure_tx', 'house_tx'):
        print('##', k)
        for n in ['전국', '경북'] + NM: v = X[k][n]; print(f"  {n:5s} {v['t']:>10,.0f} (작년 {v['q']:>10,.0f}) {sgn(v['y'])}", [int(z) for z in v['s']] if n in ('경북', '전국') else '')
        print('   시군 합 = 경북?', sum(X[k][n]['t'] for n in NM), X[k]['경북']['t'], '| 작년', sum(X[k][n]['q'] for n in NM), X[k]['경북']['q'])
    for k in ('apt_idx', 'apt_jidx'): print('##', k, {n: (round(v['c'], 2), round(v['y'], 2), None if v['pc'] is None else round(v['pc'], 2)) for n, v in X[k].items()})
    for k, s in X['split'].items(): t = s['v']['경북'][s['tot']]; print('##', k, int(t), {l: f"{s['v']['경북'][c] / t * 100:.1f}" for c, l in s['cats']}, '시군 합', int(sum(s['v'][n][s['tot']] for n in NM)))
    print('## 이동', {k: v for k, v in X['move']['경북'].items()}); print({n: (int(X['move'][n]['net']), int(X['move'][n]['pnet'])) for n in NM})
    print('## 아파트', X['apt']['경북']); print({n: (X['apt'][n]['n'], X['apt'][n]['pn'], round(X['apt'][n]['med'] or 0), round(X['apt'][n]['pmed'] or 0)) for n in NM})
    print(X['busy'][:15]); print([(r['sg'], r['n'], r['a'], r['p'], r['d']) for r in X['high'][:10]])
    print('## 전월세', X['rent']['경북']); print({n: (X['rent'][n]['n'], X['rent'][n]['j'], X['rent'][n]['w']) for n in NM})

if __name__ == '__main__': show() if os.environ.get('SHOW') else main()
