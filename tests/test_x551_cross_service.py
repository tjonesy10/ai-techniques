import unittest
from tools.x551_cross_service import annotate, catalog, cue, stats
from tools.audit_x551 import audit_cue


def frame(service, fields, slots=()):
    return dict(service=service,state=dict(slot_values=fields),slots=list(slots))


def turn(i,text,frames):
    return dict(turn_id=str(i),utterance=text,speaker='USER',frames=frames)


class CrossServiceTests(unittest.TestCase):
    def test_candidate_identity_and_type(self):
        states = {'hotel': (2, {'hotel-name':['h','h'],'hotel-area':['centre']}),
                  'restaurant': (4, {'restaurant-name':['h'],'restaurant-booktime':['12:00']}),
                  'taxi': (1, {'taxi-destination':['old'], 'taxi-departure':['source']})}
        self.assertEqual(catalog(states,'taxi-destination'),[
            ('restaurant-name',4,('h',)),('hotel-name',2,('h',)),('taxi-departure',1,('source',))])
        self.assertEqual(catalog(states,'taxi-arriveby'),[('restaurant-booktime',4,('12:00',))])

    def test_directional_cues_and_independent_match(self):
        cases = [('taxi from my hotel to the restaurant', 'taxi-departure','hotel-name', True),
                 ('to the restaurant','taxi-departure','restaurant-name',False),
                 ('depart from the old guest house','taxi-departure','hotel-name',True),
                 ('from a very old favorite hotel','taxi-departure','hotel-name',False),
                 ('from here. Hotel','taxi-departure','hotel-name',False),
                 ('go to our museum','taxi-destination','attraction-name',True),
                 ('for the hotel','taxi-arriveby','hotel-name',True),
                 ('hotelier','taxi-arriveby','hotel-name',False)]
        for text,target,slot,expected in cases:
            self.assertEqual(cue(text,target,slot),expected)
            self.assertEqual(audit_cue(text,target,slot.partition('-')[0]),expected)

    def test_prior_state_only_and_other(self):
        d=dict(dialogue_id='demo', turns=[
            turn(0,'prior',[frame('hotel',{'hotel-name':['alpha']}),
                           frame('restaurant',{'restaurant-name':['alpha']})]),
            turn(2,'taxi from the hotel',[frame('taxi',{'taxi-departure':['alpha']},
                         [dict(slot='taxi-departure',copy_from='hotel-name',value=['alpha'])]),
                         frame('hotel',{'hotel-name':['changed']})]),
            turn(4,'beta',[frame('taxi',{'taxi-destination':['beta']},
                         [dict(slot='taxi-destination',start=0,exclusive_end=4,value='beta')])])])
        rows, counts, _ = annotate([d],[],'cue')
        self.assertEqual(counts['annotated'],2)
        self.assertEqual(rows[0]['matching_ranks'],[0])
        self.assertEqual(rows[0]['wrong_source_same_value'],1)
        self.assertEqual(rows[1]['reference']['kind'],'literal')
        self.assertEqual(rows[1]['menu'][-1],'other')
        self.assertFalse(any(r['authorized'] for r in rows))
        self.assertEqual(stats(rows)['full'],1)

    def test_latest_empty_not_cumulative(self):
        d=dict(dialogue_id='demo',turns=[
            turn(0,'prior',[frame('hotel',{'hotel-name':['alpha']})]),
            turn(2,'clear',[frame('hotel',{})]),
            turn(4,'from hotel',[frame('taxi',{'taxi-departure':['alpha']},
                [dict(slot='taxi-departure',copy_from='hotel-name',value=['alpha'])])])])
        rows,_,_=annotate([d],[],'recency')
        self.assertEqual(rows[0]['menu'],['other'])
        self.assertFalse(rows[0]['source_present'])
        self.assertEqual(stats(rows)['missing_source'],1)
