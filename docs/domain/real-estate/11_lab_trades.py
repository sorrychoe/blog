"""M11 📎 실거래 실습: 입사과제 실거래 데이터로 시세(경매의 분모) 계량분석 6종을 직접 돌려 본다.

실행: python 11_lab_trades.py [trades.csv 경로]
기본 데이터: ~/workspace/project/property-predict/data/trades.csv
(서울 강남구·관악구·강서구 화곡동 연립·다세대 매매, 2021-10 ~ 2026-10)

각 실습은 독립적이다. 결과를 보고 11_실습가이드.md의 질문에 답해 본다.
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

PATH = Path(sys.argv[1] if len(sys.argv) > 1 else
            Path.home() / 'workspace/project/property-predict/data/trades.csv')
PYEONG = 3.3058  # 1평 = 3.3058㎡
warnings.filterwarnings('ignore')  # 법정동 더미 + 구×분기 더미의 rank-deficient 경고(추정에는 영향 없음)


def load():
    t = pd.read_csv(PATH, dtype={'jibun': str}, parse_dates=['deal_date'])
    t['rgst_date'] = pd.to_datetime(t.rgst_date, format='%y.%m.%d')  # 원자료 등기일자는 'YY.MM.DD'
    t['gu'] = t.sigungu.str.split().str[-1]
    t['bldg'] = t.gu + ' ' + t.dong + ' ' + t.jibun          # 건물 식별자(지번)
    t['unit'] = t.bldg + '|' + t.area_m2.astype(str) + '|' + t.floor.astype(str)  # 세대 근사(호 미공개)
    t['age'] = t.deal_date.dt.year - t.build_year
    t['q'] = t.deal_date.dt.to_period('Q').astype(str)
    t['m'] = t.deal_date.dt.to_period('M')
    t['lppsm'] = np.log(t.price / t.area_m2)                 # log(㎡당 가격)
    t['dealing'] = t.dealing.fillna('미상')
    t['fl'] = pd.cut(t.floor, [-99, 0, 1, 3, 99], labels=['지하', '1층', '2-3층', '4층+'])
    return t


def lab1_basic(t):
    print('\n[실습 1] 기초 통계: 평당가와 거래량')
    t = t.assign(pp=t.price / (t.area_m2 / PYEONG) / 1e4)  # 만원/평(전용 기준)
    s = t.groupby('gu').agg(거래수=('price', 'size'), 중위가격_억=('price', lambda x: x.median() / 1e8),
                            중위전용_m2=('area_m2', 'median'), 중위평당가_만원=('pp', 'median'),
                            중위연식=('age', 'median'), 직거래비율=('dealing', lambda x: (x == '직거래').mean()))
    print(s.round(2).to_string())
    print('  → 전용 기준 평당가다. 아파트 "공급면적 평당가"와 직접 비교하지 말 것(M1 면적 참고).')


def lab2_lag(t):
    print('\n[실습 2] 신고·등기 지연과 최근 데이터의 함정')
    lag = (t.rgst_date - t.deal_date).dt.days.dropna()
    print(f'  계약→등기 일수(등기일 있는 {len(lag):,}건): 중앙 {lag.median():.0f}일, 90% {lag.quantile(.9):.0f}일')
    print('  등기일 공개 비율(계약 반기별):')
    print(t.groupby(t.deal_date.dt.year.astype(str) + 'H' + np.where(t.deal_date.dt.month <= 6, '1', '2'))
          .rgst_date.apply(lambda x: x.notna().mean()).round(2).to_string())
    print('  → 등기일 미기재 = ①필드 공개 이전 기간 ②아직 잔금·등기 전 ③계약 후 미등기(해제·허위신고 의심). 구분해서 해석.')
    m = t.groupby('m').size().tail(6)
    print('  최근 6개월 월별 거래 건수:\n' + m.to_string())
    print('  → 신고기한 30일 + 수집 시점 때문에 마지막 1~2개월은 과소 집계. "거래 급감" 오판 주의.')


def lab3_hedonic(t):
    print('\n[실습 3] 헤도닉 회귀 + 건물 군집 표준오차')
    d = t[t.deal_date >= '2023-10-01'].copy()
    f = ('lppsm ~ C(dong) + np.log(area_m2) + I(np.log(area_m2)**2) + age + I(age**2)'
         ' + C(fl, Treatment("2-3층")) + C(house_type) + C(dealing, Treatment("중개거래")) + C(gu):C(q)')
    ols = smf.ols(f, d).fit()
    cl = smf.ols(f, d).fit(cov_type='cluster', cov_kwds={'groups': pd.factorize(d.bldg)[0]})
    print(f'  n={len(d):,}, R²={ols.rsquared:.3f}')
    rows = [k for k in cl.params.index if k.startswith(('C(fl', 'C(dealing', 'C(house', 'age', 'I(age'))]
    out = pd.DataFrame({'계수': cl.params[rows], '효과%': (np.exp(cl.params[rows]) - 1) * 100,
                        'SE(iid)': ols.bse[rows], 'SE(건물군집)': cl.bse[rows]})
    print(out.round(4).to_string())
    a, a2 = cl.params['age'], cl.params['I(age ** 2)']
    if a2 > 0:
        print(f'  연식 U자 최저점 ≈ {-a / (2 * a2):.1f}년 (이후 상승 = 재개발 기대 옵션가치 가설)')
    print('  → 같은 건물 거래는 독립이 아니다. 군집 SE가 iid SE보다 크면 유의성 과대평가를 피한 것.')
    return d.assign(resid=ols.resid)


def bmn_index(pairs, periods):
    """Bailey-Muth-Nourse 반복매매지수. pairs: (t1, t2, log 가격비). 기준기간 지수 100."""
    idx = {p: i for i, p in enumerate(periods)}
    X = np.zeros((len(pairs), len(periods)))
    for r, (a, b, _) in enumerate(pairs):
        X[r, idx[a]] -= 1
        X[r, idx[b]] += 1
    beta = np.linalg.lstsq(X[:, 1:], np.array([p[2] for p in pairs]), rcond=None)[0]
    return pd.Series(np.exp(np.r_[0, beta]) * 100, index=periods)


def lab4_index(t):
    print('\n[실습 4] 가격지수: 헤도닉 시간더미 vs 반복매매(BMN)')
    t = t[(t.dealing != '직거래') & (t.deal_date < '2026-10-01')].sort_values('deal_date')  # 미완성 분기 제외
    periods = sorted(t.q.unique())
    res = {}
    for gu, g in t.groupby('gu'):
        h = smf.ols('lppsm ~ C(q) + C(dong) + np.log(area_m2) + age + I(age**2) + C(fl)', g).fit()
        res[(gu, '헤도닉')] = pd.Series(
            [100.0] + [100 * np.exp(h.params.get(f'C(q)[T.{p}]', np.nan)) for p in periods[1:]], index=periods)
        pairs = []
        for _, u in g.groupby('unit'):
            v = u[['q', 'lppsm']].to_numpy()
            pairs += [(v[i][0], v[i + 1][0], v[i + 1][1] - v[i][1]) for i in range(len(v) - 1)
                      if v[i][0] != v[i + 1][0] and abs(v[i + 1][1] - v[i][1]) < 0.7]
        res[(gu, f'반복매매(n={len(pairs)})')] = bmn_index(pairs, periods)
    print(pd.DataFrame(res).iloc[::2].round(1).to_string())
    print('  → 반복매매는 "같은 세대" 쌍만 써서 품질 통제가 강하지만 표본이 적고 잡음이 크다(빌라의 현실).')


def lab5_resid(d):
    print('\n[실습 5] 잔차 진단: 이분산과 건물 고유효과')
    robust = lambda r: 1.4826 * (r - r.median()).abs().median()
    d = d.assign(연식=pd.cut(d.age, [-1, 9, 19, 29, 99], labels=['10년미만', '10-19', '20-29', '30+']),
                 지하=d.floor < 0)
    print('  잔차 robust SD(연식 × 지하):')
    print(d.pivot_table(index='연식', columns='지하', values='resid', aggfunc=robust, observed=True).round(3).to_string())
    m = d[d.groupby('bldg').resid.transform('size') >= 3]  # 단일 거래 건물은 평균=자기 잔차라 비중이 부풀려짐
    within = (m.resid - m.groupby('bldg').resid.transform('mean')).var()
    print(f'  잔차 분산 중 건물 간 비중 ≈ {1 - within / m.resid.var():.0%} (3건 이상 거래 건물 {m.bldg.nunique():,}곳)')
    print('  → 노후·지하는 오차가 크다 → 가격 범위를 넓혀야 한다(이분산). 건물 간 비중이 크면 동일 건물 사례가 핵심 정보.')


def lab6_event(t):
    print('\n[실습 6] 이벤트 스터디: 2025-03-24 강남구 아파트 토지거래허가구역 지정 → 강남 빌라 거래량 풍선효과?')
    w = t[(t.deal_date >= '2024-04-01') & (t.deal_date < '2025-10-01')]
    c = w.groupby(['gu', 'm']).size().rename('n').reset_index()
    c['treat'] = (c.gu == '강남구').astype(int)
    c['post'] = (c.m >= pd.Period('2025-04', 'M')).astype(int)
    c['rel'] = (c.m - pd.Period('2025-03', 'M')).apply(lambda x: x.n)
    did = smf.poisson('n ~ C(gu) + C(m.astype(str)) + treat:post', c).fit(disp=0, cov_type='HC1')
    b, se = did.params['treat:post'], did.bse['treat:post']
    print(f'  Poisson DiD treat×post = {b:.3f} (SE {se:.3f}) → 거래량 {100 * (np.exp(b) - 1):+.1f}%')
    ks = [k for k in range(-12, 7, 3) if k != -3]  # 기준: 지정 직전 3개월(-3~-1)
    for k in ks:
        c[f'e{k + 12}'] = ((c.treat == 1) & (c.rel // 3 == k // 3)).astype(int)
    es = smf.poisson('n ~ C(gu) + C(m.astype(str)) + ' + ' + '.join(f'e{k + 12}' for k in ks), c).fit(
        disp=0, cov_type='HC1')
    print('  분기 단위 이벤트 계수(기준: 지정 직전 3개월, 대조군: 관악·화곡):')
    for k in ks:
        print(f'    {k:+d}~{k + 2:+d}개월: {es.params[f"e{k + 12}"]:+.3f} (SE {es.bse[f"e{k + 12}"]:.3f})')
    print('  → 사전추세(음수 기간 계수≈0)부터 확인. 2025-10-20 서울 전역 지정 이후엔 대조군이 사라져 이 설계 불가.')


if __name__ == '__main__':
    pd.set_option('display.width', 160)
    t = load()
    print(f'데이터 {len(t):,}건, {t.deal_date.min():%Y-%m-%d} ~ {t.deal_date.max():%Y-%m-%d}')
    lab1_basic(t)
    lab2_lag(t)
    d = lab3_hedonic(t)
    lab4_index(t)
    lab5_resid(d)
    lab6_event(t)
