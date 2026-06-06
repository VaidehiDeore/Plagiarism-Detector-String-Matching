import hashlib, math, re
from collections import Counter

def normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s.]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def split_sentences(text: str):
    raw = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [s.strip() for s in raw if len(s.strip()) > 8]

def tokenize(text: str):
    return re.findall(r"[a-z0-9]+", normalize(text))

def naive_search(text, pattern):
    if not text or not pattern or len(pattern) > len(text): return []
    out=[]
    for i in range(len(text)-len(pattern)+1):
        if text[i:i+len(pattern)] == pattern: out.append(i)
    return out

def build_lps(pattern):
    lps=[0]*len(pattern); j=0
    for i in range(1,len(pattern)):
        while j>0 and pattern[i]!=pattern[j]: j=lps[j-1]
        if pattern[i]==pattern[j]:
            j+=1; lps[i]=j
    return lps

def kmp_search(text, pattern):
    if not text or not pattern or len(pattern)>len(text): return []
    lps=build_lps(pattern); res=[]; j=0
    for i,ch in enumerate(text):
        while j>0 and ch!=pattern[j]: j=lps[j-1]
        if ch==pattern[j]:
            j+=1
            if j==len(pattern):
                res.append(i-j+1); j=lps[j-1]
    return res

def rabin_karp_windows(text, ref, w=40, base=257, mod=1000000007):
    if len(text)<w or len(ref)<w: return []
    power = pow(base, w-1, mod)
    def initial(s):
        h=0
        for ch in s[:w]: h=(h*base+ord(ch))%mod
        return h
    ref_hashes={}
    hr=initial(ref); ref_hashes.setdefault(hr,[]).append(0)
    for i in range(w,len(ref)):
        hr=(hr - ord(ref[i-w])*power) % mod
        hr=(hr*base + ord(ref[i])) % mod
        ref_hashes.setdefault(hr,[]).append(i-w+1)
    ht=initial(text); out=[]
    if ht in ref_hashes:
        for j in ref_hashes[ht]:
            if text[:w]==ref[j:j+w]: out.append((0,j,w))
    for i in range(w,len(text)):
        ht=(ht - ord(text[i-w])*power) % mod
        ht=(ht*base + ord(text[i])) % mod
        if ht in ref_hashes:
            start=i-w+1
            for j in ref_hashes[ht]:
                if text[start:start+w]==ref[j:j+w]: out.append((start,j,w))
    return out

def shingles(tokens, k=5):
    return {" ".join(tokens[i:i+k]) for i in range(max(0,len(tokens)-k+1))}

def hash_shingle(s):
    return int(hashlib.blake2b(s.encode('utf-8'), digest_size=8).hexdigest(), 16)

def winnow(text, k=5, t=9):
    toks=tokenize(text)
    hashed=[]
    for i in range(max(0, len(toks)-k+1)):
        sh=" ".join(toks[i:i+k])
        hashed.append((i, hash_shingle(sh), sh))
    if not hashed: return []
    window=max(1,t-k+1); picks=[]; last=None
    for i in range(0, max(1, len(hashed)-window+1)):
        part=hashed[i:i+window]
        chosen=min(part, key=lambda x:x[1])
        if chosen[:2] != last:
            picks.append(chosen); last=chosen[:2]
    return picks

def jaccard(a,b):
    return len(a & b) / max(1, len(a | b))

def tfidf_cosine(a_text,b_text):
    docs=[tokenize(a_text), tokenize(b_text)]
    vocab=sorted(set(docs[0]) | set(docs[1]))
    if not vocab: return 0.0
    def vec(tokens):
        c=Counter(tokens); n=len(tokens) or 1; vals=[]
        for term in vocab:
            tf=c[term]/n
            df=sum(1 for d in docs if term in d)
            idf=math.log((1+2)/(1+df))+1
            vals.append(tf*idf)
        return vals
    v1,v2=vec(docs[0]),vec(docs[1])
    dot=sum(x*y for x,y in zip(v1,v2))
    n1=math.sqrt(sum(x*x for x in v1)); n2=math.sqrt(sum(y*y for y in v2))
    return dot/max(1e-9,n1*n2)

def risk(score):
    if score >= 75: return 'HIGH'
    if score >= 45: return 'MEDIUM'
    return 'LOW'

def analyze_texts(original_raw, submitted_raw):
    original=normalize(original_raw); submitted=normalize(submitted_raw)
    orig_sents=split_sentences(original_raw)
    sub_sents=split_sentences(submitted_raw)
    matched=[]; exact=0; near=0
    for s in sub_sents:
        ns=normalize(s)
        if len(ns)<12: continue
        if kmp_search(original, ns):
            exact += 1; matched.append(s.strip())
        else:
            st=shingles(tokenize(ns),3)
            best=0
            for os in orig_sents:
                best=max(best, jaccard(st, shingles(tokenize(os),3)))
            if best >= 0.42:
                near += 1; matched.append(s.strip())
    rk = rabin_karp_windows(submitted, original, w=35)
    tok_o, tok_s = tokenize(original), tokenize(submitted)
    jac = jaccard(shingles(tok_o,4), shingles(tok_s,4))
    tfidf = tfidf_cosine(original, submitted)
    w1={h for _,h,_ in winnow(original)}; w2={h for _,h,_ in winnow(submitted)}
    win = jaccard(w1,w2)
    exact_cov = min(1.0, (exact + len(rk)*0.15) / max(1, len(sub_sents)))
    near_score = min(1.0, near / max(1, len(sub_sents)))
    overall = round(100*(0.34*exact_cov + 0.20*near_score + 0.18*jac + 0.18*tfidf + 0.10*win))
    terms=[]
    for p in matched[:35]:
        words=tokenize(p)
        if len(words)>=4: terms.append(' '.join(words[:min(8,len(words))]))
    return {
        'overall_similarity': int(overall),
        'risk_level': risk(overall),
        'scores': {
            'exact': round(exact_cov*100,2), 'near_duplicate': round(near_score*100,2),
            'jaccard': round(jac*100,2), 'tfidf_cosine': round(tfidf*100,2), 'winnowing': round(win*100,2)
        },
        'counts': {'exact_matches': exact, 'near_matches': near, 'rabin_karp_windows': len(rk), 'submitted_sentences': len(sub_sents)},
        'matched_phrases': matched[:25],
        'highlight_terms': terms[:25],
        'summary': 'Potential plagiarism detected.' if overall>=45 else 'Low similarity detected.'
    }
