"""Fixed synthetic text-work environment; no external action."""
import json,pathlib
def generate():
    groups=[
      ('release order',['Harbor copper shipment','Harbor zinc shipment','Marina copper shipment','Harbor copper return'],['Please get the Harbor copper shipment cleared to go.','Can you get the Harbor copper shipment released for dispatch?','Send the Harbor copper shipment on its way.']),
      ('review record',['Pine quality exception','Pine delivery exception','Oak quality exception','Pine quality report'],['Could you look into the Pine quality exception?','Please examine what happened with the Pine quality exception.','Check the Pine quality exception for me.']),
      ('reconcile account',['Cedar freight account','Cedar material account','Birch freight account','Cedar freight invoice'],['Please match up the balances on the Cedar freight account.','Could you reconcile the Cedar freight account?','Get the Cedar freight account squared away.']),
      ('archive record',['North completed inspection','North open inspection','South completed inspection','North completed audit'],['File away the North completed inspection.','Can you put the North completed inspection into the archive?','Please retire the North completed inspection from active records.'])]
    result=[]
    for i in range(12):
        cat=i%4;mode=i//4;op,labels,queries=groups[cat]
        # rotate intended choice position independently of mode: all target letters represented per stratum
        target_pos=(cat+mode)%4;rot=labels[-target_pos:]+labels[:-target_pos] if target_pos else labels
        items=[dict(id=f'W{i:02}-I{j}',label=label,operation=op) for j,label in enumerate(rot)]
        target=items[target_pos]['id'];assert items[target_pos]['label']==labels[0]
        events=[]
        def ev(item,field,value=None,retract=None):
            e=dict(rev=len(events)+1,item=item,field=field)
            if retract is not None:e['retract']=retract
            else:e['value']=value
            events.append(e);return e['rev']
        refs={}
        for j,obj in enumerate(items):
            item=obj['id'];ev(item,'status','open');refs[item]=ev(item,'clearance',True);ev(item,'block',False)
        # One unrelated distractor closed; two plausible alternative eligible.
        ev(items[(target_pos+1)%4]['id'],'status','closed')
        # A temporary block on a different item is subsequently removed.
        d=items[(target_pos+2)%4]['id'];ev(d,'block',True);ev(d,'block',False)
        if mode==0:
            # Target is temporarily blocked then reopened.
            ev(target,'block',True);ev(target,'block',False)
        elif mode==1:
            ev(target,'block',True)
        else:
            ev(target,'clearance',retract=refs[target])
        result.append(dict(id=f'W149-{i:02}',stratum=('eligible','blocked','retracted')[mode],items=items,events=events,question=queries[mode],intended=target))
    return result
if __name__=='__main__':
    p=pathlib.Path('runs/X149-heldout-001/fixtures.json')
    assert not p.exists()
    p.write_text(json.dumps(generate(),indent=2)+'\n')
