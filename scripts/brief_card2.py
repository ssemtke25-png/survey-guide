# -*- coding: utf-8 -*-
# 이달의 경북 부동산 카드뉴스 (이야기형 · 11장)
#   python scripts/brief_card2.py 202610
#   묶음(땅 · 집 · 사람)마다 3장 : ① 이달 현황 → ② 자세히 보기 → ③ 흐름과 알아둘 점
#   숫자는 brief_build.py 와 같은 함수로 계산 (보고서와 같은 값) · 사실만 적음
import os, sys, base64, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brief_build as b
from brief_card import parcels, img64, SITE

G, G2, RD, BL, INK, SUB, BG = '#0e4a3a', '#1f7a5f', '#d23b2a', '#2360b5', '#1b2420', '#5f6c67', '#eef3f0'
TABS = ['땅', '집', '사람']


def sg(v, d=1, u='%'): return b.sgn(v, d, u)
def cl(v): return RD if v > 0 else BL if v < 0 else SUB
def up(v, word=('늘었', '줄었', '같았')): return word[0] if v > 0 else word[1] if v < 0 else word[2]
def hl(t, c=None): return f'<b style="color:{c or G2}">{t}</b>'


# ── 그림 (직접 그린 단순 아이소메트릭) ──
def iso_land():
    P = []
    cols = ['#cfe3d8', '#b7d6c5', '#e2d6a8', '#a9cdb9', '#d8e8df', '#c3dccd']
    for k, (i, j) in enumerate([(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)]):
        x, y = 210 + (i - j) * 92, 70 + (i + j) * 53
        P.append(f'<path d="M{x} {y} l92 53 l-92 53 l-92 -53z" fill="{cols[k]}" stroke="#fff" stroke-width="4"/>')
    P.append(f'<path d="M210 282 l0 22 l-184 -106 l0 -22z" fill="#8fb5a2"/><path d="M210 282 l276 -159 l0 22 l-276 159z" fill="#6f9c86"/>')
    P.append(f'<line x1="302" y1="150" x2="302" y2="70" stroke="{G}" stroke-width="5"/><path d="M302 70 l52 16 l-52 16z" fill="{RD}"/>')
    P.append('<circle cx="118" cy="122" r="9" fill="#fff" stroke="#0e4a3a" stroke-width="4"/><circle cx="394" cy="176" r="9" fill="#fff" stroke="#0e4a3a" stroke-width="4"/>')
    return f'<svg viewBox="0 0 500 320" width="440">{"".join(P)}</svg>'


def iso_house():
    return f'''<svg viewBox="0 0 500 340" width="420">
<path d="M250 300 l190 -110 l-190 -110 l-190 110z" fill="#d8e8df"/>
<path d="M140 200 l0 -90 l90 52 l0 90z" fill="#f4f1e8"/><path d="M230 252 l0 -90 l120 -69 l0 90z" fill="#e3dccb"/>
<path d="M140 110 l90 52 l120 -69 l-90 -52z" fill="{G2}"/><path d="M128 113 l102 -62 l12 7 l-102 62z" fill="{G}"/>
<path d="M165 160 l0 -26 l22 13 l0 26z M195 177 l0 -26 l22 13 l0 26z" fill="#a9cfe0"/>
<path d="M260 205 l0 -30 l22 -13 l0 30z M300 182 l0 -30 l22 -13 l0 30z" fill="#a9cfe0"/>
<rect x="360" y="60" width="54" height="40" rx="6" fill="#fff" stroke="{G}" stroke-width="4"/><text x="387" y="88" text-anchor="middle" font-size="22" font-weight="900" fill="{G}">₩</text></svg>'''


def iso_people():
    def man(x, y, c): return f'<circle cx="{x}" cy="{y}" r="18" fill="{c}"/><path d="M{x - 26} {y + 70} q0 -46 26 -46 q26 0 26 46z" fill="{c}"/>'
    return f'''<svg viewBox="0 0 500 300" width="420"><path d="M250 280 l200 -100 l-200 -100 l-200 100z" fill="#d8e8df"/>
{man(170, 120, G2)}{man(330, 120, '#7fa597')}
<path d="M215 70 q35 -30 70 0" stroke="{RD}" stroke-width="7" fill="none"/><path d="M285 70 l-18 -6 l6 18z" fill="{RD}"/>
<path d="M285 210 q-35 30 -70 0" stroke="{BL}" stroke-width="7" fill="none"/><path d="M215 210 l18 6 l-6 -18z" fill="{BL}"/></svg>'''


def bars(s, ms, unit, w=960, h=260, signed=False):
    v = [x or 0 for x in s]; n = len(v); bw = w / n
    if signed:
        hi, lo = max(max(v), 0), min(min(v), 0); sc = (h - 90) / ((hi - lo) or 1); z = 40 + hi * sc
    else:
        mx = max(v) or 1; z = h - 30; sc = (h - 70) / mx
    o = [f'<line x1="0" y1="{z}" x2="{w}" y2="{z}" stroke="#b8c4bf" stroke-width="2"/>'] if signed else []
    for i, x in enumerate(v):
        last = i == n - 1; bh = abs(x) * sc; y = z - bh if x >= 0 else z
        c = (RD if x > 0 else BL) if signed else G
        o.append(f'<rect x="{i * bw + 5:.1f}" y="{y:.1f}" width="{bw - 10:.1f}" height="{bh:.1f}" rx="3" fill="{c}" fill-opacity="{1 if last else .35}"/>')
        if last: o.append(f'<text x="{w:.1f}" y="{(y - 10) if x >= 0 else min(y + bh + 28, h - 30):.1f}" text-anchor="end" font-size="24" font-weight="900" fill="{c}">{x:+,.0f}</text>' if signed else f'<text x="{i * bw + bw / 2:.1f}" y="{y - 10:.1f}" text-anchor="middle" font-size="24" font-weight="900" fill="{G}">{x:,.0f}</text>')
        if (n - 1 - i) % (6 if n > 15 else 3) == 0: o.append(f'<text x="{w if last else i * bw + bw / 2:.1f}" y="{h - 4}" text-anchor="{"end" if last else "middle"}" font-size="20" fill="{SUB}">{ms[i][2:4]}.{ms[i][4:]}</text>')
    return f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}">{"".join(o)}</svg><p class="cap">최근 {n}개월 · 단위 {unit}</p>'


CSS = f"""
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:'Noto Sans CJK KR',sans-serif;color:{INK}}}
.card{{width:1080px;height:1080px;position:relative;overflow:hidden;background:{BG};page-break-after:always}}
.head{{position:absolute;left:0;right:0;top:0;height:118px;background:{G}}}
.head svg{{position:absolute;inset:0;stroke:#fff;stroke-opacity:.09;stroke-width:2;fill:none}}
.tabs{{position:absolute;left:60px;top:58px;display:flex;gap:6px}}
.tabs span{{width:150px;height:60px;border-radius:14px 14px 0 0;background:rgba(255,255,255,.16);color:rgba(255,255,255,.75);font-size:26px;font-weight:700;display:flex;align-items:center;justify-content:center}}
.tabs span.on{{background:{BG};color:{G}}}
.issue{{position:absolute;right:60px;top:40px;color:#d9e8e1;font-size:22px}}
h2{{position:absolute;left:60px;right:60px;top:146px;font-size:48px;font-weight:900;letter-spacing:-1.5px;color:{G}}}
h2 small{{font-size:34px;color:{G2};margin-left:8px}}
.lead{{position:absolute;left:60px;right:60px;top:232px;padding:28px 34px;background:#fff;border-left:10px solid {G};font-size:36px;line-height:1.5;font-weight:500}}
.tag{{display:inline-block;padding:8px 28px;border-radius:30px;font-size:30px;font-weight:900;color:#fff;margin-bottom:16px}}
.txt{{font-size:31px;line-height:1.65;color:#2c3833}}
.cap{{text-align:right;font-size:20px;color:{SUB};margin-top:6px}}
.foot{{position:absolute;left:0;right:0;bottom:0;height:78px;background:#fff;display:flex;align-items:center;justify-content:space-between;padding:0 60px;font-size:20px;color:{SUB}}}
.foot b{{font-size:26px;color:{G};font-weight:900;display:flex;align-items:center;gap:12px}}
.foot b i{{width:26px;height:26px;border:5px solid {G};transform:rotate(45deg);display:inline-block}}
"""


def card(ym, tab, title, k, body, src):
    tabs = ''.join(f'<span class="{"on" if t == tab else ""}">{t}</span>' for t in TABS) if tab else ''
    t = f'<h2>{title}<small>({k}/3)</small></h2>' if k else ''
    return (f'<section class="card"><div class="head"><svg viewBox="0 0 1080 118">{parcels(7)}</svg><div class="tabs">{tabs}</div>'
            f'<div class="issue">이달의 경북 부동산 · {ym[:4]}. {int(ym[4:])}.</div></div>{t}{body}'
            f'<div class="foot"><b><i></i>경상북도 토지정보과</b><span>{src}</span></div></section>')


def make(ym, od):
    R = b.rone(ym); W = b.rent(ym); S = b.split(ym); MV = b.move(ym)
    M = f'{int(ym[4:])}월'; ms = R['yms'][-13:]; out = os.path.join(b.D('brief', 'out'), ym)
    REB, MOLIT, KD = '자료 : 한국부동산원', '자료 : 국토교통부 실거래가 공개 자료', '자료 : 국가데이터처 국내인구이동통계'
    C = []
    # ── 표지
    C.append(card(ym, None, '', 0, f"""
<div style="position:absolute;left:60px;top:190px;font-size:40px;font-weight:700;color:{G2}">{ym[:4]}년 {M} 통계</div>
<div style="position:absolute;left:56px;top:250px;font-size:120px;font-weight:900;line-height:1.08;letter-spacing:-5px;color:{G}">이달의<br>경북 부동산</div>
<div style="position:absolute;left:60px;top:545px;display:flex;gap:20px">
{''.join(f'<div style="width:190px;padding:20px 0;background:#fff;text-align:center;font-size:34px;font-weight:900;color:{G}">{t}<div style="font-size:22px;font-weight:500;color:{SUB};margin-top:6px">{d}</div></div>' for t, d in [('땅', '토지 거래'), ('집', '주택·아파트'), ('사람', '인구 이동')])}</div>
<div style="position:absolute;right:30px;bottom:120px">{iso_land()}</div>""", '자료 : 한국부동산원 · 국토교통부 · 국가데이터처'))
    # ── 땅
    x, p = R['land_tx']['경북'], R['pure_tx']['경북']
    C.append(card(ym, '땅', '토지 거래', 1, f"""
<div class="lead">{M} 경북 토지 거래는 {hl(f"{x['v']:,.0f}필지")}로<br>전월보다 {hl(f"{abs(x['m']):.1f}%", cl(x['m']))} {up(x['m'])}습니다.</div>
<div style="position:absolute;left:40px;top:440px;transform:scale(1.15);transform-origin:0 0">{iso_land()}</div>
<div style="position:absolute;left:600px;top:500px;font-size:34px;line-height:2;color:#2c3833">
<div>전월 <b>{x['p']:,.0f}필지</b></div><div>전년 같은 달 <b>{x['yago']:,.0f}필지</b></div>
<div style="font-size:44px;font-weight:900;color:{cl(x['y'])}">전년 대비 {sg(x['y'])}</div></div>""", REB))
    bh = S['buyer_home']; v = bh['v'].get('경북') or {}; tot = v.get(bh['tot']) or 1
    cols = [G, '#5f9886', '#d9a441', '#9aa6a1']
    seg = ''.join(f'<div style="width:{(v.get(k) or 0) / tot * 100:.2f}%;background:{c}"></div>' for (k, _), c in zip(bh['cats'], cols))
    leg = ''.join(f'<div style="display:flex;gap:18px;align-items:center;font-size:32px;padding:10px 0"><span style="width:22px;height:22px;background:{c}"></span><span style="flex:1">{lab}</span><b>{(v.get(k) or 0) / tot * 100:.1f}%</b></div>' for (k, lab), c in zip(bh['cats'], cols))
    C.append(card(ym, '땅', '토지 거래', 2, f"""
<div style="position:absolute;left:60px;right:60px;top:240px">
<span class="tag" style="background:{G2}">순수토지</span>
<p class="txt">건축물이 딸리지 않은 땅만 보면 {hl(f"{p['v']:,.0f}필지")}로<br>전월 대비 {hl(sg(p['m']), cl(p['m']))}, 전년 같은 달 대비 {hl(sg(p['y']), cl(p['y']))}입니다.</p>
<span class="tag" style="background:{G2};margin-top:44px">매입자 거주지</span>
<p class="txt" style="margin-bottom:18px">토지를 산 사람이 사는 곳별로 나누면</p>
<div style="display:flex;height:56px">{seg}</div><div style="margin-top:14px;width:700px">{leg}</div></div>""", '자료 : 한국부동산원 부동산거래현황'))
    C.append(card(ym, '땅', '토지 거래', 3, f"""
<div style="position:absolute;left:60px;top:240px"><span class="tag" style="background:{G2}">흐름</span></div>
<div style="position:absolute;left:60px;top:320px">{bars(x['s'][-13:], ms, '필지')}</div>
<div style="position:absolute;left:60px;right:60px;top:660px;background:#fff;padding:26px 34px">
<span class="tag" style="background:{G}">알아두세요</span>
<p class="txt" style="font-size:28px">토지 거래는 매매뿐 아니라 증여·교환 등도 포함합니다.<br>순수토지는 건축물에 딸린 토지를 뺀 거래입니다.</p></div>""", REB))
    # ── 집
    h = R['house_tx']['경북']
    C.append(card(ym, '집', '주택 매매', 1, f"""
<div class="lead">{M} 경북 주택 매매는 {hl(f"{h['v']:,.0f}호")}로<br>전월보다 {hl(f"{abs(h['m']):.1f}%", cl(h['m']))} {up(h['m'])}습니다.</div>
<div style="position:absolute;left:40px;top:440px;transform:scale(1.2);transform-origin:0 0">{iso_house()}</div>
<div style="position:absolute;left:600px;top:500px;font-size:34px;line-height:2;color:#2c3833">
<div>전월 <b>{h['p']:,.0f}호</b></div><div>전년 같은 달 <b>{h['yago']:,.0f}호</b></div>
<div style="font-size:44px;font-weight:900;color:{cl(h['y'])}">전년 대비 {sg(h['y'])}</div>
<div style="font-size:22px;color:{SUB};line-height:1.5;margin-top:10px">아파트·단독·연립·다세대 등<br>모든 주택</div></div>""", REB))
    def row(lab, k):
        g, n = R[k]['경북'], R[k]['전국']
        def bar(t, v, c): return f'<div style="display:flex;align-items:center;gap:18px;font-size:34px;height:70px"><span style="width:180px;color:{SUB}">{t}</span><div style="width:{min(abs(v) / 4.5 * 420, 420):.0f}px;height:40px;background:{c}"></div><b style="color:{c}">{sg(v, 2)}</b></div>'
        return f'<span class="tag" style="background:{G2}">{lab}</span>{bar("경북 전월", g["m"], cl(g["m"]))}{bar("경북 올해", g["c"], cl(g["c"]))}{bar("전국 올해", n["c"], "#9aa6a1")}<div style="height:50px"></div>'
    C.append(card(ym, '집', '아파트 가격지수', 2, f"""
<div style="position:absolute;left:60px;right:60px;top:240px">{row('매매가격지수', 'apt_idx')}{row('전세가격지수', 'apt_jidx')}
<p style="font-size:22px;color:{SUB}">경북은 부동산원 공표 11개 시군 · 올해 = 작년 12월 대비 누계 변동률</p></div>""", '자료 : 한국부동산원 전국주택가격동향조사'))
    a = W['all']; nw, pv = a['now'], a['prev']; mm = (nw['n'] - pv['n']) / pv['n'] * 100
    C.append(card(ym, '집', '아파트 전월세', 3, f"""
<div style="position:absolute;left:60px;right:60px;top:240px">
<span class="tag" style="background:{G2}">이달 계약</span>
<p class="txt">아파트 전월세 계약은 {hl(f"{nw['n']:,}건")}으로 전월 대비 {hl(sg(mm), cl(mm))}입니다.</p>
<div style="display:flex;height:70px;margin-top:22px;font-size:28px;font-weight:700;color:#fff">
<div style="width:{nw['jr']:.1f}%;background:{G};display:flex;align-items:center;padding-left:22px">전세 {nw['j']:,}건 ({nw['jr']:.1f}%)</div>
<div style="flex:1;background:#7fa597;display:flex;align-items:center;justify-content:flex-end;padding-right:22px">월세 {nw['w']:,}건</div></div></div>
<div style="position:absolute;left:60px;top:500px">{bars([z['n'] for z in a['series']], W['yms'][-len(a['series']):], '건', h=230)}</div>
<div style="position:absolute;left:60px;right:60px;top:790px;font-size:23px;color:{SUB}">신고 기한이 30일이라 늦게 신고된 계약은 다음 호에 반영됩니다.</div>""", '자료 : 국토교통부 아파트 전월세 실거래가 공개 자료'))
    # ── 사람
    e = MV['경북']; sgv = MV['sg']; pos = [n for n, _, _ in b.SG if n in sgv and sgv[n]['net'] > 0]
    C.append(card(ym, '사람', '인구 이동', 1, f"""
<div class="lead">{M} 경북은 전입 {hl(f"{e['in']:,.0f}명")}, 전출 {hl(f"{e['out']:,.0f}명")}으로<br>순이동은 {hl(f"{e['net']:+,.0f}명", cl(e['net']))}입니다.</div>
<div style="position:absolute;left:40px;top:450px;transform:scale(1.2);transform-origin:0 0">{iso_people()}</div>
<div style="position:absolute;left:600px;top:500px;font-size:34px;line-height:2;color:#2c3833">
<div>순이동 = 전입 − 전출</div><div>전월 순이동 <b>{e['pnet']:+,.0f}명</b></div>
<div>다른 시도와 순이동 <b>{e['ext']:+,.0f}명</b></div></div>""", KD))
    mp = os.path.join(out, '지도_순이동.png')
    C.append(card(ym, '사람', '인구 이동', 2, f"""
<div style="position:absolute;left:60px;top:240px;width:420px">
<span class="tag" style="background:{RD}">순유입 {len(pos)}곳</span>
<p class="txt" style="font-size:29px">{'<br>'.join(f'{n} {sgv[n]["net"]:+,.0f}명' for n in pos)}</p></div>
{f'<img src="{img64(mp)}" style="position:absolute;right:40px;top:250px;width:560px">' if os.path.exists(mp) else ''}
<p style="position:absolute;right:60px;top:760px;font-size:20px;color:{SUB}">시군별 순이동 · 빨강 순유입 · 파랑 순유출</p>""", KD))
    C.append(card(ym, '사람', '인구 이동', 3, f"""
<div style="position:absolute;left:60px;top:240px"><span class="tag" style="background:{G2}">경북 순이동 흐름</span></div>
<div style="position:absolute;left:60px;top:320px">{bars(e['s'], MV['yms'], '명', signed=True, h=300)}</div>
<div style="position:absolute;left:60px;right:60px;top:700px;background:#fff;padding:26px 34px">
<span class="tag" style="background:{G}">알아두세요</span>
<p class="txt" style="font-size:28px">인구 이동은 주민등록 전입신고 기준이라<br>실제 이동과 다를 수 있습니다.</p></div>""", KD))
    # ── 끝
    import qrcode
    q = qrcode.QRCode(border=1, box_size=10); q.add_data(SITE); q.make(); bio = io.BytesIO(); q.make_image(fill_color=G, back_color='white').save(bio, 'PNG')
    C.append(card(ym, None, '', 0, f"""
<div style="position:absolute;left:0;right:0;top:220px;text-align:center;font-size:66px;font-weight:900;line-height:1.3;letter-spacing:-2px;color:{G}">시군별 자세한 통계는<br><span style="color:{INK}">내땅 보이소</span>에서<br>확인하세요</div>
<div style="position:absolute;left:0;right:0;top:560px;height:300px;background:{G};display:flex;align-items:center;justify-content:center;gap:50px">
<img src="data:image/png;base64,{base64.b64encode(bio.getvalue()).decode()}" style="width:230px;background:#fff">
<div style="color:#fff;font-size:30px;line-height:1.7">22개 시군 직제순 표<br>지도 · 월별 추이<br>PDF 소식지 내려받기</div></div>""", '자료 : 한국부동산원 · 국토교통부 · 국가데이터처'))
    html = f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>{CSS}@page{{size:1080px 1080px;margin:0}}</style></head><body>{"".join(C)}</body></html>'
    os.makedirs(od, exist_ok=True); hp = os.path.join(od, '_card.html'); open(hp, 'w', encoding='utf-8').write(html)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 1080, 'height': 1080})
        pg.goto('file://' + hp); pg.wait_for_timeout(400)
        for i, el in enumerate(pg.query_selector_all('section.card')):
            el.screenshot(path=os.path.join(od, f'카드뉴스B_{ym}_{i + 1:02d}.png'))
        pg.pdf(path=os.path.join(od, f'카드뉴스B_{ym}.pdf'), width='1080px', height='1080px', print_background=True)
        br.close()
    os.remove(hp); return od


if __name__ == '__main__':
    ym = sys.argv[1] if len(sys.argv) > 1 else '202610'
    print('만들었어요 :', make(ym, os.path.join(b.D('brief', 'out'), ym, '카드뉴스B')))
