#!/usr/bin/env python3
"""Build the native ELF, its exact byte dump and address map."""
import sys
from pathlib import Path
from hashlib import sha256
sys.dont_write_bytecode = True
from src.elf import BASE, Image
from src.main import main
from src.player import player
from src.load import load
from src.sensor import sensor
from src.kernels import kernels
from src.hud import hud
from src.score import score
from src.fire import draw

ROOT = Path(__file__).resolve().parent


def demo():
    p = Image()
    for part in (main, player, sensor, load, kernels, score, hud, draw):
        part(p)
    return p


if __name__ == '__main__':
    p = demo()
    p.write(ROOT/'heater')
    (ROOT/'heater.hex').write_text(''.join(p.data[i:i+32].hex(' ')+'\n'
        for i in range(0,len(p.data),32)), 'ascii')
    with (ROOT/'heater.map').open('w',encoding='ascii') as f:
        print('File byte    Hex line      Address   Symbol', file=f)
        for label,address in sorted(p.names.items(),key=lambda pair: pair[1]):
            offset = address - BASE
            if label.startswith('k') and label[1:].isdigit():
                continue
            left = f'{offset:08x}  {offset//32+1:10}' if offset < len(p.data) else '     bss           -'
            print(f'{left}     {address:08x}   {label}',file=f)
    print(f'{len(p.data):,} bytes    SHA-256 {sha256(p.data).hexdigest()}')
