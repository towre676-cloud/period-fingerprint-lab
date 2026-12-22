"""Reference-free exact affine decoding of the cap-26000 period panel."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
import math
import numpy as np
from . import panel, period
M=panel.M
P=1000003
PRIMES=tuple(panel.PRIMES)


def require(ok, why):
    if not ok: raise ValueError(why)


def number(v):
    if type(v) is int: return v
    require(type(v) is str and len(v)<=4096 and
            (v=="0" or v.lstrip("-").isdigit() and not v.lstrip("-").startswith("0")
             and v.count("-")<=1 and ("-" not in v or v.startswith("-"))),
            "integer required")
    return int(v)


def read_weights(data):
    require(type(data) is dict,"weight mapping required")
    out={}
    for a,c in data.items():
        n,z=number(a),number(c)
        require(1<=n<=M and z>0 and n not in out,"invalid multiplicity")
        out[n]=z
    return out


@lru_cache(maxsize=1)
def table():
    return panel._table(False)


def tail(weights):
    y=[0]*(M+1)
    for a in range(M,0,-1):
        y[a]=weights.get(a,0)+(y[a+1] if a<M else 0)
    return y


def encode(weights,cardinality=False):
    """Input multiplicity map; output compact trusted denominator valuations."""
    x=read_weights(weights)
    y=tail(x)
    t=table()
    base={}
    for (m,p),row in t.items():
        if m<=5:
            v=sum(c*y[a] for a,c in row.items())
            if v: base[f"{m}:{p}"]=str(v)
    result=dict(total=str(sum(y)),prefix=base,
                readings={str(p):str(sum(c*y[a] for a,c in t[6,p].items())) for p in PRIMES})
    if cardinality:result["cardinality"]=str(y[1])
    return result


class Affine:
    """y_a = sign[a]*y_parent[a] + offset[a]; y_0=0."""
    def __init__(self):
        self.parent=list(range(M+1)); self.sign=[1]*(M+1)
        self.offset=[0]*(M+1); self.size=[1]*(M+1)
    def find(self,a):
        if self.parent[a]!=a:
            r,s,o=self.find(self.parent[a])
            self.offset[a]+=self.sign[a]*o
            self.sign[a]*=s
            self.parent[a]=r
        return self.parent[a],self.sign[a],self.offset[a]
    def fix(self,a,z):
        r,s,o=self.find(a)
        if not r:
            require(o==z,"inconsistent singleton")
            return False
        self.parent[r]=0; self.offset[r]=s*(z-o); self.sign[r]=1
        return True
    def link(self,a,b,s,z):
        # y_a = s*y_b+z
        r,x,u=self.find(a); t,y,v=self.find(b)
        w=s*x*y; q=x*(s*v+z-u)
        if r==t:
            if w==1:
                require(q==0,"inconsistent cycle")
                return False
            require(q%2==0,"nonintegral cycle")
            return self.fix(r,q//2)
        if not r:return self.fix(t,-w*q)
        if not t:return self.fix(r,q)
        if self.size[r]>self.size[t]:
            r,t=t,r; q=-w*q
        self.parent[r]=t; self.sign[r]=w; self.offset[r]=q; self.size[t]+=self.size[r]
        return True


def pull(row,rhs,find):
    cs=defaultdict(int)
    for a,c in row.items():
        b,s,o=find(a); rhs-=c*o
        if b:cs[b]+=s*c
    return {a:c for a,c in cs.items() if c},rhs


def norm(row,rhs):
    if not row:
        require(rhs==0,"inconsistent affine equation")
        return (),0
    g=math.gcd(*row.values())
    if row[min(row)]<0:g=-g
    require(rhs%g==0,"nonintegral affine row")
    return tuple(sorted((a,c//g) for a,c in row.items())),rhs//g


def put(dst,key,val):
    if key in dst:require(dst[key]==val,"inconsistent duplicate row")
    if key:dst[key]=val


def compress(trusted,H):
    t=table(); uf=Affine()
    original=[(row,trusted.get((m,p),0)) for (m,p),row in sorted(t.items()) if m<=5]
    large=[(row,trusted.get((m,p),0)) for (m,p),row in sorted(t.items())
           if m<=5 and p*p>m*M and p>=m]
    while True:
        changed=False; remain={}
        for row,rhs in large:
            r,z=pull(row,rhs,uf.find)
            if len(r)==1:
                (a,c),=r.items();require(z%c==0,"nonintegral singleton")
                changed|=uf.fix(a,z//c)
            elif len(r)==2 and len(set(map(abs,r.values())))==1:
                (a,c),(b,d)=r.items();require(z%c==0,"nonintegral pair")
                changed|=uf.link(a,b,-d//c,z//c)
            else:
                key,val=norm(r,z);put(remain,key,val)
        large=[(dict(k),v) for k,v in sorted(remain.items())]
        if not changed:break
    mapping=[uf.find(a) for a in range(M+1)]
    roots=sorted({r for r,s,o in mapping if r})
    result={}
    for row,b in original+[({a:1 for a in range(1,M+1)},H)]:
        r,z=pull(row,b,mapping.__getitem__);key,val=norm(r,z);put(result,key,val)
    rows,rhs=zip(*[(dict(k),v) for k,v in sorted(result.items())])
    require((len(rows),len(roots))==(2997,2999),"unexpected affine reduction")
    return rows,list(rhs),roots,mapping


class Factor:
    """Reusable modular triangularization, including RHS operations."""
    def __init__(self,rows,roots):
        p=P; freq=Counter(j for row in rows for j in row)
        self.order=sorted(roots,key=lambda j:(freq[j],j))
        self.index={j:i for i,j in enumerate(self.order)}
        self.roworder=sorted(range(len(rows)),key=lambda i:len(rows[i]))
        self.rows=rows
        n=len(roots); A=np.zeros((len(rows),n),dtype=np.int64)
        for i,ri in enumerate(self.roworder):
            for j,c in rows[ri].items():A[i,self.index[j]]=c%p
        piv=[];ops=[]
        for j in range(n):
            k=len(piv); nz=np.flatnonzero(A[k:,j])+k
            if not len(nz):continue
            z=int(nz[0])
            if z!=k:A[[k,z]]=A[[z,k]]
            inv=pow(int(A[k,j]),-1,p); A[k,j:]=A[k,j:]*inv%p
            rr=nz[1:]; coef=A[rr,j].copy()
            if len(rr):A[rr,j:]=(A[rr,j:]-coef[:,None]*A[k,j:])%p
            ops.append((k,z,inv,rr,coef));piv.append(j)
        require(len(piv)==2992,"rank not certified")
        self.A=A;self.piv=piv;self.ops=ops
        self.free=sorted(set(range(n))-set(piv))
        K=np.zeros((n,len(self.free)),dtype=np.int64);K[self.free]=np.eye(len(self.free),dtype=np.int64)
        for i,j in reversed(list(enumerate(piv))):K[j]=(-A[i,j+1:]@K[j+1:])%p
        self.K=K
    def solve(self,rhs):
        p=P; b=np.array([rhs[i]%p for i in self.roworder],dtype=np.int64)
        for k,z,inv,rr,coef in self.ops:
            b[k],b[z]=b[z],b[k]
            b[k]=b[k]*inv%p
            if len(rr):b[rr]=(b[rr]-coef*b[k])%p
        require(not np.any(b[len(self.piv):]),"trusted prefix inconsistent modulo lift prime")
        x=np.zeros(len(self.order),dtype=np.int64)
        for i,j in reversed(list(enumerate(self.piv))):x[j]=(b[i]-self.A[i,j+1:]@x[j+1:])%p
        return x
    def vector(self,row):
        a=np.zeros(len(self.order),dtype=np.int64)
        for j,c in row.items():a[self.index[j]]=c%P
        return a


def small_solve(A,b):
    p=P; A=np.column_stack((A,b)).copy(); n=len(b)
    for j in range(n):
        nz=np.flatnonzero(A[j:,j])+j
        require(len(nz),"singular panel subset")
        if nz[0]!=j:A[[j,nz[0]]]=A[[nz[0],j]]
        A[j]=A[j]*pow(int(A[j,j]),-1,p)%p
        f=A[:,j].copy();f[j]=0
        A=(A-f[:,None]*A[j])%p
    return A[:,-1]


def parse(request):
    require(type(request) is dict and {'total','prefix','readings'}<=request.keys()<=
            {'total','prefix','readings','cardinality','errors'}, "wrong request fields")
    H=number(request["total"]); require(H>=0,"negative total")
    require(type(request["prefix"]) is dict,"prefix mapping required")
    b={}
    for key,v in request["prefix"].items():
        require(type(key) is str and ":" in key,"invalid prefix key")
        a,p=key.split(":",1);key2=(number(a),number(p));z=number(v)
        require(key2 in table() and key2[0]<=5 and z>=0 and key2 not in b,"invalid prefix valuation")
        b[key2]=z
    card=number(request["cardinality"]) if "cardinality" in request else None
    require(card is None or 0<=card<=H,"bad cardinality")
    r=request["readings"];require(type(r) is dict and set(r)==set(map(str,PRIMES)),"13 readings required")
    vals={p:number(r[str(p)]) for p in PRIMES if r[str(p)] is not None}
    e=request.get("errors",0);require(type(e) is int and e>=0,"invalid fault budget")
    require(2*e+len(PRIMES)-len(vals)<=6+int(card is not None),"fault budget outside radius")
    return H,b,card,vals,e


def decode(request):
    H,b,card,vals,e=parse(request)
    rows,rhs,roots,mapping=compress(b,H); fac=Factor(rows,roots)
    p=P; t=table(); mandatory=[]
    if card is not None:
        mandatory=[(0,*pull({1:1},card,mapping.__getitem__))]
    observed={k:pull(t[6,k],v,mapping.__getitem__) for k,v in vals.items()}
    # Verify every seven-row minor of the combined 14-row code over the same prime.
    allrows=[pull({1:1},0,mapping.__getitem__)[0]]+[pull(t[6,q],0,mapping.__getitem__)[0] for q in PRIMES]
    small=np.array([fac.vector(r)@fac.K%p for r in allrows],dtype=np.int64)
    for ids in combinations(range(14),7):
        require(panel._nonsingular(small[list(ids)].tolist(),p,False),"panel rank failure")
    vecs={k:fac.vector(row) for k,(row,z) in observed.items()}
    for k,row,z in mandatory:vecs[k]=fac.vector(row)
    proj={k:v@fac.K%p for k,v in vecs.items()}
    remain={k:z for k,(row,z) in observed.items()}
    remain.update({k:z for k,row,z in mandatory})
    rowmap={k:row for k,(row,z) in observed.items()}
    rowmap.update({k:row for k,row,z in mandatory})
    fixed=[k for k,row,z in mandatory]; bad=set(); result=[0]*len(roots); modulus=1; rounds=0
    # Projected row supports for the exact Hensel updates.
    indexed=[[(fac.index[j],c) for j,c in row.items()] for row in rows]
    ext={k:[(fac.index[j],c) for j,c in row.items()] for k,row in rowmap.items()}
    while modulus<=H or rounds==0:
        base=fac.solve(rhs)
        residual={k:(z-int(vecs[k]@base))%p for k,z in remain.items()}
        candidates=sorted(k for k in remain if k not in fixed)
        budget=e-len(bad); solution=None
        for ids in combinations(candidates,7-len(fixed)):
            chosen=fixed+list(ids)
            alpha=small_solve(np.array([proj[k] for k in chosen]),np.array([residual[k] for k in chosen],dtype=np.int64))
            mismatch={k for k in remain if (int(proj[k]@alpha)-residual[k])%p}
            if not mismatch.intersection(fixed) and len(mismatch)<=budget:
                solution=(base+fac.K@alpha)%p; bad.update(mismatch);break
        require(solution is not None,"no compatible panel digit")
        digit=list(map(int,solution))
        for j,z in enumerate(digit):result[j]+=modulus*z
        def update(row,z):
            w=z-sum(c*digit[i] for i,c in row)
            require(w%p==0,"invalid Hensel residual")
            return w//p
        rhs=[update(row,z) for row,z in zip(indexed,rhs)]
        remain={k:update(ext[k],z) for k,z in remain.items() if k not in bad}
        modulus*=p;rounds+=1
    y=[(s*result[fac.index[r]] if r else 0)+o for r,s,o in mapping]
    require(all(y[a]>=0 for a in range(1,M+1)),"negative tail")
    x={str(a):str(y[a]-(y[a+1] if a<M else 0)) for a in range(1,M+1)
       if y[a]!=(y[a+1] if a<M else 0)}
    check=verify(request,x)
    return dict(weights=x,corrected=check["corrected"],faults=check["faults"],digits=rounds,
                modulus=str(modulus))


def verify(request,weights):
    """Independently recompute prefix by factoring every integer in each interval."""
    H,b,card,vals,e=parse(request);x=read_weights(weights)
    y=tail(x);require(sum(y)==H and (card is None or y[1]==card),"trusted total/count mismatch")
    spf=period._spf(6*M)
    for m in range(1,6):
        actual=dict(period._factor(y,m,spf))
        expected={p:z for (k,p),z in b.items() if k==m and z}
        require(actual==expected,"trusted prefix mismatch")
    actual=dict(period._factor(y,6,spf))
    corrected={str(p):str(actual.get(p,0)) for p in PRIMES}
    bad=[p for p,v in vals.items() if actual.get(p,0)!=v]
    require(len(bad)<=e,"decoded multiset outside declared radius")
    return dict(corrected=corrected,faults=bad)
