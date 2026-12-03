"""Side measurements on the original pmass and identical target rows. No model calls."""
import numpy as np
def suffix_classes(seq,front,trans):
    prev=3;labels=[]
    for i,w in enumerate(seq):
        if i>=front:labels.append(prev)
        new=trans[w]
        if new>=0:prev=new
    return np.asarray(labels,dtype=np.int8)
def accumulate(totals,counts,labels,probabilities):
    assert labels.shape==probabilities.shape
    totals+=np.bincount(labels,weights=probabilities,minlength=4)
    counts+=np.bincount(labels,minlength=4)
def verify(mass,n,totals,counts):
    assert int(counts.sum())==n and abs(totals.sum()-mass)<=1e-8*max(1.,mass)
    assert np.all((totals>=0)&(totals<=counts+1e-10))
