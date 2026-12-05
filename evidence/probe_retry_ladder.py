import re, sys
exec(open("probe_markers.py").read().split('print(f"{\'style')[0])
def seg_ok(style, s, code):
    k=len(re.findall(r"\{\d\}", s)); mk=STYLES[style]
    o=mt([re.sub(r"\{(\d)\}", lambda m: mk(int(m.group(1))), s)], LANGS[code])[0]
    return all(o.count(mk(i))==1 for i in range(k)), o
fails=0; rescued={}
for code in LANGS:
    for s in SENTS:
        ok,o=seg_ok("[0]",s,code)
        if ok: continue
        fails+=1; print("FAIL [0]", code, "|", s, "->", o)
        for alt in ["ZZ0ZZ","XTOK0X","{0}"]:
            ok2,o2=seg_ok(alt,s,code)
            print("   retry", alt, "OK" if ok2 else "fail", "->", o2)
            if ok2: rescued[(code,s)]=alt; break
print(f"\n[0] failed on {fails} segments; rescued by an alternative marker: {len(rescued)}")
