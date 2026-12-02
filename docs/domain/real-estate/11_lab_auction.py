"""M11 경매 실습: 정답을 아는 시뮬레이션 데이터로 경매 계량 함정을 직접 확인한다.

실행: python 11_lab_auction.py   (데이터 불필요, pandas·numpy·statsmodels·scipy, 수 초)

데이터 생성 과정(DGP) — 실제 경매 데이터에서는 알 수 없는 '정답'을 알고 시작한다.
- 세대 4,000개: 법정동·면적·연식 + 관측 안 되는 세대 품질 q
- 일반 거래: 모든 세대가 1회 이상 매매(실거래), 시장 지수 m_t(20분기)
- 경매: 품질 q가 낮은 세대가 더 잘 경매로 간다(선택). 감정 → 2분기 뒤부터 회차 진행
  법원경매는 회당 20% 복리 저감(월 1회), 공매는 최초가 10%씩 단리 저감(최저 50%)
- 회차별 최고 입찰 의향(시세 대비 비율)
  s* = 0.85 − 1.0·(인수액/시세) − 0.05·점유 − 0.03·공매 − 0.06·공매×점유 + u,  u ~ N(0, 0.08)
  s*·시세 ≥ 최저가면 낙찰, 아니면 유찰. 서류상 인수액은 실제 인수액에 측정오차가 낀 값.
각 실습 결과를 보고 11_실습가이드.md의 질문에 답한다.
"""
import warnings

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import optimize, stats

warnings.filterwarnings('ignore')
rng = np.random.default_rng(7)
TRUE = {'const': 0.85, 'A_ratio': -1.0, 'occ': -0.05, 'gm': -0.03, 'gm_occ': -0.06}
SIGMA = 0.08


def simulate(n=4000, T=20):
    m = np.r_[0, np.cumsum(rng.normal(0, 0.03, T - 1))]            # 시장 로그 지수: 상승·하락 혼재
    m[8:13] -= np.linspace(0.02, 0.10, 5)                            # 금리 인상기 같은 하락 구간
    u = pd.DataFrame({'dong': rng.integers(0, 5, n), 'area': rng.uniform(20, 85, n),
                      'age': rng.uniform(0, 40, n), 'q': rng.normal(0, 0.15, n)})
    u['logV'] = 0.9 * np.log(u.area) + np.array([0, .3, .5, -.2, .1])[u.dong] - 0.01 * u.age + u.q
    u['auction'] = rng.random(n) < 1 / (1 + np.exp(2.2 + 8 * u.q))   # 품질 낮을수록 경매행(선택)

    # 일반 거래: 모든 세대 1건(0~7분기), 비경매 세대는 절반이 1건 더(8~19분기)
    t1 = rng.integers(0, 8, n)
    tr = [pd.DataFrame({'unit': u.index, 't': t1})]
    extra = u.index[~u.auction & (rng.random(n) < .5)]
    tr.append(pd.DataFrame({'unit': extra, 't': rng.integers(8, T, len(extra))}))
    tr = pd.concat(tr, ignore_index=True).join(u, on='unit')
    tr['logP'] = tr.logV + m[tr.t] + rng.normal(0, 0.05, len(tr))

    # 경매: 감정 시점 a, 회차 k의 매각 분기 = a + 2 + k//3 (법원 월 1회) / a + 2 (공매 주 1회)
    rows = []
    for i in u.index[u.auction]:
        r = u.loc[i]
        a = rng.integers(8, T - 6)
        E = np.exp(r.logV + m[a] + rng.normal(0, 0.05))               # 감정가(감정 오차 포함)
        gm, occ = rng.random() < .3, rng.random() < .6
        has_t = rng.random() < .35                                     # 선순위 임차인 있음
        a_share = rng.uniform(.1, .6) if has_t else 0.0                # 실제 인수액 / 감정 시점 시세
        a_doc = a_share * np.exp(rng.normal(0, .5)) if has_t else 0.0  # 서류상 인수액(측정오차)
        for k in range(8):
            tk = a + 2 + (0 if gm else k // 3)
            V = np.exp(r.logV + m[tk])
            reserve = E * (max(1 - .1 * k, .5) if gm else .8 ** k)
            A_true, A_doc = a_share * np.exp(r.logV + m[a]), a_doc * np.exp(r.logV + m[a])
            s = (TRUE['const'] + TRUE['A_ratio'] * A_true / V + TRUE['occ'] * occ + TRUE['gm'] * gm
                 + TRUE['gm_occ'] * gm * occ + rng.normal(0, SIGMA))
            sold = s * V >= reserve
            rows.append(dict(unit=i, k=k, t=tk, a=a, E=E, V=V, reserve=reserve, A_true=A_true, A_doc=A_doc,
                             occ=int(occ), gm=int(gm), sold=sold, P=s * V if sold else np.nan))
            if sold:
                break
    return m, u, tr, pd.DataFrame(rows)


def avm(tr, au):
    """시세 분모 2종: (1) 헤도닉 시간더미 지수 (2) 같은 세대 이전 일반 거래 × 지수 변화(반복매매식 시점수정)."""
    h = smf.ols('logP ~ np.log(area) + age + C(dong) + C(t)', tr).fit()
    idx = np.r_[0, [h.params.get(f'C(t)[T.{t}]', np.nan) for t in range(1, tr.t.max() + 1)]]
    prior = tr.sort_values('t').groupby('unit').first()                # 경매 세대의 이전 일반 거래
    au = au.join(prior[['t', 'logP']].rename(columns={'t': 't1', 'logP': 'logP1'}), on='unit')
    au['Vhat'] = np.exp(au.logP1 + idx[au.t] - idx[au.t1])
    au['Vhat_a'] = np.exp(au.logP1 + idx[au.a] - idx[au.t1])          # 감정 시점 시세
    return h, idx, au


def lab_a1(au):
    print('\n[실습 A1] 낙찰가율 분해: log(P/E) = 경매 할인 + 감정 후 시장 변화 + 감정 오차')
    s = au[au.sold].copy()
    s['낙찰가율'] = np.log(s.P / s.E)
    s['할인'] = np.log(s.P / s.Vhat)
    s['시장변화'] = np.log(s.Vhat / s.Vhat_a)
    s['감정오차'] = np.log(s.Vhat_a / s.E)
    s['국면'] = np.where(s.시장변화 < -0.03, '하락기 매각', np.where(s.시장변화 > 0.03, '상승기 매각', '보합'))
    print(s.groupby('국면')[['낙찰가율', '할인', '시장변화', '감정오차']].mean().round(3).to_string())
    b = smf.ols('낙찰가율 ~ 시장변화', s).fit().params['시장변화']
    print(f'  log(낙찰가/감정가)를 감정 후 시장 변화에 회귀한 기울기 = {b:.2f}')
    print('  → 하락기 낙찰가율 하락의 상당 부분은 "경매가 더 싸져서"가 아니라 "감정가가 낡아서"다.')
    print('    기울기가 1보다 작은 이유: 감정가가 시세보다 높으면 높은 입찰만 최저가를 넘는다(절단 → A2).')
    return b


def censored_ml(df, xcols):
    """회차별 절단점(최저가/시세)이 다른 검열 회귀. 낙찰=관측, 유찰=최저가 미만."""
    X = np.column_stack([np.ones(len(df))] + [df[c] for c in xcols])
    y, r, sold = (df.P / df.Vhat).to_numpy(), (df.reserve / df.Vhat).to_numpy(), df.sold.to_numpy()

    def nll(p):
        mu, sig = X @ p[:-1], np.exp(p[-1])
        return -(stats.norm.logpdf(y[sold], mu[sold], sig).sum() + stats.norm.logcdf((r[~sold] - mu[~sold]) / sig).sum())

    p0 = np.r_[np.linalg.lstsq(X[sold], y[sold], rcond=None)[0], np.log(.1)]
    p = optimize.minimize(nll, p0, method='BFGS').x
    return pd.Series(p[:-1], index=['const'] + xcols), np.exp(p[-1])


def lab_a2(au):
    print('\n[실습 A2·A3·A5] 절단·측정오차·채널×점유 — 정답과 비교')
    au = au.assign(A_ratio=au.A_true / au.Vhat, A_doc_ratio=au.A_doc / au.Vhat, gm_occ=au.gm * au.occ)
    xs = ['occ', 'gm', 'gm_occ']
    s = au[au.sold]
    ols = smf.ols('I(P/Vhat) ~ A_doc_ratio + ' + ' + '.join(xs), s).fit().params
    ols_t = smf.ols('I(P/Vhat) ~ A_ratio + ' + ' + '.join(xs), s).fit().params
    ols.index = ols_t.index = ['const', 'A_ratio'] + xs
    cen_doc, _ = censored_ml(au.rename(columns={'A_ratio': 'A_x', 'A_doc_ratio': 'A_ratio'}), ['A_ratio'] + xs)
    cen_true, sig = censored_ml(au, ['A_ratio'] + xs)
    out = pd.DataFrame({'정답': pd.Series(TRUE), 'OLS(낙찰만, 서류 인수액)': ols, 'OLS(낙찰만, 실제 인수액)': ols_t,
                        '검열ML(서류 인수액)': cen_doc, '검열ML(실제 인수액)': cen_true})
    print(out.round(3).to_string())
    print(f'  σ 추정 {sig:.3f} (입찰 잡음 {SIGMA} + 분모 V̂ 오차). 낙찰 {s.unit.nunique():,}건 / 회차 관측 {len(au):,}행')
    print('  → 같은 실제 인수액을 써도 OLS는 최저가 아래가 잘린 표본이라 절편↑(할인 과소)·기울기 감쇠.')
    print('    서류 인수액의 측정오차는 γ_A를 추가로 0 쪽으로 감쇠시킨다.')
    print('    γ_A = −1(완전 자본화)을 기각하기 전에 측정오차부터 의심하라.')
    return out


def lab_a4(tr, au, idx):
    print('\n[실습 A4] 경매 할인 θ: pooled 헤도닉 더미 vs 같은 세대 반복매매')
    s = au[au.sold]
    pool = pd.concat([tr.assign(auc=0), s[['unit', 't']].join(tr.drop_duplicates('unit').set_index('unit')
                     [['dong', 'area', 'age']], on='unit').assign(logP=np.log(s.P.values), auc=1)])
    th_h = smf.ols('logP ~ np.log(area) + age + C(dong) + C(t) + auc', pool).fit().params['auc']
    th_r = (np.log(s.P) - s.logP1 - (idx[s.t] - idx[s.t1])).mean()
    q_gap = tr.drop_duplicates('unit').query('auction').q.mean() - tr.drop_duplicates('unit').q.mean()
    print(f'  헤도닉 더미 θ = {th_h:+.3f}  |  반복매매 θ = {th_r:+.3f}  |  차이 {th_h - th_r:+.3f}')
    print(f'  (참고: 경매 세대의 미관측 품질 평균 − 전체 평균 = {q_gap:+.3f})')
    print('  → 헤도닉 θ는 "경매 할인 + 경매로 가는 집의 미관측 품질 열위"의 합. 같은 세대 비교가 품질을 지운다.')
    return th_h, th_r


def lab_a6(au):
    print('\n[실습 A6] 회차별 낙찰 hazard: 법원경매(월 1회, 20% 복리) vs 공매(주 1회, 10% 단리)')
    h = au.groupby(['gm', 'k']).sold.mean().unstack(0).rename(columns={0: '법원경매', 1: '공매'})
    print(h.round(2).head(6).to_string())
    print('  → 회차 축으로는 공매 hazard가 낮아 보여도 일수 축으로는 훨씬 빨리 팔린다. 시간축 선택을 명시할 것.')


if __name__ == '__main__':
    pd.set_option('display.width', 160)
    m, u, tr, au = simulate()
    h, idx, au = avm(tr, au)
    print(f'세대 {len(u):,}, 일반 거래 {len(tr):,}, 경매 세대 {au.unit.nunique():,}, 낙찰 {au.sold.sum():,}')
    b = lab_a1(au)
    out = lab_a2(au)
    th_h, th_r = lab_a4(tr, au, idx)
    lab_a6(au)

    # 자기 검증: 시뮬레이션이 의도한 교훈을 실제로 보여 주는지
    assert 0.2 < b < 1.0, b                                                    # 시장 변화가 낙찰가율에 전가(절단으로 1 미만)
    err = (out.drop(columns='정답').sub(out.정답, axis=0)).abs()
    assert err['검열ML(실제 인수액)'].max() < 0.04, err
    assert out.loc['A_ratio', '검열ML(서류 인수액)'] > -0.8                    # 측정오차 감쇠
    assert err['OLS(낙찰만, 실제 인수액)'].sum() > err['검열ML(실제 인수액)'].sum()  # 절단 편향
    assert th_h < th_r - 0.03                                                 # 선택 편향
    print('\n✓ 자기 검증 통과')
