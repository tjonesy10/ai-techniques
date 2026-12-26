"""Fixed new synthetic intent cases, no external data/actions."""
import json,pathlib
def generate():
    groups=[
      ('inspect shipment',['Aspen nickel inbound','Aspen nickel outbound','Aspen copper inbound','Maple nickel inbound'],['Please examine the incoming Aspen nickel shipment.','Check the Aspen nickel shipment that is coming in.','Inspect the Aspen nickel shipment.','Inspect the inbound Aspen aluminum shipment.'],[['aspen','nickel','inbound'],['aspen','nickel','inbound'],['aspen','nickel'],['aspen','aluminum','inbound']]),
      ('assign service',['Delta pump east','Delta pump west','Delta valve east','Gamma pump east'],['Get the eastern Delta pump service assigned.','Allocate service work for the Delta pump on the east side.','Set up service for the Delta pump.','Assign the Delta conveyor service in the east.'],[['delta','pump','east'],['delta','pump','east'],['delta','pump'],['delta','conveyor','east']]),
      ('validate document',['Alder tax annual','Alder tax quarterly','Alder quality annual','Beech tax annual'],['Verify the yearly Alder tax document.','Validate the annual tax document from Alder.','Validate the Alder tax document.','Validate the annual Alder payroll document.'],[['alder','tax','annual'],['alder','tax','annual'],['alder','tax'],['alder','payroll','annual']]),
      ('schedule pickup',['Ivory scrap morning','Ivory scrap afternoon','Ivory supplies morning','Onyx scrap morning'],['Arrange the morning pickup of Ivory scrap.','Schedule the Ivory scrap pickup before noon.','Schedule the Ivory scrap pickup.','Schedule the morning Ivory equipment pickup.'],[['ivory','scrap','morning'],['ivory','scrap','morning'],['ivory','scrap'],['ivory','equipment','morning']])]
    rows=[]
    for i in range(16):
        cat=i%4;mode=i//4;operation,labels,questions,terms=groups[cat]
        rotate=(cat+mode)%4;ordered=labels[-rotate:]+labels[:-rotate] if rotate else labels
        items=[dict(id=f'G{i:02}-I{j}',operation=operation,label=label) for j,label in enumerate(ordered)]
        match=[x['id'] for x in items if set(terms[mode])<=set(x['label'].lower().split())]
        assert len(match)==([1,1,2,0][mode])
        intended=match[0] if len(match)==1 else None
        events=[]
        def event(item,field,value=None,retract=None):
            e=dict(rev=len(events)+1,item=item,field=field)
            e.update({'retract':retract} if retract is not None else {'value':value})
            events.append(e);return e['rev']
        refs={}
        for j,item in enumerate(items):
            k=item['id'];event(k,'status','open');refs[k]=event(k,'clearance',True);event(k,'block',False)
        # At least one distractor blocked in every state without touching unique target or the ambiguous pair.
        nonmatch=next(x['id'] for x in items if x['id'] not in match);event(nonmatch,'status','closed')
        if mode==0:
            event(intended,'block',True);event(intended,'block',False)
        elif mode==1:
            if cat%2==0:event(intended,'block',True)
            else:event(intended,'clearance',retract=refs[intended])
        elif mode==2:
            # Make the first ambiguous candidate unavailable: ambiguity remains.
            event(match[0],'block',True)
        else:
            event(items[(rotate+1)%4]['id'],'block',True)
        rows.append(dict(id=f'W151-{i:02}',stratum=['eligible','blocked','ambiguous','absent'][mode],items=items,events=events,question=questions[mode],reference_terms=terms[mode],intended=intended))
    return rows
if __name__=='__main__':
    p=pathlib.Path('runs/X151-heldout-001/fixtures.json');assert not p.exists();p.write_text(json.dumps(generate(),indent=2)+'\n')
