"""Walk-forward engine for the pre-registered CBB hypothesis tests (see NEXT_AGENT_BRIEF.md, PRE-REGISTRATION).
usage: python3 -I engine.py A|B [--placebo N]   -> writes data/results_<sample>.json
Everything here is fixed by the pre-registration; do not tune.
"""
import json, gzip, math, os, sys, datetime as dt
import numpy as np
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__))
WARM = 400; LAM = 1.0; CLIP = (0.005, 0.995)
ET = ZoneInfo('America/New_York'); UTC = ZoneInfo('UTC')

# ---------------------------------------------------------------- features
def hm_of(r):
    if r['loc']:
        b = {'Home': 1.0, 'Neutral': 0.0, 'Semi-Home': 0.5}.get(r['loc'], 0.0)
        return 0.0 if r['rev'] else b
    return 0.0 if r['neutral'] else 1.0
def sgn(x): return (x > 0) - (x < 0)
def season_start(d):
    y = d.year if d.month >= 8 else d.year - 1
    return dt.date(y, 11, 1)
def feat(r, h):
    L = r['L']
    if h == 'H1': return [sgn(L) * (abs(L) < 2) * (0 if r['neutral'] else 1)]
    if h == 'H2a': return [L ** 3 / 1000.0]
    if h == 'H3':
        n = 1.0 if r['neutral'] else 0.0; kn = 1.0 if r['loc'] == 'Neutral' else 0.0
        return [n, kn, 1.0 if r['loc'] == 'Semi-Home' else 0.0, 1.0 if (r['loc'] and r['rev']) else 0.0, float(n != kn) if r['loc'] else 0.0]
    if h == 'H4': return [L - r['L_open']]
    if h == 'H5':
        a, b = r['stat_h'], r['stat_a']
        return [(a['off_' + f] + b['def_' + f]) - (b['off_' + f] + a['def_' + f]) for f in ('efg', 'tov', 'orb', 'ftr')]
    if h == 'H6': return [L / (1.0 + min(r['gp_h'], r['gp_a']))]
    if h == 'H7':
        d = dt.date.fromisoformat(r['date']); st = dt.datetime.strptime(r['start'], '%Y-%m-%dT%H:%MZ').replace(tzinfo=UTC).astimezone(ET)
        rh = 7 if r['rest_h'] is None else r['rest_h']; ra = 7 if r['rest_a'] is None else r['rest_a']
        return [1.0 if r['conf'] else 0.0, 1.0 if d.weekday() >= 5 else 0.0, 1.0 if st.hour >= 21 else 0.0,
                float(max(-3, min(3, rh - ra))), 1.0 if (r['neutral'] and d.month in (11, 12)) else 0.0]
    if h == 'H8':
        d = dt.date.fromisoformat(r['date']); return [1.0 if (d - season_start(d)).days <= 35 else 0.0, r['t0'] - r['T']]
    if h == 'H10': return [r['m0'], hm_of(r)]
    if h == 'H11': return [math.log(r['q_h'] / (1 - r['q_h']))]
    return []
HYP = ['H1', 'H2a', 'H2b', 'H3', 'H4', 'H5', 'H6', 'H7', 'H8', 'H10', 'H11', 'H12']
MARGIN_ALT = {'H1', 'H3', 'H4', 'H5', 'H6', 'H7', 'H10'}   # hypotheses that also change the margin model
def usable(r, h):
    if h == 'H5': return bool(r['stat_h']) and bool(r['stat_a'])
    if h == 'H11': return r['q_h'] is not None and 0 < r['q_h'] < 1
    return True

# ---------------------------------------------------------------- fitters
def sig(z): return 1 / (1 + np.exp(-np.clip(z, -30, 30)))
def fit_logit(Z, y, pen, intercept):
    """Z: columns [L, X...] ; pen: per-column ridge (0 for L). returns beta (with intercept first if intercept)."""
    n = len(y); A = np.column_stack([np.ones(n), Z]) if intercept else Z
    pe = np.concatenate([[0.0] if intercept else [], pen]); b = np.zeros(A.shape[1]); b[1 if intercept else 0] = 0.15
    for _ in range(60):
        p = sig(A @ b); g = A.T @ (y - p) - pe * b; H = -(A.T * (p * (1 - p))) @ A - np.diag(pe) - 1e-9 * np.eye(len(b))
        step = np.linalg.solve(H, g); b = b - step
        if np.max(abs(step)) < 1e-9: break
    return b
def fit_ols(Z, y, pen):
    A = np.column_stack([np.ones(len(y)), Z]); pe = np.concatenate([[0.0], pen])
    return np.linalg.solve(A.T @ A + np.diag(pe) + 1e-9 * np.eye(A.shape[1]), A.T @ y)
def pav(x, y):
    """isotonic (increasing) regression of y on x (tied x pooled first); returns (block_xmax, block_value)."""
    ux, inv = np.unique(x, return_inverse=True); sy = np.bincount(inv, weights=y.astype(float)); cn = np.bincount(inv).astype(float)
    blocks = []  # [sum, count, xmax]
    for xv, s_, c_ in zip(ux, sy, cn):
        blocks.append([s_, c_, xv])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] >= blocks[-1][0] / blocks[-1][1]:
            s2, c2, xm = blocks.pop(); blocks[-1][0] += s2; blocks[-1][1] += c2; blocks[-1][2] = xm
    return np.array([b[2] for b in blocks]), np.array([b[0] / b[1] for b in blocks])
def iso_pred(model, xq):
    xm, v = model; idx = np.searchsorted(xm, xq, side='left'); return v[np.clip(idx, 0, len(v) - 1)]

# ---------------------------------------------------------------- walk-forward
def prep(rows, h):
    R = [r for r in rows if usable(r, h)]
    R.sort(key=lambda r: (r['date'], r['id']))
    X = np.array([feat(r, h) for r in R], float) if feat(R[0], h) else np.zeros((len(R), 0))
    cols = lambda k: np.array([r[k] for r in R], float)
    return R, X, dict(L=cols('L'), T=cols('T'), m=cols('m'), t=cols('t'))
def walk(rows, h, X_override=None):
    R, X, v = prep(rows, h)
    if X_override is not None: X = X_override(R, X)
    L, T, m, t = v['L'], v['T'], v['m'], v['t']; y = (m > 0).astype(float)
    dates = np.array([r['date'] for r in R]); ud = sorted(set(dates)); out = []
    for d in ud:
        tr = np.where(dates < d)[0]; te = np.where(dates == d)[0]
        if len(tr) < WARM: continue
        # baseline
        kb = fit_logit(L[tr, None], y[tr], np.zeros(1), False); pb = sig(kb[0] * L[te])
        cb = fit_ols(L[tr, None], m[tr], np.zeros(1)); mb = cb[0] + cb[1] * L[te]
        db = fit_ols(T[tr, None], t[tr], np.zeros(1)); tb = db[0] + db[1] * T[te]
        pa, ma, ta = pb.copy(), mb.copy(), tb.copy()
        if h == 'H2b':
            fav = np.where(L[tr] > 0, y[tr], 1 - y[tr]); mod = pav(np.abs(L[tr]), fav); f = iso_pred(mod, np.abs(L[te])); pa = np.where(L[te] > 0, f, np.where(L[te] < 0, 1 - f, 0.5))
        elif h == 'H12':
            b = fit_logit(L[tr, None], y[tr], np.zeros(1), True); pa = sig(b[0] + b[1] * L[te])
        elif h == 'H8':
            mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9; Zs = lambda i: np.column_stack([T[i], (X[i] - mu) / sd])
            c = fit_ols(Zs(tr), t[tr], np.array([0.0] + [LAM] * X.shape[1])); ta = c[0] + Zs(te) @ c[1:]
        else:
            mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9; Zs = lambda i: np.column_stack([L[i], (X[i] - mu) / sd])
            pen = np.array([0.0] + [LAM] * X.shape[1])
            b = fit_logit(Zs(tr), y[tr], pen, False); pa = sig(Zs(te) @ b)
            if h in MARGIN_ALT:
                c = fit_ols(Zs(tr), m[tr], pen); ma = c[0] + Zs(te) @ c[1:]
        for j, i in enumerate(te):
            out.append((i, pb[j], pa[j], mb[j], ma[j], tb[j], ta[j]))
    idx = np.array([o[0] for o in out]); arr = np.array([o[1:] for o in out])
    res = dict(R=[R[i] for i in idx], y=y[idx], m=m[idx], t=t[idx], L=L[idx], T=T[idx], pb=arr[:, 0], pa=arr[:, 1], mb=arr[:, 2], ma=arr[:, 3], tb=arr[:, 4], ta=arr[:, 5])
    res['date'] = np.array([r['date'] for r in res['R']]); res['season'] = np.array([r['season'] for r in res['R']])
    return res

# ---------------------------------------------------------------- statistics
def ll(p, y): p = np.clip(p, *CLIP); return -(y * np.log(p) + (1 - y) * np.log(1 - p))
def wk(d):
    y, w, _ = dt.date.fromisoformat(d).isocalendar(); return '%d-%02d' % (y, w)
def cluster_test(D, dates):
    """mean of D, ISO-week-clustered SE, one-sided p (H1: mean>0, Diebold-Mariano style) and two-sided p."""
    n = len(D); mu = D.mean(); ud, inv = np.unique(np.array([wk(d) for d in dates]), return_inverse=True)
    s = np.bincount(inv, weights=D - mu); se = math.sqrt((s ** 2).sum()) / n if len(ud) > 1 else float('nan')
    z = mu / se if se > 0 else 0.0; p = 0.5 * math.erfc(z / math.sqrt(2)); p2 = math.erfc(abs(z) / math.sqrt(2))
    return dict(n=n, weeks=len(ud), mean=mu, se=se, lo=mu - 1.96 * se, hi=mu + 1.96 * se, z=z, p=p, p2=p2)
def dec(american):
    return None if american is None else (1 + american / 100 if american > 0 else 1 + 100 / -american)
def roi_vectors(res, h):
    """per-game profit vectors; bets trigger on alt-vs-B0 disagreement (null ROI = -vig, not 0)"""
    n = len(res['y']); R = res['R']; ml = np.full(n, np.nan); ats = np.full(n, np.nan); ou = np.full(n, np.nan)
    for i, r in enumerate(R):
        if h != 'H8' and r['q_h'] is not None and r['ml_h'] and r['ml_a']:
            for side in ('h', 'a'):
                pa = res['pa'][i] if side == 'h' else 1 - res['pa'][i]; pb = res['pb'][i] if side == 'h' else 1 - res['pb'][i]
                q = r['q_h'] if side == 'h' else 1 - r['q_h']; od = dec(r['ml_h'] if side == 'h' else r['ml_a'])
                if pa - pb >= 0.02 and pa >= 1.05 * q and od <= 4.0:
                    won = bool(res['y'][i]) if side == 'h' else (not res['y'][i]); ml[i] = (od - 1) if won else -1.0; break
        if h in MARGIN_ALT:
            dlt = res['ma'][i] - res['mb'][i]; cover = res['m'][i] - res['L'][i]
            if abs(dlt) >= 1.0:
                odds = (r['spread_odds_h'] if dlt > 0 else r['spread_odds_a']) or -110.0
                if cover == 0: ats[i] = 0.0
                else:
                    win = (cover > 0) if dlt > 0 else (cover < 0); ats[i] = (dec(odds) - 1) if win else -1.0
        if h == 'H8':
            dlt = res['ta'][i] - res['tb'][i]
            if abs(dlt) >= 2.0:
                if res['t'][i] == res['T'][i]: ou[i] = 0.0
                else:
                    win = (res['t'][i] > res['T'][i]) if dlt > 0 else (res['t'][i] < res['T'][i]); ou[i] = (dec(-110) - 1) if win else -1.0
    return dict(ML=ml, ATS=ats, OU=ou)
def boot_roi(v, dates, reps=5000, seed=7):
    ok = ~np.isnan(v); nb = int(ok.sum())
    if nb < 30: return dict(bets=nb, roi=None)
    ud, inv = np.unique(np.array([wk(d) for d in dates]), return_inverse=True); S = np.bincount(inv, weights=np.where(ok, v, 0)); C = np.bincount(inv, weights=ok.astype(float))
    rng = np.random.default_rng(seed); k = len(ud); est = []
    for _ in range(reps):
        s = rng.integers(0, k, k); c = C[s].sum(); est.append(S[s].sum() / c if c else 0.0)
    est = np.array(est); return dict(bets=nb, roi=float(S.sum() / C.sum()), lo95=float(np.quantile(est, .025)), hi95=float(np.quantile(est, .975)),
        lo_bonf=float(np.quantile(est, .05 / 12 / 2)), hi_bonf=float(np.quantile(est, 1 - .05 / 12 / 2)))
ROI_RAW = {}
def summarize(res, h, mask, label=''):
    """metrics on rows selected by boolean mask"""
    g = lambda k: res[k][mask]; y = g('y'); dts = g('date'); out = {}
    if h == 'H8':
        D = np.abs(g('t') - g('tb')) - np.abs(g('t') - g('ta')); out['primary'] = cluster_test(D, dts)
        out['total_mae_base'] = float(np.abs(g('t') - g('tb')).mean()); out['total_mae_alt'] = float(np.abs(g('t') - g('ta')).mean())
    else:
        D = ll(g('pb'), y) - ll(g('pa'), y); out['primary'] = cluster_test(D, dts)
        out['ll_base'] = float(ll(g('pb'), y).mean()); out['ll_alt'] = float(ll(g('pa'), y).mean())
        out['brier'] = cluster_test((g('pb') - y) ** 2 - (g('pa') - y) ** 2, dts)
        out['acc_base'] = float(((g('pb') > .5) == (y > 0)).mean()); out['acc_alt'] = float(((g('pa') > .5) == (y > 0)).mean())
        Dm = np.abs(g('m') - g('mb')) - np.abs(g('m') - g('ma')); out['margin_mae_base'] = float(np.abs(g('m') - g('mb')).mean())
        out['margin_mae_alt'] = float(np.abs(g('m') - g('ma')).mean()); out['margin'] = cluster_test(Dm, dts)
    rv = roi_vectors({k: (v[mask] if isinstance(v, np.ndarray) else [x for x, mk in zip(v, mask) if mk]) for k, v in res.items()}, h)
    out['roi'] = {k: boot_roi(v, dts) for k, v in rv.items() if not np.all(np.isnan(v))}
    ROI_RAW[(h, label)] = {k: (v, dts) for k, v in rv.items()}
    return out
def holm(ps):
    o = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
    for r, i in enumerate(o): run = max(run, (m - r) * ps[i]); adj[i] = min(1, run)
    return adj
def bh(ps):
    m = len(ps); o = np.argsort(ps); adj = np.empty(m); prev = 1.0
    for r in range(m - 1, -1, -1): i = o[r]; prev = min(prev, ps[i] * m / (r + 1)); adj[i] = prev
    return adj

if __name__ == '__main__':
    smp = sys.argv[1]; rows = json.load(gzip.open(os.path.join(HERE, 'data', 'dataset.json.gz'), 'rt'))
    rows = [r for r in rows if (r['book'] == 'DK') == (smp == 'A')]
    def bad(r):  # pre-registered line-hygiene filter (no outcome info)
        q = r['q_h']
        if q is None: return False
        return (abs(r['L']) >= 3 and (q - 0.5) * r['L'] < 0) or (abs(r['L']) < 3 and (q > 0.97 or q < 0.03))
    nb = sum(bad(r) for r in rows); rows = [r for r in rows if not bad(r)]; print('hygiene-filter dropped', nb, 'of', nb + len(rows))
    out = dict(sample=smp, n_rows=len(rows), hygiene_dropped=nb, hyp={})
    placebo = int(sys.argv[sys.argv.index('--placebo') + 1]) if '--placebo' in sys.argv else 0
    if placebo:
        zs = {}
        for h in ('H5', 'H7'):
            zs[h] = []
            for rep in range(placebo):
                rng = np.random.default_rng(1000 + rep)
                def shuf(R, X, rng=rng):
                    X2 = X.copy(); dts = np.array([r['date'] for r in R])
                    for d in set(dts):
                        ix = np.where(dts == d)[0]; X2[ix] = X[rng.permutation(ix)]
                    return X2
                res = walk(rows, h, shuf); mask = np.ones(len(res['y']), bool) if smp == 'B' else (res['season'] == 'S2')
                zs[h].append(summarize(res, h, mask, 'placebo')['primary']['z'])
            zs[h] = [float(z) for z in zs[h]]; print(h, 'placebo z', np.round(zs[h], 2), 'frac |z|>1.96:', np.mean(np.abs(zs[h]) > 1.96), flush=True)
        json.dump(zs, open(os.path.join(HERE, 'data', f'placebo_{smp}.json'), 'w')); sys.exit()
    keep = {}
    for h in HYP:
        res = walk(rows, h); keep[h] = res
        splits = {'ALL': np.ones(len(res['y']), bool)}
        if smp == 'A': splits.update({'S2': res['season'] == 'S2', 'S3': res['season'] == 'S3'})
        else: splits.update({'S1': res['season'] == 'S1', 'S2gap': res['season'] == 'S2'})
        out['hyp'][h] = {k: summarize(res, h, mk, smp + k) for k, mk in splits.items() if mk.sum() > 50}
        pr = out['hyp'][h].get('S2' if smp == 'A' else 'ALL')['primary']
        print(h, {k: round(v, 5) if isinstance(v, float) else v for k, v in pr.items()}, flush=True)
    key = 'S2' if smp == 'A' else 'ALL'
    ps = np.array([out['hyp'][h][key]['primary']['p'] for h in HYP]); ho, b = holm(ps), bh(ps)  # one-sided p
    for h, a, c in zip(HYP, ho, b): out['hyp'][h]['holm_p'] = float(a); out['hyp'][h]['bh_q'] = float(c)
    # baseline sanity (pre-reg E.i): Nov 3-28 2026 (A only)
    if smp == 'A':
        r0 = keep['H12']; mk = np.array([('2026-11-03' <= d <= '2026-11-28') for d in r0['date']])
        y = r0['y'][mk]; out['sanity_nov2026'] = dict(n=int(mk.sum()), ll_base=float(ll(r0['pb'][mk], y).mean()), margin_mae_base=float(np.abs(r0['m'][mk] - r0['mb'][mk]).mean()))
        print('SANITY', out['sanity_nov2026'])
    json.dump(out, open(os.path.join(HERE, 'data', f'results_{smp}.json'), 'w'), default=float, indent=1)
    import pickle; pickle.dump(ROI_RAW, open(os.path.join(HERE, 'data', f'roi_{smp}.pkl'), 'wb'))
    pickle.dump({h: {k: v for k, v in r.items() if k != 'R'} for h, r in keep.items()}, open(os.path.join(HERE, 'data', f'oos_{smp}.pkl'), 'wb'))
