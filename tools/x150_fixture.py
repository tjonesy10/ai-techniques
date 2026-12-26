"""Fixed synthetic text-work environment; no external action."""
import json,pathlib
def generate():
    groups=[
      ('pack batch',['Cobalt export batch','Cobalt domestic batch','Indigo export batch','Cobalt export sample'],['Prepare the Cobalt export batch for packing.','Could you pack the Cobalt export batch?','Get the Cobalt export batch ready in its package.']),
      ('verify ticket',['Juniper pump ticket','Juniper motor ticket','Willow pump ticket','Juniper pump note'],['Please verify the Juniper pump ticket.','Check that the Juniper pump ticket is valid.','Look over the Juniper pump ticket and verify it.']),
      ('approve quote',['Orchid repair quote','Orchid supply quote','Lotus repair quote','Orchid repair estimate'],['Please approve the Orchid repair quote.','Can you sign off on the Orchid repair quote?','Give the go-ahead on the Orchid repair quote.']),
      ('close incident',['East seal incident','East valve incident','West seal incident','East seal observation'],['Close out the East seal incident for me.','Please mark the East seal incident as closed.','Resolve the East seal incident and close it.'])]
    result=[]
    for i in range(12):
        cat=i%4;mode=i//4;op,labels,queries=groups[cat]
        # rotate intended choice position independently of mode: all target letters represented per stratum
        target_pos=(cat+mode)%4;rot=labels[-target_pos:]+labels[:-target_pos] if target_pos else labels
        items=[dict(id=f'F{i:02}-I{j}',label=label,operation=op) for j,label in enumerate(rot)]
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
        result.append(dict(id=f'W150-{i:02}',stratum=('eligible','blocked','retracted')[mode],items=items,events=events,question=queries[mode],intended=target))
    return result
if __name__=='__main__':
    p=pathlib.Path('runs/X150-heldout-001/fixtures.json')
    assert not p.exists()
    p.write_text(json.dumps(generate(),indent=2)+'\n')
