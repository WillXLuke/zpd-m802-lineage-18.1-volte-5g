import zipfile,struct,os,re
from collections import defaultdict

def uleb(d,i):
    r=0;s=0
    while True:
        x=d[i];i+=1;r|=(x&0x7f)<<s
        if not x&0x80: break
        s+=7
    return r,i

def parse_dex(data):
    if data[:4]!=b'dex\n': return {},{},{},{}
    def u16(o): return struct.unpack_from('<H',data,o)[0]
    def u32(o): return struct.unpack_from('<I',data,o)[0]
    ss,so=u32(0x38),u32(0x3c); ts,to=u32(0x40),u32(0x44); ps,po=u32(0x48),u32(0x4c)
    fs,fo=u32(0x50),u32(0x54); ms,mo=u32(0x58),u32(0x5c); cs,co=u32(0x60),u32(0x64)
    strs=[]
    for i in range(ss):
        off=u32(so+4*i); n,j=uleb(data,off); end=data.index(b'\0',j); strs.append(data[j:end].decode('utf-8','replace'))
    types=[strs[u32(to+4*i)] for i in range(ts)]
    protos=[]
    for i in range(ps):
        rt=types[u32(po+12*i+4)]; poff=u32(po+12*i+8); pl=[]
        if poff:
            sz=u32(poff); pl=[types[u16(poff+4+2*k)] for k in range(sz)]
        protos.append('('+''.join(pl)+')'+rt)
    fields=[]
    for i in range(fs):
        fields.append((types[u16(fo+8*i)], strs[u32(fo+8*i+4)], types[u16(fo+8*i+2)])) # cls,name,type
    methods=[]
    for i in range(ms):
        cls=types[u16(mo+8*i)]; pi=u16(mo+8*i+2); name=strs[u32(mo+8*i+4)]
        methods.append((cls,name,protos[pi]))
    clsdefs={}; cfields={}; cmethods={}
    for k in range(cs):
        o=co+32*k; cls=types[u32(o)]; acc=u32(o+4); sup=types[u32(o+8)] if u32(o+8)!=0xffffffff else None; cdata=u32(o+24)
        clsdefs[cls]=(acc,sup)
        if not cdata: continue
        p=cdata
        sf,p=uleb(data,p); inf,p=uleb(data,p); dm,p=uleb(data,p); vm,p=uleb(data,p)
        for count in (sf,inf):
            fidx=0
            for _ in range(count):
                d,p=uleb(data,p); facc,p=uleb(data,p); fidx+=d
                if fidx<len(fields):
                    c,n,t=fields[fidx]; cfields[(c,n,t)]=facc
        for count in (dm,vm):
            midx=0
            for _ in range(count):
                d,p=uleb(data,p); macc,p=uleb(data,p); code,p=uleb(data,p); midx+=d
                if midx<len(methods):
                    c,n,s=methods[midx]; cmethods[(c,n,s)]=macc
    return clsdefs,cfields,cmethods,{}

def parse_jar(p):
    z=zipfile.ZipFile(p); cls={}; fl={}; mt={}
    for n in z.namelist():
        if n.endswith('.dex'):
            try:
                c,f,m,_=parse_dex(z.read(n)); cls.update(c); fl.update(f); mt.update(m)
            except Exception as e: print('ERR',p,n,e)
    return cls,fl,mt

base_jars=['/home/durian/Desktop/gsi_work/framework-mtk4.jar','/home/durian/Desktop/gsi_work/ims-common-mtk3.jar','/home/durian/Desktop/gsi_work/telephony-common-mtk2.jar','/home/durian/Desktop/gsi_work/fw/ext.jar','/home/durian/Desktop/gsi_work/fw/voip-common.jar','/home/durian/Desktop/gsi_work/fw/framework-atb-backward-compatibility.jar','/home/durian/Desktop/gsi_work/mediatek-telephony-base-patched.jar','/home/durian/Desktop/mtk_tecno/mediatek-telephony-common.jar','/home/durian/Desktop/mtk_tecno/mediatek-common.jar','/home/durian/Desktop/gsi_work/mediatek-ims-common-patched.jar','/home/durian/Desktop/mtk_tecno/mediatek-ims-base.jar','/home/durian/Desktop/mtk_tecno/mediatek-telecom-common.jar']
base_cls={}; base_fl={}; base_mt={}
for p in base_jars:
    c,f,m=parse_jar(p); base_cls.update(c); base_fl.update(f); base_mt.update(m)

def pkg(x): return x[1:-1].rsplit('/',1)[0] if '/' in x[1:-1] else ''
# index nonpublic base members
nonpub_f={}; nonpub_m={}
for k,acc in base_fl.items():
    if not (acc&1): nonpub_f[k]=acc
for k,acc in base_mt.items():
    if not (acc&1): nonpub_m[k]=acc
print('base nonpub fields',len(nonpub_f),'methods',len(nonpub_m))

# collect smali dirs for vendor code
smali_dirs=[]
for root in ['/tmp/scanjars']:
    if os.path.isdir(root):
        for d in os.listdir(root):
            smali_dirs.append(os.path.join(root,d))
for d in []:
    if os.path.isdir(d): smali_dirs.append(d)
print('smali dirs',smali_dirs)

# regex for references
ref_f=re.compile(r'L([^;]+);->([A-Za-z0-9_$<>]+):([^ ;\n]+)')
ref_m=re.compile(r'L([^;]+);->([A-Za-z0-9_$<>]+)(\([^)]*\)[^ ;\n]+)')
probs=set()
for root in smali_dirs:
    for dp,dn,fn in os.walk(root):
        for f in fn:
            if not f.endswith('.smali'): continue
            path=os.path.join(dp,f)
            txt=open(path,errors='replace').read().splitlines()
            refclass=None
            for line in txt:
                if line.startswith('.class'):
                    m=re.search(r'(L[^;]+;)',line)
                    if m: refclass=m.group(1)
                    break
            if not refclass: continue
            rpkg=pkg(refclass)
            for line in txt:
                if '->' not in line or line.lstrip().startswith(('.', '#')): continue
                for m in ref_f.finditer(line):
                    decl='L'+m.group(1)+';'; name=m.group(2); typ=m.group(3)
                    # strip comment
                    typ=typ.split('#')[0].strip()
                    key=(decl,name,typ)
                    if key in nonpub_f:
                        acc=nonpub_f[key]
                        if acc & 2 and refclass != decl:
                            probs.add(('PRIVATE_FIELD',refclass,decl,name,typ,hex(acc)))
                        elif not (acc&2) and not (acc&4) and pkg(decl)!=rpkg:
                            probs.add(('PKG_FIELD',refclass,decl,name,typ,hex(acc)))
                for m in ref_m.finditer(line):
                    decl='L'+m.group(1)+';'; name=m.group(2); sig=m.group(3).split('#')[0].strip()
                    key=(decl,name,sig)
                    if key in nonpub_m:
                        acc=nonpub_m[key]
                        if acc & 2 and refclass != decl:
                            probs.add(('PRIVATE_METHOD',refclass,decl,name,sig,hex(acc)))
                        elif not (acc&2) and not (acc&4) and pkg(decl)!=rpkg:
                            probs.add(('PKG_METHOD',refclass,decl,name,sig,hex(acc)))

print('PROBLEMS',len(probs))
for p in sorted(probs): print(p)
