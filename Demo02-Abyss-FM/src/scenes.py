"""ABYSS FM. Eight twelve-second acts driven by the synth clock."""
from .water import water,reef,bubbles,shoal,anemones
from .pod import pod
from .angler import angler
from .club import stage, encore
from .mirror import pearl
from .bloom import bloom
from .seahorse import dive


def intro(v):
    water(v)
    shoal(v,1.,-.14,True)
    reef(v)
    anemones(v)
    pod(v)
    bubbles(v,3.1,.199,.41)


def outro(v):
    water(v,warm=True)
    shoal(v,-1.,-.06)
    reef(v,4.9,0.,True)
    anemones(v,True)
    pod(v,True)
    bubbles(v,2.5,.34,.45)


scenes = [intro,angler,stage,pearl,bloom,dive,encore,outro]
