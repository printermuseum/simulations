#!/usr/bin/env python3
"""Pack aligned board data channels as lossless top.webp and bottom.webp. Each side supplies grayscale mask, tin/roughness, print and alpha images in that order. Pixels must share the same board frame and size."""
import argparse
from pathlib import Path
from PIL import Image


def pack(channels, out):
    images=[Image.open(path).convert('L') for path in channels]
    if len(images)!=4 or len({image.size for image in images})!=1:raise ValueError('four aligned equal-size channels required')
    Image.merge('RGBA',images).save(out,lossless=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--top',nargs=4,required=True);p.add_argument('--bottom',nargs=4,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    for side in ('top','bottom'):pack(getattr(a,side),a.out/(side+'.webp'))

if __name__=='__main__':main()
