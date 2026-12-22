# -*- coding: utf-8 -*-
# 이달의 경북 부동산 카드뉴스 (1080×1080 PNG 8장 + PDF 한 묶음)
#   python scripts/brief_card.py 202610
#   숫자는 brief_build.py 와 같은 함수로 계산 (보고서와 같은 값)
#   디자인 : 지적도 필지선 무늬 바탕 + 큰 숫자 · 빨강 증가 / 파랑 감소 (보고서와 같은 색 약속)
import os, sys, base64, random, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brief_build as b

G, RD, BL, INK, SUB = '#0f4d3c', '#d23b2a', '#2360b5', '#1b2420', '#66736e'
SITE = 'https://ssemtke25-png.github.io/survey-guide/'


def parcels(seed):   # 필지선 무늬 (흐린 선)
    rnd = random.Random(seed); n = 9; s = 1080 / n
    P = [[(i * s + (rnd.uniform(-38, 38) if 0 < i < n else 0), j * s + (rnd.uniform(-38, 38) if 0 < j < n else 0)) for j in range(n + 1)] for i in range(n + 1)]
    L = []
    for i in range(n + 1):
        for j in range(n + 1):
            if i < n: L.append((P[i][j], P[i + 1][j]))
            if j < n: L.append((P[i][j], P[i][j + 1]))
    for _ in range(14):   # 필지를 한 번 더 나누는 선
        i, j = rnd.randrange(n), rnd.randrange(n)
        a, c = P[i][j], P[i + 1][j + 1]
        m1 = ((a[0] + P[i + 1][j][0]) / 2, (a[1] + P[i + 1][j][1]) / 2); m2 = ((P[i][j + 1][0] + c[0]) / 2, (P[i][j + 1][1] + c[1]) / 2)
        L.append((m1, m2))
    return ''.join(f'<line x1="{p[0]:.0f}" y1="{p[1]:.0f}" x2="{q[0]:.0f}" y2="{q[1]:.0f}"/>' for p, q in L)


def chip(lab, v, d=1, unit='%'):
    if v is None: return ''
    c = RD if v > 0 else BL if v < 0 else SUB
    ar = '▲' if v > 0 else '▼' if v < 0 else '─'
    return f'<span class="chip"><i>{lab}</i><b style="color:{c}">{ar} {abs(v):,.{d}f}{unit}</b></span>'


def bars(s, ms, unit, w=960, h=250):   # 13개월 막대 (마지막 달 진하게)
    v = [x or 0 for x in s]; mx = max(v) or 1; n = len(v); bw = w / n
    out = []
    for i, x in enumerate(v):
        bh = x / mx * (h - 64); last = i == n - 1
        out.append(f'<rect x="{i * bw + 7:.1f}" y="{h - 30 - bh:.1f}" width="{bw - 14:.1f}" height="{bh:.1f}" rx="3" fill="{G if last else "#b9cdc5"}"/>')
        if last or i == 0: out.append(f'<text x="{i * bw + bw / 2:.1f}" y="{h - 36 - bh:.1f}" text-anchor="middle" font-size="22" font-weight="700" fill="{G if last else SUB}">{x:,.0f}</text>')
        if i % 3 == 0 or last: out.append(f'<text x="{i * bw + bw / 2:.1f}" y="{h - 4}" text-anchor="middle" font-size="20" fill="{SUB}">{ms[i][2:4]}.{ms[i][4:]}</text>')
    return f'<svg class="bars" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{"".join(out)}</svg><p class="cap">최근 {n}개월 · 단위 {unit}</p>'


def img64(p): return 'data:image/png;base64,' + base64.b64encode(open(p, 'rb').read()).decode()


CSS = f"""
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:'Noto Sans CJK KR',sans-serif;color:{INK};background:#fff}}
.card{{width:1080px;height:1080px;position:relative;overflow:hidden;background:#fbfcfb;page-break-after:always}}
.bg{{position:absolute;inset:0;stroke:{G};stroke-opacity:.07;stroke-width:2;fill:none}}
.top{{position:absolute;left:60px;right:60px;top:52px;display:flex;justify-content:space-between;font-size:24px;color:{SUB};font-weight:500}}
.top b{{color:{G};font-weight:900;letter-spacing:-.5px}}
.kick{{position:absolute;left:60px;top:150px;font-size:34px;font-weight:700;color:{G}}}
.kick::before{{content:'';display:inline-block;width:18px;height:18px;border:4px solid {G};transform:rotate(45deg);margin-right:16px;vertical-align:4px}}
.big{{position:absolute;left:56px;top:205px;font-size:168px;font-weight:900;letter-spacing:-6px;line-height:1;color:{INK}}}
.big small{{font-size:56px;font-weight:700;letter-spacing:-1px;margin-left:10px;color:{SUB}}}
.chips{{position:absolute;left:60px;top:410px;display:flex;gap:44px}}
.chip{{display:flex;flex-direction:column;gap:4px}}
.chip i{{font-style:normal;font-size:24px;color:{SUB}}}
.chip b{{font-size:44px;font-weight:900}}
.line{{position:absolute;left:60px;right:60px;top:540px;font-size:30px;line-height:1.55;color:#33403b}}
.line em{{font-style:normal;font-weight:700;color:{INK}}}
.bars{{position:absolute;left:60px;bottom:120px}}
.cap{{position:absolute;right:60px;bottom:90px;font-size:20px;color:{SUB}}}
.foot{{position:absolute;left:60px;right:60px;bottom:40px;display:flex;justify-content:space-between;font-size:20px;color:{SUB};border-top:2px solid #dfe6e2;padding-top:14px}}
"""


def card(no, tot, body, ym, src='자료 : 한국부동산원', seed=0):
    return (f'<section class="card"><svg class="bg" viewBox="0 0 1080 1080">{parcels(seed or no)}</svg>'
            f'<div class="top"><span><b>이달의 경북 부동산</b> · {ym[:4]}년 {int(ym[4:])}월</span><span>{no:02d} / {tot:02d}</span></div>'
            f'{body}<div class="foot"><span>{src}</span><span>경상북도 토지정보과</span></div></section>')


def make(ym, od):
    R = b.rone(ym); W = b.rent(ym); S = b.split(ym); MV = b.move(ym)
    ms = R['yms'][-13:]; od_ = os.path.join(b.D('brief', 'out'), ym)
    C = []; N = 8
    # 1 표지
    toc = ['토지 거래', '주택 매매', '아파트 가격', '아파트 전월세', '매입자 거주지', '인구 이동']
    mp = os.path.join(od_, '지도_표지.png')
    C.append(card(1, N, f"""
<div style="position:absolute;left:60px;top:170px;font-size:40px;font-weight:700;color:{G}">{ym[:4]}년 {int(ym[4:])}월 통계</div>
<div style="position:absolute;left:54px;top:230px;font-size:118px;font-weight:900;line-height:1.08;letter-spacing:-5px">이달의<br>경북 부동산</div>
<ol style="position:absolute;left:62px;top:540px;list-style:none;font-size:30px;line-height:1.75;color:#33403b">
{''.join(f'<li><b style="color:{G};font-weight:900;margin-right:16px">{i + 2:02d}</b>{t}</li>' for i, t in enumerate(toc))}</ol>
{f'<img src="{img64(mp)}" style="position:absolute;right:50px;top:440px;width:500px">' if os.path.exists(mp) else ''}
<p style="position:absolute;right:60px;top:925px;font-size:20px;color:{SUB}">시군별 토지 거래량 전월 대비 · 빨강 증가 · 파랑 감소</p>""", ym, '자료 : 한국부동산원 · 국토교통부 · 국가데이터처'))
    # 2 토지 거래
    x, p = R['land_tx']['경북'], R['pure_tx']['경북']
    C.append(card(2, N, f"""<div class="kick">토지 거래</div>
<div class="big">{x['v']:,.0f}<small>필지</small></div>
<div class="chips">{chip('전월 대비', x['m'])}{chip('전년 같은 달 대비', x['y'])}</div>
<p class="line">건축물 없는 <em>순수토지</em> 거래는 <em>{p['v']:,.0f}필지</em>로<br>전월 대비 {b.sgn(p['m'], 1)}, 전년 같은 달 대비 {b.sgn(p['y'], 1)}</p>
{bars(x['s'][-13:], ms, '필지')}""", ym))
    # 3 주택 매매
    x = R['house_tx']['경북']
    C.append(card(3, N, f"""<div class="kick">주택 매매</div>
<div class="big">{x['v']:,.0f}<small>호</small></div>
<div class="chips">{chip('전월 대비', x['m'])}{chip('전년 같은 달 대비', x['y'])}</div>
<p class="line">아파트 · 단독 · 연립 · 다세대 등<br><em>모든 주택</em>의 매매 거래</p>
{bars(x['s'][-13:], ms, '호')}""", ym))
    # 4 아파트 가격
    def row(lab, k):
        g, n = R[k]['경북'], R[k]['전국']
        def bar(v, c):
            w = min(abs(v) / 4.5 * 420, 420)
            return f'<div style="display:flex;align-items:center;gap:18px;height:56px"><div style="width:{w:.0f}px;height:34px;background:{c};border-radius:3px"></div><b style="font-size:38px;font-weight:900;color:{c}">{b.sgn(v, 2)}</b></div>'
        cg = lambda v: RD if v > 0 else BL if v < 0 else SUB
        return f"""<div style="margin-bottom:70px"><p style="font-size:34px;font-weight:700;margin-bottom:14px">{lab}</p>
<div style="display:grid;grid-template-columns:150px 1fr;row-gap:8px;font-size:28px;color:{SUB};align-items:center">
<span>경북 전월</span>{bar(g['m'], cg(g['m']))}<span>경북 올해</span>{bar(g['c'], cg(g['c']))}<span>전국 올해</span>{bar(n['c'], '#9aa6a1')}</div></div>"""
    C.append(card(4, N, f"""<div class="kick">아파트 가격지수</div>
<div style="position:absolute;left:60px;top:230px;right:60px">{row('매매가격', 'apt_idx')}{row('전세가격', 'apt_jidx')}</div>
<p style="position:absolute;left:60px;bottom:112px;font-size:22px;color:{SUB}">경북은 부동산원 공표 11개 시군 · 올해 = 작년 12월 대비 누계 변동률</p>""", ym, '자료 : 한국부동산원 전국주택가격동향조사'))
    # 5 전월세
    a = W['all']; nw, pv = a['now'], a['prev']; mm = (nw['n'] - pv['n']) / pv['n'] * 100 if pv['n'] else None
    jw = nw['jr']
    C.append(card(5, N, f"""<div class="kick">아파트 전월세 계약</div>
<div class="big">{nw['n']:,.0f}<small>건</small></div>
<div class="chips">{chip('전월 대비', mm)}<span class="chip"><i>전세 비중</i><b style="color:{INK}">{jw:.1f}%</b></span></div>
<div style="position:absolute;left:60px;right:60px;top:530px">
<div style="display:flex;height:86px;border-radius:4px;overflow:hidden;font-size:32px;font-weight:700;color:#fff">
<div style="width:{jw:.1f}%;background:{G};display:flex;align-items:center;padding-left:26px">전세 {nw['j']:,}건</div>
<div style="flex:1;background:#7fa597;display:flex;align-items:center;justify-content:flex-end;padding-right:26px">월세 {nw['w']:,}건</div></div>
<p style="margin-top:22px;font-size:28px;color:#33403b">전월 {pv['n']:,}건(전세 {pv['j']:,} · 월세 {pv['w']:,})</p></div>
{bars([z['n'] for z in a['series']], W['yms'][-len(a['series']):], '건', h=200)}""", ym, '자료 : 국토교통부 아파트 전월세 실거래가 공개 자료'))
    # 6 누가 샀나 (매입자 거주지)
    bh = S['buyer_home']; v = bh['v'].get('경북') or {}; tot = v.get(bh['tot']) or 1
    cols = [G, '#5f9886', '#d9a441', '#9aa6a1']; seg = []; leg = []
    for (k, lab), c in zip(bh['cats'], cols):
        sh = (v.get(k) or 0) / tot * 100
        seg.append(f'<div style="width:{sh:.2f}%;background:{c}"></div>')
        leg.append(f'<div style="display:flex;align-items:baseline;gap:20px;font-size:34px;padding:14px 0;border-bottom:2px solid #e4ebe7"><span style="width:22px;height:22px;background:{c};border-radius:3px;align-self:center"></span><span style="flex:1">{lab}</span><b style="font-weight:900">{sh:.1f}%</b><span style="width:170px;text-align:right;color:{SUB};font-size:28px">{v.get(k) or 0:,.0f}필지</span></div>')
    C.append(card(6, N, f"""<div class="kick">토지 매입자 거주지</div>
<p style="position:absolute;left:60px;top:220px;font-size:36px;line-height:1.5">토지 거래 <b style="font-weight:900">{tot:,.0f}필지</b>를<br>매입자가 사는 곳별로 나누면</p>
<div style="position:absolute;left:60px;right:60px;top:380px;display:flex;height:70px;border-radius:4px;overflow:hidden">{''.join(seg)}</div>
<div style="position:absolute;left:60px;right:60px;top:500px">{''.join(leg)}</div>""", ym, '자료 : 한국부동산원 부동산거래현황(매입자 거주지별)'))
    # 7 인구 이동
    e = MV['경북']; sg = MV['sg']; mp = os.path.join(od_, '지도_순이동.png')
    pos = [n for n, _, _ in b.SG if n in sg and sg[n]['net'] > 0]
    C.append(card(7, N, f"""<div class="kick">인구 이동</div>
<div class="big" style="color:{RD if e['net'] > 0 else BL}">{e['net']:+,.0f}<small>명</small></div>
<p style="position:absolute;left:60px;top:390px;font-size:28px;color:{SUB}">순이동 = 전입 − 전출</p>
<div style="position:absolute;left:60px;top:460px;font-size:34px;line-height:1.9">
<div>전입 <b style="font-weight:900;margin-left:18px">{e['in']:,.0f}명</b></div><div>전출 <b style="font-weight:900;margin-left:18px">{e['out']:,.0f}명</b></div>
<div style="font-size:28px;color:#33403b;margin-top:22px;line-height:1.55;width:420px">순유입 시군 {len(pos)}곳<br>{' · '.join(n[:-1] for n in pos)}</div></div>
{f'<img src="{img64(mp)}" style="position:absolute;right:36px;top:330px;width:560px">' if os.path.exists(mp) else ''}
<p style="position:absolute;right:60px;top:850px;font-size:20px;color:{SUB}">시군별 순이동 · 빨강 순유입 · 파랑 순유출</p>""", ym, '자료 : 국가데이터처 국내인구이동통계 (주민등록 전입신고 기준)'))
    # 8 마무리
    import qrcode
    q = qrcode.QRCode(border=1, box_size=10); q.add_data(SITE); q.make(); bio = io.BytesIO(); q.make_image(fill_color=G, back_color='white').save(bio, 'PNG')
    C.append(card(8, N, f"""
<div style="position:absolute;left:60px;top:190px;font-size:72px;font-weight:900;line-height:1.25;letter-spacing:-3px">시군별 자세한 통계는<br><span style="color:{G}">내땅 보이소</span>에서</div>
<img src="data:image/png;base64,{base64.b64encode(bio.getvalue()).decode()}" style="position:absolute;left:60px;top:430px;width:300px">
<p style="position:absolute;left:400px;top:470px;font-size:30px;line-height:1.7;color:#33403b">22개 시군 직제순 표<br>지도 · 13개월 추이<br>PDF 소식지 내려받기</p>
<div style="position:absolute;left:60px;right:60px;top:790px;font-size:21px;line-height:1.65;color:{SUB}">
· 토지 거래는 매매 외 증여·교환 등 포함, 순수토지는 건축물 부속 토지 제외<br>
· 전월세 실거래는 신고 기한이 30일이라 늦게 신고된 건은 다음 호에 반영<br>
· 인구 이동은 주민등록 전입신고 기준으로 실제 이동과 다를 수 있음</div>""", ym, '자료 : 한국부동산원 · 국토교통부 · 국가데이터처'))
    html = f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>{CSS}@page{{size:1080px 1080px;margin:0}}</style></head><body>{"".join(C)}</body></html>'
    os.makedirs(od, exist_ok=True)
    hp = os.path.join(od, f'카드뉴스_{ym}.html'); open(hp, 'w', encoding='utf-8').write(html)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 1080, 'height': 1080})
        pg.goto('file://' + hp); pg.wait_for_timeout(400)
        for i, el in enumerate(pg.query_selector_all('section.card')):
            el.screenshot(path=os.path.join(od, f'카드뉴스_{ym}_{i + 1:02d}.png'))
        pg.pdf(path=os.path.join(od, f'카드뉴스_{ym}.pdf'), width='1080px', height='1080px', print_background=True)
        br.close()
    os.remove(hp)
    return od


if __name__ == '__main__':
    ym = sys.argv[1] if len(sys.argv) > 1 else '202610'
    print('만들었어요 :', make(ym, os.path.join(b.D('brief', 'out'), ym, '카드뉴스')))
