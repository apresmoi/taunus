import numpy as np, sys

from collections import defaultdict, Counter
def grp(t):
    if t<'1512': return 'eng1'
    if '161418'<=t<='161522' or '161819'<=t<='161823' or '162058'<=t<='162107' : return 'out'
    if '161540'<=t<='161814' or '161957'<=t<='162050' or '162111'<=t<='162139': return 'eng2'
    if '161833'<=t<='161841': return 'frontlow'
    if '161857'<=t<='161948': return 'undF'
    if '162156'<=t<='162251': return 'out2'
    if '162255'<=t<='162457': return 'in'
    if '162510'<=t<='162531': return 'rearlow'
    return 'undR'
if __name__ == '__main__':
    n=np.load(sys.argv[1])
    deg=defaultdict(int); tot=defaultdict(int)
    for a,b,c,g in n: deg[a]+=1; deg[b]+=1; tot[a]+=int(c); tot[b]+=int(c)
    z=sorted(deg, key=lambda t: tot[t])[:25]
    print([(t,deg[t],tot[t]) for t in z])
    C=Counter(); CP=Counter()
    for a,b,c,g in n:
        k=tuple(sorted((grp(a),grp(b)))); C[k]+=int(c); CP[k]+=1
    for k in sorted(C): print(k,CP[k],C[k])
    for a,b,c,g in n:
        k={grp(a),grp(b)}
        if k in ({'frontlow','undF'},{'undF','undR'},{'undF','rearlow'},{'frontlow','undR'},{'out','frontlow'},{'out','undF'},{'eng2','undF'},{'eng1','undF'},{'rearlow','undR'},{'out','rearlow'}): print(a,b,c,g,end='; ')
