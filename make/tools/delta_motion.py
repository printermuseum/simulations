"""The public viewer's delta solver, shared by packing, wire ends and sweep."""
import atexit
import json
from pathlib import Path
import subprocess
import numpy as np


class Delta:
    def __init__(self, machine):
        self.machine=machine
        self.process=subprocess.Popen(['node',str(Path(__file__).with_name('delta_bridge.mjs') if Path(__file__).with_name('delta_bridge.mjs').exists() else Path(__file__).resolve().parents[2]/'tools/delta_bridge.mjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        atexit.register(self.close)
        self.cache={}

    def close(self):
        if self.process.stdin and not self.process.stdin.closed:
            self.process.stdin.close()
        self.process.wait()

    def request(self, data):
        self.process.stdin.write(json.dumps(data)+'\n'); self.process.stdin.flush()
        result=json.loads(self.process.stdout.readline())
        if 'error' in result: raise ValueError(result['error'])
        return result

    def solve(self, q):
        key=tuple(sorted(q.items()))
        if key not in self.cache:
            result=self.request(dict(machine=self.machine,q=q))
            if len(self.cache)>1024: self.cache.clear()
            self.cache[key]=result
        return self.cache[key]

    def matrix(self, part, q):
        result=self.solve(q)
        if part.get('arm') is not None:
            return np.array(result['arms'][part['arm']]).reshape(4,4).T
        M=np.eye(4)
        for axis in part.get('slide',[]):
            M[:3,3]+=np.array(self.machine['axes'][axis]['dir'])*result['j'][axis]
        if part.get('spin'):
            spin=part['spin'];turns={a:q.get(a,0)*v.get('deg_per_mm',0) for a,v in self.machine['axes'].items()};turns.update(result['turn'])
            angle=np.radians(turns.get(spin['by'],0)*spin['rate']+sum(turns.get(a,0)*rate for a,rate in spin.get('also',{}).items()))
            u=np.array(spin['axis']);center=np.array(spin['at']);K=np.array([[0,-u[2],u[1]],[u[2],0,-u[0]],[-u[1],u[0],0]])
            M[:3,:3]=np.eye(3)+np.sin(angle)*K+(1-np.cos(angle))*K@K;M[:3,3]+=center-M[:3,:3]@center
        return M

    def candidates(self):
        yield {'slide':[]}
        yield {'slide':['x','y','z']}
        for tower in self.machine['delta']['towers']: yield {'slide':[tower['axis']]}
        for i in range(len(self.solve({})['arms'])): yield {'slide':[], 'arm':i}

_cables=None
def viewer_cable(c,q):
    global _cables
    if _cables is None: _cables=Delta({})
    return np.array(_cables.request(dict(cable=c,q=q))['points'])

def viewer_belt(b,vertices,travel):
    global _cables
    if _cables is None:_cables=Delta({})
    return np.array(_cables.request(dict(belt=b,points=vertices.tolist(),travel=travel))['points'])
