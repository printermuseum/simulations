#!/usr/bin/env python3
"""Combine sweep --part K/N reports. Missing, duplicated or mixed slices never pass."""
import argparse
import json
from pathlib import Path


def combine(reports):
    if not reports:raise ValueError('no slices')
    first=reports[0];n=first['slice'][1]
    if len(reports)!=n or {r['slice'][0] for r in reports}!=set(range(1,n+1)):raise ValueError('missing or duplicate slices')
    for r in reports:
        if (r['model_sha256'],r['step'],r['slice'][1])!=(first['model_sha256'],first['step'],n):raise ValueError('slices describe different files or grids')
    findings=[];limits={};bad=False
    for report in reports:
        bad|=bool(report['bad'] or report['faults'])
        for row in report['findings']:
            if 'limit' in row:
                limits[row['limit']]=row
                bad|=not row['clear'] or not(row['meets'] or row['reason'])
            else:findings.append(row)
    used=set().union(*(set(r['used_reasons']) for r in reports))
    bad|=bool(set(first['reason_lines'])-used)
    return dict(complete=True,passed=not bad,poses=sum(r['poses'] for r in reports),answers=sum(r['answers'] for r in reports),findings=findings+list(limits.values()))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('reports',type=Path,nargs='+');p.add_argument('--out',type=Path,required=True);a=p.parse_args();result=combine([json.loads(p.read_text()) for p in a.reports]);a.out.write_text(json.dumps(result,indent=2)+'\n');return not result['passed']

if __name__=='__main__':raise SystemExit(main())
