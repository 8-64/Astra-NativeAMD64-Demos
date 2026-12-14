#!/usr/bin/env python3
"""Pack the native executable and an exact hexadecimal copy."""
import sys
from pathlib import Path
from hashlib import sha256

sys.dont_write_bytecode = True
from src.elf import BASE, Image
from src.engine import engine
from src.player import player
from src.raster import raster, uniforms
from src.scenes import scenes
from src.score import score
from src.titles import titles


def demo():
    p = Image()
    engine(p, uniforms)
    player(p)
    titles(p)
    raster(p, scenes)
    score(p)
    return p


if __name__ == '__main__':
    p = demo()
    p.write('iondrift')
    with Path('iondrift.hex').open('w', encoding='ascii') as f:
        for i in range(0,len(p.data),32):
            print(p.data[i:i+32].hex(' '),file=f)
    print(f'{len(p.data):,} bytes    SHA-256 {sha256(p.data).hexdigest()}')
    with Path('iondrift.map').open('w', encoding='ascii') as f:
        print('File byte    Hex line      Address   Symbol', file=f)
        for label,address in sorted(p.names.items(),key=lambda pair: pair[1]):
            offset = address - BASE
            if label.startswith('k') and label[1:].isdigit():
                continue
            if offset < len(p.data):
                left = f'{offset:08x}  {offset//32+1:10}'
            else:
                left = '     bss           -'
            print(f'{left}     {address:08x}   {label}',file=f)
