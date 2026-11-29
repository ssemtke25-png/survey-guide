# 추천 코스 구간마다 진짜 이동 시간 (카카오모빌리티 자동차 길찾기)
#   data/tour_courses.json 의 코스마다 legs = [[방법, 분, km], ...] 를 채움
#   매달 6일 : 관광공사 최신 자료로 코스 속 사진·설명을 맞추고, 없어진 곳은 빼고, 점심집이 없어지면 근처 다른 맛집으로
#   300m 안은 걸어서(분당 70m) · 이미 계산한 구간(같은 두 곳)은 다시 안 부름
#   키 : 깃허브 Secrets 의 KAKAO_REST_KEY (카카오 디벨로퍼스 REST API 키)
import os, re, glob, json, math, time, urllib.request, urllib.parse
ROOT = os.path.join(os.path.dirname(__file__), '..')
F = os.path.join(ROOT, 'data/tour_courses.json')
KEY = os.environ.get('KAKAO_REST_KEY', '')

def dist(a, b):
    return math.hypot((a[4] - b[4]) * 111000, (a[3] - b[3]) * 111000 * math.cos(math.radians(a[4])))

def drive(a, b):
    q = urllib.parse.urlencode({'origin': f'{a[3]},{a[4]}', 'destination': f'{b[3]},{b[4]}', 'priority': 'RECOMMEND'})
    req = urllib.request.Request('https://apis-navi.kakaomobility.com/v1/directions?' + q, headers={'Authorization': 'KakaoAK ' + KEY})
    for t in range(3):
        try:
            d = json.load(urllib.request.urlopen(req, timeout=20))
            r = d['routes'][0]
            if r.get('result_code') != 0: print('  길을 못 찾음', a[1], '→', b[1], r.get('result_msg')); return None
            s = r['summary']
            # 실제 도로 모양 : 60m 간격으로 솎아서 저장 (지도에 길 따라 선을 그림)
            pts, last = [], None
            for sec in r.get('sections', []):
                for rd in sec.get('roads', []):
                    v = rd.get('vertexes', [])
                    for i in range(0, len(v) - 1, 2):
                        p = [round(v[i], 5), round(v[i + 1], 5)]
                        if last is None or math.hypot((p[1] - last[1]) * 111000, (p[0] - last[0]) * 89000) >= 60: pts.append(p); last = p
            if pts and (v := r['sections'][-1]['roads'][-1]['vertexes']): pts.append([round(v[-2], 5), round(v[-1], 5)])
            return max(1, round(s['duration'] / 60)), round(s['distance'] / 1000, 1), pts
        except Exception as e:
            if '401' in str(e) or '403' in str(e): raise SystemExit('카카오 키가 맞지 않아요 : ' + str(e))
            print('  재시도', e); time.sleep(2)
    return None

NOCAFE = re.compile(r'카페|커피|베이커리|빵|디저트|제과|cafe|coffee|찻집|다방|티하우스|브런치', re.I)

def refresh(D):
    # 관광공사 최신 자료로 코스 속 곳들을 맞춤 : 사진·설명 갱신, 없어진 곳(폐업 등)은 빼고, 점심이 없어지면 근처 다른 맛집으로
    G = os.path.join(ROOT, 'data/tour/g')
    if not os.path.isdir(G): print('관광 자료가 없어서 최신 맞추기는 건너뜀'); return
    rows = [r for f in glob.glob(os.path.join(G, '*.json')) for r in json.load(open(f, encoding='utf-8'))]
    if len(rows) < 10000: print(f'관광 자료가 {len(rows)}곳뿐이라 (덜 모임) 최신 맞추기는 건너뜀'); return
    by = {r[0]: r for r in rows}; gone = []
    for c in D['c']:
        S = []
        for x in c['s']:
            r = by.get(x[0])
            if r: S.append([*r[:12], x[12]])
            elif not x[12]: gone.append(f"{c['sgg']} {c['t']} : {x[1]}")
        if not any(x[12] for x in S) and any(x[12] for x in c['s']):   # 점심집이 없어짐 → 가운데 곳 근처 다른 맛집
            places = [x for x in S if not x[12]]
            if places:
                mid = places[(len(places) - 1) // 2]
                eats = [r for r in rows if r[2] == '39' and c['sgg'] in r[6] and not NOCAFE.search(r[1]) and dist(mid, r) < 4000]
                if eats:
                    best = min(eats, key=lambda r: dist(mid, r) - (600 if r[5] else 0))
                    S.insert(S.index(mid) + 1, [*best[:12], 1]); print(f"  점심 바꿈 : {c['sgg']} {c['t']} → {best[1]}")
        c['s'] = S
    if gone: print('관광공사 자료에서 없어진 곳 (코스에서 뺌) :', gone)

def main():
    D = json.load(open(F, encoding='utf-8'))
    before = json.dumps(D, ensure_ascii=False, sort_keys=True)
    refresh(D)
    if not KEY:
        print('KAKAO_REST_KEY 가 없어서 시간 계산은 건너뛰어요')
        if json.dumps(D, ensure_ascii=False, sort_keys=True) != before: json.dump(D, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        return
    old = {}
    for c in D['c']:
        for i, l in enumerate(c.get('legs') or []):
            if i + 1 < len(c['s']) and (l[0] == 'walk' or (len(l) > 3 and l[3])): old[(c['s'][i][0], c['s'][i + 1][0])] = l   # 차 구간은 도로 모양까지 있는 것만 다시 씀
    calls = changed = 0
    for c in D['c']:
        legs = []
        for a, b in zip(c['s'], c['s'][1:]):
            k = (a[0], b[0])
            if k in old: legs.append(old[k]); continue
            m = dist(a, b)
            if m <= 300: l = ['walk', max(1, round(m * 1.2 / 70)), round(m / 1000, 1)]
            else:
                r = drive(a, b); calls += 1; time.sleep(0.15)
                l = ['car', r[0], r[1], r[2]] if r else ['car', None, None]
            legs.append(l); changed += 1
        c['legs'] = legs
    if changed or json.dumps(D, ensure_ascii=False, sort_keys=True) != before:
        json.dump(D, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'코스 {len(D["c"])}개 · 새로 계산한 구간 {changed}개 · 카카오 호출 {calls}번')

main()
