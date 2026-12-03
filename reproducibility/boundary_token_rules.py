"""Operational token boundaries. Each class is determined before sampling its target."""
R12 = frozenset([14190,13824,3983,1988,92014,38478,80022,88190,11209,4354,52592,33763])
KIND = ('body','line','stop','initial')

def table(tokenizer):
    # GPT-2 byte alphabet in both bound ByteLevel BPE tokenizers.
    plain = list(range(33,127)) + list(range(161,173)) + list(range(174,256))
    rest = [b for b in range(256) if b not in plain]
    inverse = dict(zip([chr(b) for b in plain]+[chr(256+i) for i in range(len(rest))], plain+rest))
    vocab = tokenizer['model']['vocab']
    pieces = {i: bytes(inverse[x] for x in s) for s,i in vocab.items()}
    pieces.update((r['id'],r['content'].encode()) for r in tokenizer['added_tokens'])
    names = {w for w in ('Wait','But','Hmm','However','Alternatively','Actually')}
    assert {pieces[i] for i in R12} == {p+w.encode() for w in names for p in (b'',b' ')}
    return pieces

def transitions(pieces):
    # A suffix consisting solely of horizontal space preserves the previous state.
    tr={}
    for i,s in pieces.items():
        core=s.rstrip(b' \r\t\n')
        trailing=s[len(core):]
        if b'\n' in trailing: state=1
        elif not core: state=-1
        elif core.endswith((b'.',b'?',b'!')):state=2
        else:state=0
        tr[i]=(state,bool(core))
    return tr

def measure(ids, tr):
    state=3
    opp=[0]*4;hits=[0]*4;lex=[0]*4;prefix=0
    # All query opportunities include rows whose sampled token is whitespace.
    # Lex counts separately count non-white targets to describe observed segment starts.
    for pos,i in enumerate(ids):
        opp[state]+=1
        ns,content=tr[i]
        lex[state]+=content
        if i in R12:
            hits[state]+=1
            if pos<1024: prefix+=1
        if ns>=0:state=ns
    return dict(rows=opp,hits=hits,lex=lex,prefix1024=prefix)

def states(ids,tr):
    now=3;out=[]
    for i in ids:
        out.append(now)
        after=tr[i][0]
        if after>=0:now=after
    return out
