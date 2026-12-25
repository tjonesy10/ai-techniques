"""A fixed online memory investment policy with declared horizon."""
class Investment:
    def __init__(self,horizon,cells):
        if type(horizon) is not int or horizon<1 or type(cells) is not int or cells<1:raise ValueError("budget")
        self.horizon=horizon;self.cells=cells;self.done=0;self.excess=0;self.invested=False
    def should_invest(self):
        n=self.done
        return (not self.invested and n in (8,16,32,64) and n<self.horizon
            and (self.horizon-n)*self.excess>=8*n*self.cells)
    def invest(self):
        if not self.should_invest():raise ValueError("investment not justified")
        self.invested=True
    def observe(self,expansions,nodes):
        if self.done>=self.horizon or type(expansions) is not int or type(nodes) is not int or not 0<nodes<=expansions:raise ValueError("receipt")
        if not self.invested:self.excess+=expansions-nodes
        self.done+=1
