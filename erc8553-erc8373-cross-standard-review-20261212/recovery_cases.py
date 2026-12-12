"""Pinned time-point oracle. No implementation or observed results are imported.
Each row gives an independently selected supplied signer and expected governing key.
A dash means authority_revoked, no binding, no verifier invocation. The last column
is the most recent admission diagnostic, independent of authority at query time.
"""
from copy import deepcopy

A = ('A', 100, 100, None)
B = ('B', 150, 170, (140, 1))
C = ('C', 250, 280, (240, 2))
D = ('D', 330, 365, (320, 3))
# Every snapshot supplies the full history. Future facts must be ignored at t.
plans = {
    'two': ([120, 230], [A,B,C]),
    'three': ([120, 230, 310], [A,B,C,D]),
    'delayed': ([120, 230], [A,B,('C',250,500,(240,2))]),
    'between': ([120, 230, 265], [A,B,C,('D',330,365,(320,3))]),
    'later': ([120, 230, 310, 400], [A,B,C,D]),
    'refused': ([120, 230], [A,B,('C',250,280,(240,1))]),
    'rotation': ([120,230], [A,B,C,('D',315,340,None)]),
}
# Paired controls at inclusive incident times, inside the gap, and at B_b.
# A stale signer on a revoked row is intentionally capable of passing if called.
samples = {
    'two': [
        (119,'A','A',None), (120,'A','-',None), (140,'A','-',None),
        (150,'A','-','admitted'), (169,'A','-','admitted'),
        (170,'B','B','admitted'), (229,'B','B','admitted'),
        (230,'B','-','admitted'), (240,'B','-','admitted'),
        (249,'B','-','admitted'), (250,'B','-','admitted'),
        (260,'B','-','admitted'), (279,'B','-','admitted'),
        (280,'C','C','admitted'), (281,'C','C','admitted')],
    'three': [
        (279,'B','-','admitted'), (280,'C','C','admitted'),
        (309,'C','C','admitted'), (310,'C','-','admitted'),
        (320,'C','-','admitted'), (329,'C','-','admitted'),
        (330,'C','-','admitted'), (350,'C','-','admitted'),
        (364,'C','-','admitted'), (365,'D','D','admitted'), (366,'D','D','admitted')],
    'delayed': [
        (280,'B','-','admitted'), (499,'C','-','admitted'), (500,'C','C','admitted')],
    'between': [
        (265,'B','-','admitted'), (280,'C','-','admitted'), (329,'C','-','admitted'),
        (330,'C','-','admitted'), (364,'C','-','admitted'), (365,'D','D','admitted')],
    'later': [(399,'D','D','admitted'), (400,'D','-','admitted'), (401,'D','-','admitted')],
    'refused': [(250,'B','-','refused_epoch'), (280,'C','-','refused_epoch')],
    'rotation': [(339,'C','C','admitted'), (340,'D','D','admitted')],
}
def points():
    for name, values in samples.items():
        for t, signer, governing, admit in values:
            yield f'cycle_{name}_{t}', name, t, signer, governing, admit

def make_cases(legacy):
    sources = {r['id']: r['input'] for r in legacy}
    bodies = dict(A='valid', B='rotation_boundary', C='recovery_active', D='after_recovery')
    result = []
    for tag, name, t, signer, _, _ in points():
        x = deepcopy(sources[bodies[signer]])
        incidents, chain = plans[name]
        x['terminal'] = [dict(at=i,type='incident',authority='verified') for i in incidents]
        x['bindings'] = []
        for k,anchor,start,recovery in chain:
            b = dict(id=k,A=anchor,B=start,key=k,prev=x['bindings'][-1]['id'] if x['bindings'] else None)
            if recovery:
                at,epoch = recovery
                b['recovery'] = dict(at=at,epoch=epoch,current=epoch,consumed={'B':0,'C':1,'D':2}[k],commit=True,route=True)
            x['bindings'].append(b)
        # Retain the verifier input and detached public signature. The query time
        # is an external anchor fact, independent of the signed statement bytes.
        e = x['events'][0]
        e['time'] = t
        e['position'] = [31337,t,0,0]
        x['checkpoint']['through'] = 600
        result.append(dict(id=tag,input=x))
    return result
