import os, re, sys

def patch_dir(root, field_specs=(), method_specs=()):
    moved=set()
    fmap={(f,n,t):sp for (sp,f,n,t) in field_specs}
    mmap={(f,n,s):sp for (sp,f,n,s) in method_specs}
    # apply field/method modifier changes
    for (f,n,t),sp in fmap.items():
        path=os.path.join(root,sp)
        if not os.path.exists(path): print('MISSING',path); continue
        lines=open(path).read().splitlines(); ch=0
        for i,line in enumerate(lines):
            if line.startswith('.field '):
                toks=line.split(); desc_idx=None
                for j,tk in enumerate(toks[1:],1):
                    if ':' in tk and '=' not in tk.split(':')[0]:
                        desc_idx=j; break
                if desc_idx is None: continue
                desc=toks[desc_idx]; name,typ=desc.split(':',1)
                if name==n and typ==t:
                    mods=[x for x in toks[1:desc_idx] if x not in ('private','protected','public')]
                    lines[i]=' '.join(['.field','public']+mods+toks[desc_idx:]); ch+=1
        if ch: open(path,'w').write('\n'.join(lines)+'\n')
        print('field',sp,f,n,ch)
    for (f,n,s),sp in mmap.items():
        path=os.path.join(root,sp)
        if not os.path.exists(path): print('MISSING',path); continue
        lines=open(path).read().splitlines(); ch=0
        for i,line in enumerate(lines):
            if line.startswith('.method '):
                toks=line.split(); desc_idx=None
                for j,tk in enumerate(toks[1:],1):
                    if '(' in tk:
                        desc_idx=j; break
                if desc_idx is None: continue
                desc=toks[desc_idx]; name=desc.split('(',1)[0]; sig=desc[len(name):]
                if name==n and sig==s:
                    mods=toks[1:desc_idx]
                    is_priv='private' in mods; is_static='static' in mods
                    if is_priv and not is_static and not name.startswith('<'):
                        moved.add((f,name,s))
                    mods=[x for x in mods if x not in ('private','protected','public')]
                    lines[i]=' '.join(['.method','public']+mods+toks[desc_idx:]); ch+=1
        if ch: open(path,'w').write('\n'.join(lines)+'\n')
        print('method',sp,n,s,ch)
    # fix invoke-direct callers for moved methods in entire dir
    if moved:
        targets=[f"L{f}->{n}{s}" for (f,n,s) in moved]
        fixed=0
        for dp,dn,fn in os.walk(root):
            for fnm in fn:
                if not fnm.endswith('.smali'): continue
                p=os.path.join(dp,fnm); lines=open(p).read().splitlines(); ch=False
                for i,line in enumerate(lines):
                    st=line.lstrip()
                    if st.startswith('invoke-direct'):
                        for target in targets:
                            if target in line:
                                lines[i]=line.replace('invoke-direct','invoke-virtual',1); ch=True; fixed+=1; break
                if ch: open(p,'w').write('\n'.join(lines)+'\n')
        print('fixed invoke-direct',fixed,'targets',targets)

fw2='/tmp/fw2s'; fw3='/tmp/fw3s2'; fw4='/tmp/fw4s2'; ims='/tmp/imschk'
patch_dir(fw2, method_specs=[
 ('android/telecom/Connection$Listener.smali','android/telecom/Connection$Listener','<init>','()V'),
 ('android/telecom/ConnectionServiceAdapter.smali','android/telecom/ConnectionServiceAdapter','handleCreateConnectionComplete','(Ljava/lang/String;Landroid/telecom/ConnectionRequest;Landroid/telecom/ParcelableConnection;)V'),
 ('android/telecom/ConnectionServiceAdapter.smali','android/telecom/ConnectionServiceAdapter','setConferenceableConnections','(Ljava/lang/String;Ljava/util/List;)V'),
 ('android/telecom/Conference.smali','android/telecom/Conference','fireOnConferenceableConnectionsChanged','()V'),
])
patch_dir(fw3, method_specs=[
 ('android/telephony/data/ApnSetting$Builder.smali','android/telephony/data/ApnSetting$Builder','setId','(I)Landroid/telephony/data/ApnSetting$Builder;'),
 ('android/telephony/data/ApnSetting.smali','android/telephony/data/ApnSetting','<init>','(Landroid/telephony/data/ApnSetting$Builder;)V'),
 ('android/telephony/data/ApnSetting.smali','android/telephony/data/ApnSetting','hasApnType','(I)Z'),
 ('android/telephony/ServiceState.smali','android/telephony/ServiceState','init','()V'),
 ('android/telephony/ims/ImsCallSession$IImsCallSessionListenerProxy.smali','android/telephony/ims/ImsCallSession$IImsCallSessionListenerProxy','<init>','(Landroid/telephony/ims/ImsCallSession;)V'),
 ('com/android/internal/telephony/cdma/SmsMessage.smali','com/android/internal/telephony/cdma/SmsMessage','parsePduFromEfRecord','([B)V'),
 ('com/android/internal/telephony/gsm/SmsMessage.smali','com/android/internal/telephony/gsm/SmsMessage','parseSmsStatusReport','(Lcom/android/internal/telephony/gsm/SmsMessage$PduParser;I)V'),
 ('com/android/internal/telephony/gsm/SmsMessage.smali','com/android/internal/telephony/gsm/SmsMessage','parseSmsSubmit','(Lcom/android/internal/telephony/gsm/SmsMessage$PduParser;I)V'),
 ('com/android/internal/telephony/gsm/SmsMessage$PduParser.smali','com/android/internal/telephony/gsm/SmsMessage$PduParser','constructUserData','(ZZ)I'),
 ('com/android/internal/telephony/gsm/SmsMessage$PduParser.smali','com/android/internal/telephony/gsm/SmsMessage$PduParser','getUserData','()[B'),
 ('com/android/internal/telephony/gsm/SmsMessage$PduParser.smali','com/android/internal/telephony/gsm/SmsMessage$PduParser','getUserDataGSM7Bit','(III)Ljava/lang/String;'),
 ('com/android/internal/telephony/gsm/SmsMessage$PduParser.smali','com/android/internal/telephony/gsm/SmsMessage$PduParser','getUserDataGSM8bit','(I)Ljava/lang/String;'),
 ('com/android/internal/telephony/gsm/SmsMessage$PduParser.smali','com/android/internal/telephony/gsm/SmsMessage$PduParser','getUserDataHeader','()Lcom/android/internal/telephony/SmsHeader;'),
 ('com/android/internal/telephony/gsm/SmsMessage$PduParser.smali','com/android/internal/telephony/gsm/SmsMessage$PduParser','getUserDataKSC5601','(I)Ljava/lang/String;'),
 ('com/android/internal/telephony/gsm/SmsMessage$PduParser.smali','com/android/internal/telephony/gsm/SmsMessage$PduParser','getUserDataUCS2','(I)Ljava/lang/String;'),
])
patch_dir(fw4, field_specs=[
 ('com/google/android/mms/pdu/PduPart.smali','com/google/android/mms/pdu/PduPart','DISPOSITION_ATTACHMENT','[B'),
 ('com/google/android/mms/pdu/PduPart.smali','com/google/android/mms/pdu/PduPart','DISPOSITION_FROM_DATA','[B'),
 ('com/google/android/mms/pdu/PduPart.smali','com/google/android/mms/pdu/PduPart','DISPOSITION_INLINE','[B'),
])
patch_dir(ims, method_specs=[
 ('com/android/ims/ImsManager.smali','com/android/ims/ImsManager','isTurnOffImsAllowedByPlatform','(Landroid/content/Context;)Z'),
])
