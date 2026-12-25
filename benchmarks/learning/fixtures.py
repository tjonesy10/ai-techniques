"""Public generated profile streams; hidden truth is given only to the environment."""
import random
SEEDS=range(200,216)
def stream(seed):
    rng=random.Random(seed)
    order=rng.sample(range(4),4)
    a,b,c,d=[1<<i for i in order]
    hidden=rng.randrange(16)
    for epoch in range(2):
        if epoch: hidden^=1<<rng.randrange(4)
        tasks=[(a,a|b),(b,a),(c,b|c),(d,c|d),(a|c,c),(d,d),(c,None),(a|b|c|d,None)]
        for step,(target,probe) in enumerate(tasks):
            yield dict(id=f"{seed}-{epoch}-{step}",seed=seed,epoch=epoch,step=step,hidden=hidden,
                       target=target,probe=probe,audit=step==4,
                       faulty=(seed%2==0 and epoch==0 and step==4),
                       fault_epoch=(seed%2==0 and epoch==0),frozen_targets=[d,a|c,a|b|c|d])
