import json, math, os

def m(a):
    a = sorted(a)
    n = len(a)
    return a[n // 2] if n % 2 else (a[n // 2 - 1] + a[n // 2]) / 2

def R(X, g, lo, hi):
    o = []
    i = lo
    while i < hi:
        if X[i] > g:
            j = i
            while j < hi and X[j] > g:
                j += 1
            if j - i >= 6:
                o.append((i, j))
            i = j
        else:
            i += 1
    return o

def A(t, L, S, n, b, g):
    a = []
    i = 0
    while i < n:
        if L[i] > g:
            j = i
            while j < n and L[j] > g:
                j += 1
            a.append((i, j))
            i = j
        else:
            i += 1
    e = []
    for r in a:
        if e and r[0] - e[-1][1] < 5:
            e[-1][1] = r[1]
            e[-1][2].append(r)
        else:
            e.append([r[0], r[1], [r]])
    for x in e:
        B = [r for r in x[2] if r[1] - r[0] >= 6]
        if not B:
            continue
        k = x[1]
        while k < n and L[k] <= g:
            k += 1
        rt = x[1] < n and k - x[1] >= 5
        pk = max(L[x[0]:x[1]]) - b
        dn = sum(1 for j in range(x[0], x[1]) if L[j] > g) / max(1, x[1] - x[0])
        if pk > 0.9 or (not rt and dn >= 0.7):
            if rt:
                u = B[0][0]
            else:
                s = R(S, g, x[0], x[1])
                f = s[0] if s else B[0]
                l = B[-1]
                u = l[0] if m(L[l[0]:l[1]]) - m(L[f[0]:f[0] + 6]) > 0.5 else f[0]
            if n - u >= 7 and t[-1] - t[u] >= 14 and u >= 6 and t[u] - t[0] >= 10:
                y = m(S[-5:])
                p = max(S[u:])
                d = (b + y) / 2
                w = -1
                for i in range(u, n):
                    if S[i] > d:
                        w = i
                        break
                c = sum(1 for j in range(u, n) if S[j] > y + 0.26)
                if y - b < 0.15:
                    return ('spike_recovery' if p - b > 0.9 and c >= 5
                            else 'no_change'), t[u]
                if c >= 5 and y - b < 0.5:
                    return 'spike_recovery', t[u]
                if w >= 0 and w - u > 5:
                    return 'sustained_rise', t[u]
                return 'step_stable', t[u]
            if n - u <= 7 and n >= 3 and m(S[-3:]) - b > 0.7:
                return 'insufficient_data', None
            return 'no_change', None
    return None

def C(t, v):
    n = len(v)
    L = [math.log(x) for x in v]
    s = sorted(L)
    g = 0.0
    bi = -1
    for i in range(min(n // 2, n - 1)):
        d = s[i + 1] - s[i]
        if d > g:
            g, bi = d, i
    if g > 1.6 and bi >= 0:
        c = s[bi]
        k = [j for j in range(n) if L[j] > c]
        t = [t[j] for j in k]
        v = [v[j] for j in k]
        L = [L[j] for j in k]
        n = len(v)
    S = [m(L[:3]) if i == 0 else m(L[-3:]) if i == n - 1 else m(L[i - 1:i + 2])
         for i in range(n)]
    if n < 15 or t[-1] - t[0] < 14:
        return 'insufficient_data', None
    q = max(1, n // 4)
    mv = m(v)
    z = sorted(S[j] for j in range(q) if v[j] >= mv / 3)
    if len(z) < 5:
        z = sorted(S[:q])
    a = m(z)
    b = z[len(z) // 4]
    r = A(t, L, S, n, a, a + 0.14) or A(t, L, S, n, b, b + 0.14)
    if r:
        return r
    if n >= 3 and m(S[-3:]) - a > 0.7:
        return 'insufficient_data', None
    return 'no_change', None

def main():
    d = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    o = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    f = os.listdir(d)[0]
    j = json.load(open(os.path.join(d, f)))
    l, on = C(j['timestamps'], j['values'])
    open(os.path.join(o, f[:-3] + '.out'), 'w').write(
        json.dumps({'label': l, 'onset_time': on}))

if __name__ == '__main__':
    main()
