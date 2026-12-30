import unittest
from tools import x521_finqa_worker as x

class FinQAAdapterTest(unittest.TestCase):
    def test_parsers_and_order(self):
        for v,n in [("$ 1,200",1200),("(5)",-5),("5.1",None),("7%",None)]:
            self.assertEqual(x.number(v),n)
            self.assertEqual(x.independent_number(v),n)
        self.assertEqual(x.canonical("add","2:1","1:1"),("add","1:1","2:1"))
        self.assertEqual(x.canonical("subtract","2:1","1:1"),("subtract","2:1","1:1"))
    def test_admission(self):
        item=dict(table=[["name","2016","2017"],["sales","3","7"]],qa=dict(program="subtract(7, 3)",ann_table_rows=[1],ann_text_rows=[],exe_ans=4))
        self.assertEqual(x.admit(item,x.cells(item["table"])),("admitted",("subtract","1:2","1:1")))
        item["qa"]["exe_ans"]=5
        self.assertEqual(x.admit(item,x.cells(item["table"]))[0],"source_answer_disagreement")
    def test_lexical(self):
        rows=x.cells([["name","2016","2017"],["sales","3","7"],["expenses","2","4"]])
        _,lex=x.rank("What was the change in sales from 2016 to 2017?",rows)
        self.assertEqual(lex[0],("subtract","1:2","1:1"))
