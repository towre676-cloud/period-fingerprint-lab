"""Exact dimensions for K=4 and K=5. Python 3.10+. Add --ranks with python-flint."""
import json, gzip, sys, math, itertools, argparse
from pathlib import Path
from fractions import Fraction as F
from functools import reduce
root=Path(__file__).resolve().parent
if not __debug__: raise SystemExit("Run without -O")
def read(d): return {int(k):int(v) for k,v in d.items()}
def det(A):
    if len(A)==1:return A[0][0]
    return sum((-1)**j*x*det([r[:j]+r[j+1:] for r in A[1:]]) for j,x in enumerate(A[0]) if x)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def trans(A):return [list(t) for t in zip(*A)]
def times(A,B):
    T=trans(B)
    return [[dot(x,y) for y in T] for x in A]
def sgn(x):return int(x>0)-int(x<0)
def size(v):return sum(map(abs,v))
def inverse(A):
    n=len(A);d=det(A);assert d
    if n==1:return [[F(1,d)]]
    return [[F((-1)**(i+j)*det([r[:i]+r[i+1:] for r in A[:j]+A[j+1:]]),d) for j in range(n)]for i in range(n)]
def identity(n):return [[int(i==j)for j in range(n)]for i in range(n)]
def prime_sieve(n):
    a=list(range(n+1))
    for p in range(2,math.isqrt(n)+1):
        if a[p]==p:
            for j in range(p*p,n+1,p):
                if a[j]==j:a[j]=p
    return a
spf=prime_sieve(6*26000)
def valuations(d,K,check_next=True):
    assert d and min(d)>0 and not sum(i*x for i,x in d.items())
    m=max(d);tail=[0]*(m+2)
    for i in range(m,0,-1):tail[i]=tail[i+1]+d.get(i,0)
    for k in range(1,K+1+int(check_next)):
        V={}
        for a in range(2,m*k+1):
            c=tail[(a+k-1)//k]
            if c:
                v=a
                while v>1:
                    p=spf[v];v//=p;V[p]=V.get(p,0)+c
        z=sum(x!=0 for x in V.values())
        if k<=K:assert z==0
        else:assert z>0;return z
def result(d,K,equal,cap):
    d={k:v for k,v in d.items()if v}
    assert cap==max(d)
    if d[min(d)]<0:d={k:-v for k,v in d.items()}
    assert (sum(d.values())==0)==equal and math.gcd(*d.values())==1
    nz=valuations(d,K)
    cnt=[];pairs=[]
    for s in [1,-1]:
        n=sum(max(0,s*v)for v in d.values())
        cnt.append(str(n-1))
        j=min(i for i in d if min(s*d[i],s*d.get(i+1,0))>=2*cap)
        pairs.append([j,j+1])
    return dict(K=K,equal_dimension_required=equal,weight=cap,dimensions=cnt,heavy_pairs=pairs,
        total_weight=str(sum(k*v for k,v in d.items()if v>0)),support=len(d),next_valuation_differences=nz)
def optimize(rows):
    n=len(rows)
    A=times([[sgn(x) for x in r]for r in rows],trans(rows))
    V=inverse(A);assert times(A,V)==identity(n)
    upper=min(map(size,rows))
    lim=[math.floor(upper*size(row))for row in V]
    winners=[];best=upper;tested=0
    for x in itertools.product(*(range(-v,v+1) for v in lim)):
        if next((j for j in x if j),0)<=0:continue
        if max(abs(dot(a,x))for a in A)>upper:continue
        tested+=1
        y=times([x],rows)[0];v=size(y)
        if v<best:best=v;winners=[]
        if v==best:winners.append((x,y))
    assert len(winners)==1
    x,y=winners[0]
    return y,{'limits':lim,'box_size':math.prod(2*t+1 for t in lim),'tested_after_sign_cuts':tested,'minimizer':x}
def ranks():
    from flint import nmod_mat
    from extract import compressed
    for K,M,count,target in [(4,1691,False,1691),(4,1711,True,1711),(5,25808,False,25808),(5,25876,True,25876),(5,26000,True,25994)]:
        r,k,_=compressed(M,K,count)
        col={a:i for i,a in enumerate(k)}
        B=[[0]*len(k) for _ in r];p=2147483647
        for j,row in enumerate(r):
            for a,x in row.items():B[j][col[a]]=x%p
        rank=nmod_mat(B,p).rank()
        assert M-len(k)+rank==target
        print('K, cap, equal-count, residual rank/columns, total rank lower bound',K,M,count,rank,len(k),target,flush=True)
def run():
    data=json.loads(gzip.decompress((root/'weights.json.gz').read_bytes()))
    C=json.loads((root/'changes.json').read_text())
    report=[]
    for key,k,e,m in [('four_free',4,False,1692),('four_equal',4,True,1712),('five_free',5,False,25809)]:
        report.append(result(read(data[key]),k,e,m))
    rows=[read(x)for x in data['five_basis']]
    for r in rows:
        assert sum(r.values())==0 and max(r)<=26000
        valuations(r,5,False)
    keys=sorted(set().union(*rows))
    B=[[r.get(j,0)for j in keys]for r in rows];assert len(B)==6
    # Seven minors of the first seven occupied columns already have gcd 1.
    W=[v[:7] for v in B]
    assert math.gcd(*(det([r[:i]+r[i+1:]for r in W]) for i in range(7)))==1
    low=[25877,25910,25964,25972,25974,25983]
    for n,(a,b) in enumerate(zip(low, [k-1 for k in low[1:]]+[26000]),1):
        T=[list(map(int,r))for r in C[str(b)]]
        assert len(T)==6 and abs(det(T))==1
        E=times(T,B)
        if n<6:
            sel=[keys.index(k) for k in low[n:]]
            assert det([[r[j]for j in sel]for r in E[:6-n]])!=0
        active=E[6-n:]
        assert all(not any(x for k,x in zip(keys,r) if k>a)for r in active)
        y,info=optimize(active)
        z=result(dict(zip(keys,y)),5,True,a)
        z.update(info);z['through_cap']=b;z['rank']=n
        report.append(z)
    print(json.dumps(report,indent=2))
if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--ranks',action='store_true')
    if arg.parse_args().ranks:ranks()
    else:run()
