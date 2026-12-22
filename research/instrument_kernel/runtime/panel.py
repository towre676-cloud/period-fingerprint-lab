"""Sharp rational observation counts and erasure distances for Period Lab."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
import math
import numpy as np
from .period import _spf, _sieve

M = 26000
PRIMES = [5,7,11,13,17,19,23,29,31,37,41,43,47]
REQUEST = {"cap": M, "prefix": 5, "extra_index": 6, "max_prime": 47}
# Sorted, primitive, compressed row numbering, zero based. Each identity is
# verified over Z before using it for the dimension lower bound.
RELATIONS = [
    [[2514,-1],[2515,1],[2940,1]],
    [[0,-1],[4,1],[14,-1]],
    [[0,-1],[2,1],[20,-1]],
    [[0,-3],[7,1],[14,-1]],
    [[0,-1],[1,1],[30,-1]],
]


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def _table(checking):
    """Return the rows in y coordinates. Either threshold or factor construction."""
    table = {}
    if checking:
        spf = _spf(6*M)
        for m in range(1,7):
            for j in range(2,m*M+1):
                a,q = (j+m-1)//m,j
                while q>1:
                    p = spf[q]
                    if m<6 or p<=47:
                        key = (m,p)
                        if key not in table:
                            table[key] = {}
                        r = table[key]
                        r[a] = r.get(a,0)+1
                    q //= p
    else:
        primes = _sieve(5*M)
        for m in range(1,7):
            for p in primes:
                if p>m*M or (m==6 and p>47):
                    break
                row = defaultdict(int)
                q = p
                while q<=m*M:
                    for j in range(q,m*M+1,q):
                        row[(j+m-1)//m] += 1
                    q *= p
                table[m,p] = dict(row)
    return table


class _Signed:
    """Exact signed substitutions, with representative 0 the known zero."""
    def __init__(self,n):
        self.par = list(range(n+1))
        self.sign = [1]*(n+1)
        self.size = [1]*(n+1)

    def get(self,a):
        if self.par[a]!=a:
            b,s = self.get(self.par[a])
            self.par[a] = b
            self.sign[a] *= s
        return self.par[a],self.sign[a]

    def kill(self,a):
        r,_ = self.get(a)
        self.par[r]=0
        return r!=0

    def link(self,a,b,sign):
        r,x = self.get(a)
        t,y = self.get(b)
        z = sign*x*y
        if r==t:
            return z==-1 and self.kill(r)
        if not r or not t:
            return self.kill(r or t)
        if self.size[r]>self.size[t]:
            r,t = t,r
        self.par[r]=t
        self.sign[r]=z
        self.size[t]+=self.size[r]
        return True


def _normalize(row):
    g = math.gcd(*row.values())
    if row[min(row)]<0:
        g = -g
    return tuple((j,c//g) for j,c in sorted(row.items()))


def _pull(row,rep):
    r = defaultdict(int)
    for a,c in row.items():
        b,s = rep(a)
        if b:
            r[b] += s*c
    return {j:c for j,c in r.items() if c}


def _compress(table):
    # Reuse the archived signed-union reduction. Only exact equalities are removed.
    uf = _Signed(M)
    rows = [v for (m,p),v in sorted(table.items()) if m<=5 and p*p>m*M and p>=m]
    while True:
        changed,remaining = False,set()
        for row in rows:
            r = _pull(row,uf.get)
            if len(r)==1:
                changed |= uf.kill(next(iter(r)))
            elif len(r)==2 and len(set(map(abs,r.values())))==1:
                (a,x),(b,y)=r.items()
                changed |= uf.link(a,b,-1 if x==y else 1)
            elif r:
                remaining.add(_normalize(r))
        rows=[dict(t) for t in sorted(remaining)]
        if not changed:
            break
    mapping=[uf.get(j) for j in range(M+1)]
    roots=sorted({b for b,s in mapping if b})
    # Re-project every original row, including the rows that triggered substitutions.
    total={a:1 for a in range(1,M+1)}
    canonical=set()
    originals=[v for (m,p),v in table.items() if m<=5]+[total]
    for row in originals:
        r=_pull(row,mapping.__getitem__)
        if r:
            canonical.add(_normalize(r))
    rows=[dict(t) for t in sorted(canonical)]
    # Check the two exceptional primes by an unreduced identity.
    for p in (2,3):
        j=6//p
        require(all(table[6,p].get(i,0)==j+table[j,p].get(i,0) for i in total),
                "Legendre reduction failed")
    probes=[{1:1}]+[table[6,p] for p in PRIMES]
    return rows,roots,[_pull(r,mapping.__getitem__) for r in probes]


def _dependencies(rows):
    for rel in RELATIONS:
        out=defaultdict(int)
        for index,c in rel:
            for j,u in rows[index].items():
                out[j]+=c*u
        require(not any(out.values()),"invalid integer relation")
    freq=Counter(i for rel in RELATIONS for i,c in rel)
    require(all(any(freq[i]==1 and c for i,c in r) for r in RELATIONS),
            "missing private coordinate of a relation")


def _kernel(rows,roots,p,reverse=False):
    """Modular elimination. All dense arrays use signed 64-bit integers."""
    require(2<=p<=1000003 and all(p%d for d in range(2,math.isqrt(p)+1)),"invalid prime")
    require(len(roots)<=3000 and all(abs(c)<=10**9 for r in rows for c in r.values()),
            "arithmetic bound exceeded")
    freq=Counter(j for r in rows for j in r)
    order=sorted(roots,key=lambda j:(freq[j],-j if reverse else j))
    col={j:i for i,j in enumerate(order)}
    m,n=len(rows),len(roots)
    A=np.zeros((m,n),dtype=np.int64)
    for i,r in enumerate(sorted(rows,key=len)):
        for j,c in r.items():
            A[i,col[j]]=c%p
    piv=[]
    for j in range(n):
        k=len(piv)
        nz=np.flatnonzero(A[k:,j])+k
        if not len(nz):
            continue
        if nz[0]!=k:
            A[[k,nz[0]]]=A[[nz[0],k]]
        A[k,j:]=(A[k,j:]*pow(int(A[k,j]),-1,p))%p
        rr=nz[1:]
        if len(rr):
            A[rr,j:]=(A[rr,j:]-A[rr,j,None]*A[k,j:])%p
        piv.append(j)
    free=sorted(set(range(n))-set(piv))
    X=np.zeros((n,len(free)),dtype=np.int64)
    X[free]=np.eye(len(free),dtype=np.int64)
    for i,j in reversed(list(enumerate(piv))):
        X[j]=(-A[i,j+1:]@X[j+1:])%p
    return dict(zip(order,X.tolist())),len(piv)


def _restrict(rows,basis,p):
    return [[sum(c*basis[j][h] for j,c in r.items())%p for h in range(7)] for r in rows]


def _nonsingular(rows,p,checking):
    # Two minor checks, with Python integers. The second uses fraction-free Bareiss.
    a=[list(r) for r in rows]
    prev=1
    for j in range(7):
        h=next((i for i in range(j,7) if a[i][j]%p),None)
        if h is None:
            return False
        a[j],a[h]=a[h],a[j]
        pivot=a[j][j]
        for i in range(j+1,7):
            for k in range(j+1,7):
                v=pivot*a[i][k]-a[i][j]*a[j][k]
                if checking:
                    require(v%prev==0,"Bareiss division failed")
                    a[i][k]=v//prev
                else:
                    a[i][k]=v%p
        prev=pivot
    return True


def _run(request,checking):
    require(type(request) is dict and request==REQUEST and all(type(v) is int for v in request.values()),
            "fixed cap and observation family required")
    rows,roots,probes=_compress(_table(checking))
    require((len(rows),len(roots))==(2997,2999),"unexpected reduction size")
    _dependencies(rows)
    p=1000003 if checking else 10007
    basis,rank=_kernel(rows,roots,p,checking)
    require(rank==len(rows)-len(RELATIONS)==2992,"rank did not close")
    require(all(not any(r) for r in _restrict(rows,basis,p)),"bad modular kernel")
    panel=_restrict(probes,basis,p)
    count=0
    for sub in combinations(panel,7):
        require(_nonsingular(sub,p,checking),"minor inconclusive")
        count+=1
    canonical=json.dumps([sorted(r.items()) for r in rows],separators=(',',':')).encode()
    return dict(schema="panel/1",cap=M,primes=PRIMES.copy(),redundant=[2,3],
                system_sha256=sha256(canonical).hexdigest(),normalized_rows=len(rows),
                variables=len(roots),integer_dependencies=json.loads(json.dumps(RELATIONS)),
                reduced_rank=rank,rank=M-len(roots)+rank,seven_minors=count,
                unrestricted=dict(required=7,distance=7),equal_cardinality=dict(required=6,distance=8))


def build(request):
    return _run(request,False)


def verify(request,result):
    expected=_run(request,True)
    require(json.dumps(result,sort_keys=True)==json.dumps(expected,sort_keys=True),"panel mismatch")


def examples():
    return {"period-optimal-panel":dict(REQUEST)}
