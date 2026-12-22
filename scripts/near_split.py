# 동네별 자료 나누기 : 전국 학교·전통시장·드론 비행 구역 → data/near/{위도칸}_{경도칸}.json
#   한 칸은 0.5도(약 50km) · 화면은 지금 보는 동네의 칸만 받음 (near.js) · 내용은 원본 그대로이고 나누기만 함
#   원본 : data/life/school.json · data/market.json · data/airspace.json  (원본이 바뀌면 near.yml 이 저절로 다시 나눔)
#   자료가 없는 칸도 빈 파일을 만듦 : '구역이 없다'와 '파일을 못 받았다'를 구별해야 해서
import json, os, sys
from math import floor

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'data', 'near')
G = 2                                   # 1도를 몇 칸으로 (near.js 와 같아야 함)
I0, I1, J0, J1 = 66, 77, 249, 263       # 위도 33.0~39.0 · 경도 124.5~132.0 (백령도·마라도·독도 포함)


def load(p): return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def ring_points(g):
    for poly in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']):
        for ring in poly: yield from ring


def main():
    school, market, air = load('data/life/school.json'), load('data/market.json'), load('data/airspace.json')
    if len(school['rows']) < 8000 or len(market['m']) < 800 or not air.get('layers'):
        sys.exit('원본 자료가 이상해서 나누지 않았어요 (학교 %d · 시장 %d)' % (len(school['rows']), len(market['m'])))
    mi = {'d': market.get('d', ''), 'src': market.get('src', '')}
    C = {(i, j): {'s': [], 'm': [], 'mi': mi, 'a': {'updated': air.get('updated', ''), 'layers': {k: {'nm': v['nm'], 'f': []} for k, v in air['layers'].items()}}}
         for i in range(I0, I1 + 1) for j in range(J0, J1 + 1)}
    lost = 0
    for r in school['rows']:            # [이름, 급, 경도, 위도, 설립]
        c = C.get((floor(r[3] * G), floor(r[2] * G)))
        if c: c['s'].append(r)
        else: lost += 1
    for n, m in enumerate(market['m']): # [이름, 종류, 위도, 경도, …] 끝에 전국 순번을 붙임 (지도 표시 이름표로 씀)
        c = C.get((floor(m[2] * G), floor(m[3] * G)))
        if c: c['m'].append(m[:13] + [n])
        else: lost += 1
    for k, v in air['layers'].items():  # 구역은 걸치는 칸마다 통째로 넣음 (모양을 자르지 않음)
        for f in v['f']:
            P = list(ring_points(f['g'])); X = [p[0] for p in P]; Y = [p[1] for p in P]
            for i in range(floor(min(Y) * G), floor(max(Y) * G) + 1):
                for j in range(floor(min(X) * G), floor(max(X) * G) + 1):
                    if (i, j) in C: C[i, j]['a']['layers'][k]['f'].append(f)
    os.makedirs(OUT, exist_ok=True); n = size = 0
    for (i, j), c in C.items():
        p = os.path.join(OUT, f'{i}_{j}.json'); t = json.dumps(c, ensure_ascii=False, separators=(',', ':')); size += len(t.encode())
        if os.path.exists(p) and open(p, encoding='utf-8').read() == t: continue   # 그대로면 다시 쓰지 않음
        open(p, 'w', encoding='utf-8', newline='\n').write(t); n += 1
    print(f'칸 {len(C)}개 · {size/1e6:.1f}MB · 새로 쓴 칸 {n}개 · 학교 {len(school["rows"])} · 시장 {len(market["m"])} · 범위 밖 {lost}')
    if lost: print('::warning::지도 범위 밖이라 빠진 자료가 있어요 :', lost)


main()
