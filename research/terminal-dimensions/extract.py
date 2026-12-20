#!/usr/bin/env python3
import sys, math, time, json
from collections import defaultdict, Counter
from pathlib import Path

def primes(n):
    b=bytearray(b'\1')*(n+1); b[:2]=b'\0\0'
    for p in range(2,math.isqrt(n)+1):
        if b[p]: b[p*p::p]=b'\0'*((n-p*p)//p+1)
    return [p for p in range(2,n+1) if b[p]]

def large_rows(M,K):
    P=primes(K*M)
    small=[]; large=[]
    for m in range(1,K+1):
        for p in P:
            if p>m*M: break
            if p*p<=m*M or p<m:
                small.append((m,p));continue
            large.append({(j*p+m-1)//m:1 for j in range(1,m*M//p+1)})
    return large,small

class SignedUF:
    def __init__(self,M):
        self.parent=list(range(M+1)); self.sign=[1]*(M+1); self.size=[1]*(M+1)
    def find(self,a):
        if self.parent[a]!=a:
            b,s=self.find(self.parent[a]);self.sign[a]*=s;self.parent[a]=b
        return self.parent[a],self.sign[a]
    def kill(self,a):
        r,_=self.find(a)
        if r==0:return False
        self.parent[r]=0;return True
    def join(self,a,b,s):
        # a=s*b
        r,x=self.find(a); t,y=self.find(b); z=s*x*y
        if r==t:
            return self.kill(r) if z==-1 else False
        if r==0:return self.kill(t)
        if t==0:return self.kill(r)
        if self.size[r]>self.size[t]: r,t=t,r
        self.parent[r]=t;self.sign[r]=z;self.size[t]+=self.size[r]
        return True

def normalize(row):
    if not row:return ()
    g=math.gcd(*row.values())
    a=min(row)
    if row[a]<0:g=-g
    return tuple((k,v//g) for k,v in sorted(row.items()))

def compressed(M,K,count=True):
    rows,small=large_rows(M,K);uf=SignedUF(M)
    orig=len(rows)
    print('large rows',orig,'small',len(small),flush=True)
    while True:
        changed=0; remaining=set()
        for row in rows:
            r=defaultdict(int)
            for a,v in row.items():
                b,s=uf.find(a)
                if b:r[b]+=s*v
            r={a:v for a,v in r.items() if v}
            if len(r)==1:
                changed+=uf.kill(next(iter(r)))
            elif len(r)==2 and len(set(map(abs,r.values())))==1:
                (a,x),(b,y)=r.items();changed+=uf.join(a,b,-1 if x==y else 1)
            elif r:
                remaining.add(normalize(r))
        rows=[dict(t) for t in sorted(remaining)]
        print('pass',changed,'residual',len(rows),flush=True)
        if not changed:break
    mapping=[uf.find(x) for x in range(M+1)]
    roots=sorted({b for b,s in mapping if b})
    print('signed rank',M-len(roots),'remaining cols',len(roots),'residual',len(rows),'bound',M-len(roots)+len(rows)+len(small)+1+count,flush=True)
    # exact first-difference of small-prime valuations, using prime powers
    for m,p in small:
        r=defaultdict(int);q=p
        while q<=m*M:
            for j in range(1,m*M//q+1):
                b,s=mapping[(j*q+m-1)//m]
                if b:r[b]+=s
            q*=p
        rows.append({a:v for a,v in r.items() if v})
    r=defaultdict(int)
    for b,s in mapping[1:]:
        if b:r[b]+=s
    rows.append({a:v for a,v in r.items() if v})
    if count:
        b,s=mapping[1]
        if b:rows.append({b:s})
    rows=[dict(t) for t in sorted({normalize(r) for r in rows if r})]
    return rows,roots,mapping

if __name__=='__main__':
    M=int(sys.argv[1]) if len(sys.argv)>1 else 26000
    different="--different" in sys.argv
    rows,roots,mapping=compressed(M,5,not different)
    print('final rows',len(rows), 'sizes',Counter(len(r) for r in rows).most_common(12),flush=True)
    Path(f'compressed_{M}'+('_any' if different else '')+'.json').write_text(json.dumps([rows,roots,mapping],separators=(',',':')))
