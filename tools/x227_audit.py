"""Independent group boundary, acknowledgement and matched output census."""
import collections,copy,json,pathlib,sys
def ack_check(acks,k,count,cuts):
    end=0;recovered=[]
    for a in acks:
        if set(a)!={'start','end','kind','durable_cursor'} or a['start']!=end or not 0<a['end']-end<=k or a['durable_cursor']!=a['end'] or a['kind'] not in ('normal','recovered'):return False
        end=a['end']
        if a['kind']=='recovered':recovered.append((a['start'],end))
    expected=[(x['ack_at_exit'],x['observed_cursor']) for x in cuts if x['stage']==3]
    return end==count and recovered==expected
def run(baselineclean,baselinecrash,root,out):
    count=10993;files=['receipts','acceptance','states','nonces','outbox'];timing={};checks={};all_acks=None
    basecuts=json.loads((baselinecrash/'crashes.json').read_text())
    for k in (1,8,32,128):
        for mode,base in [('clean',baselineclean),('crash',baselinecrash)]:
            p=root/f'{mode}-{k}';name=f'{mode}-{k}';a=[json.loads(l) for l in (p/'ack-trace.jsonl').read_bytes().splitlines()];c=json.loads((p/'crashes.json').read_bytes());t=json.loads((p/'timing.json').read_bytes());timing[name]=t
            exact=all((p/(f+'.json')).read_bytes()==(base/(f+'.json')).read_bytes() for f in files)
            matched=([tuple(x[z] for z in ('stratum','stage','input_index')) for x in c]==[tuple(x[z] for z in ('stratum','stage','input_index')) for x in basecuts]) if mode=='crash' else not c
            exits=True;replayed=0;last=0
            for x in c:
                i=x['input_index'];stage=x['stage'];cursor=x['observed_cursor'];expect=i+1 if stage==3 else last+(i-last)//k*k
                exits &= x['resume_cursor']==last and x['exit_code']==93 and cursor==expect==x['expected_cursor'] and (x['ack_at_exit']<cursor if stage==3 else x['ack_at_exit']==cursor)
                replayed+=i+1-cursor;last=cursor;exits &= 0<=i+1-cursor<=k
            ack=ack_check(a,k,count,c);integrity=t['replayed_inputs']==replayed and t['attempts']==count+replayed and t['ack_ranges']==len(a) and t['recovered_ack_ranges']==sum(x['stage']==3 for x in c) and t['max_ack_range']==max(x['end']-x['start'] for x in a)
            checks[name]={'tables_exact':exact,'matched_crash_targets':matched,'crash_cursors':bool(exits),'ack_cover':ack,'trace_counts':integrity}
            if name=='crash-32':all_acks=a;test_cuts=c
    ctr=[]
    for key,val in [('start',1),('end',1000),('kind','premature'),('durable_cursor',-1)]:
        bad=copy.deepcopy(all_acks);bad[0][key]=val;ctr.append(not ack_check(bad,32,count,test_cuts))
    bad=copy.deepcopy(all_acks);bad.pop();ctr.append(not ack_check(bad,32,count,test_cuts))
    bad=copy.deepcopy(all_acks);i=next(i for i,x in enumerate(bad) if x['kind']=='recovered');bad[i]['kind']='normal';ctr.append(not ack_check(bad,32,count,test_cuts))
    gates={'all_tables':all(v['tables_exact'] for v in checks.values()),'crashes':all(v['matched_crash_targets'] and v['crash_cursors'] for v in checks.values()),'acknowledgements':all(v['ack_cover'] and v['trace_counts'] for v in checks.values()),'controls':all(ctr)}
    obj={'gates':gates,'gate_pass':all(gates.values()),'checks':checks,'timing':timing,'actual_exit_count':96,'controls_rejected':sum(ctr)}
    out.write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps({**obj,'timing':{k:{z:v[z] for z in ('wall_s','worker_source_bytes','ack_ranges','replayed_inputs','max_crash_replay','max_ack_range','forced_partial_flushes')} for k,v in timing.items()}},indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
