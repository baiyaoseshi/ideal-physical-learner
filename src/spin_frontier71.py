# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Round 71. Reuse the round 58 binary port. All times are nu*t, work in kBT.
Numerical checks of the analytic solution; no global search or new machine.
Run: python spin_frontier71.py  (NumPy, SciPy).
"""
from pathlib import Path
from math import atanh, log, log1p, asinh, sqrt, exp, isclose
import json
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from scipy.special import roots_legendre

HERE = Path(__file__).resolve().parent


def check(x, y, tol=1.e-10):
    if not isclose(x, y, rel_tol=tol, abs_tol=tol):
        raise AssertionError((x, y, tol))


def I(r):
    return ((1+r)*log1p(r)+(1-r)*log1p(-r))/2


def scalar_root(f, hi=1.):
    while f(hi) > 0.:
        hi *= 2
    return brentq(f, 1.e-13, hi, xtol=2.e-15, rtol=1.e-14)


class Binary:
    def __init__(self, r0=0., r1=.9, order=128):
        assert -1 < r0 < r1 < 1
        self.r0, self.r1, self.D = r0, r1, r1-r0
        self.C = .5*log((1-r0*r0)/(1-r1*r1))
        self.G = atanh(r1)-atanh(r0)
        self.dI = I(r1)-I(r0)
        self.lim_t, self.lim_a = self.C+self.G, .5*self.D
        z, w = roots_legendre(order)
        self.r = (r0+r1)/2 + self.D*z/2
        self.w = self.D*w/2
        self.g = 1/(1-self.r**2)

    def integrate(self, z):
        return float(self.w @ z)

    def budgets(self, lam, mu):
        d = lam*self.g + mu/2
        s = np.sqrt(1+1/d)
        return self.C+self.integrate(s*self.g), self.integrate(s)/2

    def split(self, U):
        l = scalar_root(lambda a: self.budgets(a, 0)[0] - U)
        y = (U-self.C)/self.G
        return l, 2/(y*y-1), self.lim_a*y, self.budgets(l, 0)[1]

    def solve(self, U, A):
        if U <= self.lim_t or A <= self.lim_a:
            raise ValueError("outside finite-work region")
        l0, m0, aa, at = self.split(U)
        if A >= at:
            lam, mu, zone = l0, 0., 'time'
        elif A <= aa:
            lam, mu, zone = 0., 2/((A/self.lim_a)**2-1), 'activity'
        else:
            def L(m):
                if m == 0.:
                    return l0
                if m == m0:
                    return 0.
                return brentq(lambda l: self.budgets(l, m)[0]-U,
                              0., 2*l0, xtol=2.e-15)
            mu = brentq(lambda m: self.budgets(L(m), m)[1]-A,
                         0., m0, xtol=2.e-15)
            lam, zone = L(mu), 'both'
        t, a = self.budgets(lam, mu)
        d = lam*self.g+mu/2
        loss = self.integrate(np.arcsinh(np.sqrt(d)))
        price_integral = self.integrate(np.arctanh(self.r) + self.r*lam*self.g +
                                        np.arcsinh(np.sqrt(d))+np.sqrt(d*(1+d)))
        W = self.dI + loss
        dual = price_integral - lam*U - mu*A
        check(W, dual)
        assert t <= U+1.e-11 and a <= A+1.e-11
        row = dict(U=U, A=A, time=t, activity=a, zone=zone, lam=lam, mu=mu,
                   work=W, dI=self.dI, ep=loss, dual_gap=W-dual)
        if zone == 'both':
            vs = np.stack((self.g, np.full_like(self.g, .5)))
            gram = (vs*(self.w/(2*d*d*np.sqrt(1+1/d)))) @ vs.T
            row['hessian'] = np.linalg.inv(gram).tolist()
        return row

    def field(self, r, row):
        d = row['lam']/(1-r*r) + row['mu']/2
        return atanh(r) + asinh(sqrt(d))

    def marginal(self, r, row):
        d = row['lam']/(1-r*r) + row['mu']/2
        return self.field(r, row) + row['lam']*r/(1-r*r) + sqrt(d*(1+d))

    def integrate_rates(self, row):
        # First prepare a deterministic field schedule using the nominal law.
        # The independent population propagation reads only time.
        opts = dict(method='DOP853', rtol=2.e-13, atol=2.e-15)
        span = (0, row['time'])
        nominal = solve_ivp(lambda u,r: [np.tanh(self.field(r[0], row))-r[0]],
                            span, [self.r0], dense_output=True, **opts)
        assert nominal.success
        def rhs(t, z):
            J = self.field(nominal.sol(t)[0], row)
            c = np.tanh(J)
            up, down = (1+c)/2, (1-c)/2
            # Entries are joint probabilities for ++,+-,-+,--. X never flips.
            jp, jm = up*z[1]-down*z[0], up*z[2]-down*z[3]
            count = up*(z[1]+z[2])+down*(z[0]+z[3])
            heat = (jp+jm)*log(up/down)
            sigma = jp*log(up*z[1]/(down*z[0]))+jm*log(up*z[2]/(down*z[3]))
            return [jp, -jp, -jm, jm, count, heat, sigma]
        p, q = (1+self.r0)/4, (1-self.r0)/4
        sol = solve_ivp(rhs, span, [p,q,q,p,0.,0.,0.], **opts)
        assert sol.success
        z = sol.y[:, -1]
        residual = np.array([z[0]+z[3]-z[1]-z[2]-self.r1, z[4]-row['activity'],
                             z[5]-row['work'], z[6]-row['ep']])
        check(max(abs(residual)), 0, 2.e-10)
        return dict(max_rate_error=float(max(abs(residual))),
                    activity=float(z[4]), heat=float(z[5]), ep=float(z[6]),
                    final_joint=z[:4].tolist(), twice_min_field=2*self.field(self.r0,row))


def run():
    port = Binary()
    U, A = 4., 1.
    rows = [port.solve(U,a) for a in (.9,1.,1.1)]
    for r in rows:
        r['rate_check'] = port.integrate_rates(r)
    mid = rows[1]
    _,_, aa, at = port.split(U)
    time_only = rows[2]['work']
    activity_only = port.dI + port.D*atanh(port.lim_a/A)
    gap = mid['work'] - max(time_only, activity_only)
    assert gap > 0
    h = 1.e-6
    def diff(i, f):
        d, e = (h,0.) if i == 'U' else (0.,h)
        return (port.solve(U+d,A+e)[f]-port.solve(U-d,A-e)[f])/(2*h)
    derivatives = [diff('U','work'), diff('A','work'), diff('A','lam'),diff('U','mu')]
    cross = -mid['hessian'][0][1]
    for x,y in zip(derivatives, [-mid['lam'],-mid['mu'],cross,cross]):
        check(x,y,2.e-7)
    # Integrate the price one-form on a rectangle without evaluating work.
    nodes, weights = roots_legendre(18)
    corners = [(3.985,.990),(4.015,.990),(4.015,1.010),(3.985,1.010)]
    integrals = []
    for (u,a),(v,b) in zip(corners, corners[1:]+corners[:1]):
        total = 0.
        for t,w in zip(nodes,weights):
            r = port.solve((u+v+t*(v-u))/2,(a+b+t*(b-a))/2)
            assert r['zone'] == 'both'
            total += w*((v-u)*r['lam']+(b-a)*r['mu'])/2
        integrals.append(float(total))
    check(sum(integrals),0,2.e-10)
    dU, dA = .015, .01
    check(sum(integrals[:2]),port.solve(U-dU,A-dA)['work']-
          port.solve(U+dU,A+dA)['work'])
    # Deliberately mix two protocols to exhibit a failed integrability check.
    mixed_loop = integrals[0]+integrals[2]  # mu=0 at every point from a time-only fit
    assert abs(mixed_loop)>1.e-5
    p58 = Binary(0.,.8)
    check58 = p58.solve(log(9), 10.)
    old = json.loads((HERE / 'spin_fixed58.json').read_text('utf8'))[0]
    check(check58['work'], old['optimal'])
    check70 = Binary(0.,.6).solve(10.,1.)
    check(check70['work'], I(.6)+.6*atanh(.3))
    old70 = json.loads((HERE / 'spin_theory70.json').read_text('utf8'))
    check(check70['work'], old70['static_write_bound_activity_1'])
    prior = []
    for r0 in (.01,.001,.0001):
        V = Binary(r0,.9).solve(U,A)['work']
        prior.append(dict(r0=r0, I0=I(r0), saving=mid['work']-V,
                          per_correlation=(mid['work']-V)/r0))
    old61 = [-log(1-d) for d in (.375*(1-exp(-1)),.375-.3*exp(-1))]
    assert old61[0] < .29 < old61[1]
    return dict(units='time nu*t, work kBT, information nat',r0=port.r0,r1=port.r1,
                shortest_time_inf=port.lim_t, fewest_jumps_inf=port.lim_a,
                activity_boundary=aa, time_boundary=at, cases=rows,
                activity_only_work=activity_only, time_only_work=time_only,
                joint_above_separate=gap, fd_wU_wA_lamA_muU=derivatives,
                analytic_cross=cross, corners=corners, price_integrals=integrals,
                closed_integral=sum(integrals), mixed_loop=mixed_loop,
                old58=check58['work'], old70=check70['work'], old61=old61,
                prior=prior, linear_saving_limit=port.marginal(0.,mid),
                target_marginal=port.marginal(.9,mid),
                additional_joint_check=Binary(order=256).solve(U,A)['work']-mid['work'])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result = run()
    doc = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)
    HERE.joinpath('spin_frontier71.json').write_text(doc+'\n',encoding='utf-8')
    print(doc)
