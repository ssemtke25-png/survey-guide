# 추천 코스 구간마다 진짜 이동 시간 (카카오모빌리티 자동차 길찾기)
#   data/tour_courses.json 의 코스마다 legs = [[방법, 분, km], ...] 를 채움
#   300m 안은 걸어서(분당 70m) · 이미 계산한 구간(같은 두 곳)은 다시 안 부름
#   키 : 깃허브 Secrets 의 KAKAO_REST_KEY (카카오 디벨로퍼스 REST API 키)
import os, json, math, time, urllib.request, urllib.parse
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
            s = r['summary']; return max(1, round(s['duration'] / 60)), round(s['distance'] / 1000, 1)
        except Exception as e:
            if '401' in str(e) or '403' in str(e): raise SystemExit('카카오 키가 맞지 않아요 : ' + str(e))
            print('  재시도', e); time.sleep(2)
    return None

def main():
    if not KEY: print('KAKAO_REST_KEY 가 없어서 건너뛰어요'); return
    D = json.load(open(F, encoding='utf-8'))
    old = {}
    for c in D['c']:
        for i, l in enumerate(c.get('legs') or []):
            if i + 1 < len(c['s']): old[(c['s'][i][0], c['s'][i + 1][0])] = l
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
                l = ['car', r[0], r[1]] if r else ['car', None, None]
            legs.append(l); changed += 1
        c['legs'] = legs
    if changed:
        json.dump(D, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'코스 {len(D["c"])}개 · 새로 계산한 구간 {changed}개 · 카카오 호출 {calls}번')

main()
