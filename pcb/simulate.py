r"""Runs one noise channel and its supply in KiCad's ngspice. Run with KiCad's Python.

The transistor is stood in for by an 8 V Zener-like model plus a random voltage of an ASSUMED size, so this checks the
amplifier, filters, start-up and limits. It says nothing about how much noise a real 2N3904 makes.
"""
import ctypes as ct
import math
import os
import sys
from pathlib import Path

BIN = Path(sys.executable).resolve().parent
os.environ["SPICE_LIB_DIR"] = str(BIN.parent / "share" / "ngspice")
os.add_dll_directory(str(BIN))
ng = ct.CDLL(str(BIN / "ngspice.dll"))
log = []
S, E = ct.CFUNCTYPE(ct.c_int, ct.c_char_p, ct.c_int, ct.c_void_p), ct.CFUNCTYPE(ct.c_int, ct.c_int, ct.c_bool, ct.c_bool, ct.c_int, ct.c_void_p)
D, I, B = ct.CFUNCTYPE(ct.c_int, ct.c_void_p, ct.c_int, ct.c_int, ct.c_void_p), ct.CFUNCTYPE(ct.c_int, ct.c_void_p, ct.c_int, ct.c_void_p), ct.CFUNCTYPE(ct.c_int, ct.c_bool, ct.c_int, ct.c_void_p)
cb = (S(lambda s, i, p: log.append(s.decode(errors="replace")) or 0), S(lambda s, i, p: 0), E(lambda *a: 0), D(lambda *a: 0), I(lambda *a: 0), B(lambda *a: 0))
ng.ngSpice_Init(*cb, None)


def cmd(c):
    log.clear()
    ng.ngSpice_Command(c.encode())
    return "\n".join(log)


def value(expr):
    t = cmd(f"print {expr}")
    try:
        return float(t.split("=")[-1].split()[0])
    except (ValueError, IndexError):
        raise SystemExit(f"{expr}: {t}")


CIRCUIT = """trng channel
.param trim=2500 v12=12 noise=30m
V5 v12 0 dc {v12} ac AC12 PWL(0 0 1m {v12})
R1 v12 led 1k
D1 led 0 dled
.model dled d(is=1e-18 n=1.8)
R2 v12 f 1k
C2 f f1 47u
Re2 f1 0 3
R11 f x 10k
C11 x x1 4.7u
Re11 x1 0 6
R12 x n 100k
* breakdown at VBR through 1k, 8 pF, with a random voltage in series
Dz n nb didl
.model didl d(is=1e-14 n=0.1)
Vbr nb nc dc VBR
Rz nc nd 1k
Vn nd 0 dc 0 ac ACN trnoise({noise} 2u 0 0)
Cj n 0 8p
C12 n p 10n
R13 p in 10k
Cin in 0 8p
* clamp diodes inside the op-amp
Dc1 in avdd dcl
Dc2 0 in dcl
.model dcl d(is=1e-14)
V3 v33 0 dc 3.3 PWL(0 0 1m 3.3)
R5 v33 avdd 47
C4 avdd 0 47u
Iq avdd 0 dc 2.7m
R6 avdd mid 10k
R7 mid 0 10k
C6 mid 0 4.7u
R14 in mid 100k
* op-amp: 10 MHz gain-bandwidth, output held between the rails
G1 0 g in inn 1m
Rg g 0 1g
Cg g 0 15.9p
Bo o1 0 v = min(max(v(g), 0.02), v(avdd)-0.02)
Dg1 g gh dcl
Dg2 gl g dcl
Bgh gh 0 v=v(avdd)
Bgl gl 0 v=0
Ro1 o1 out 30
R15 out inn 10k
Ci inn 0 8p
RV1 inn t {trim}
R16 t h 470
C13 h 0 4.7u
R17 out adc 470
C14 adc 0 10n
.end"""


def load(ac12=0, acn=0, vbr=8, **p):
    t = CIRCUIT.replace("AC12", str(ac12)).replace("ACN", str(acn)).replace("VBR", str(vbr))
    for k, v in p.items():
        t = t.replace({"trim": "trim=2500", "v12": "v12=12", "noise": "noise=30m"}[k], f"{k}={v}")
    lines = [x.encode() for x in t.splitlines()] + [None]
    cmd("destroy all"); cmd("remcirc")
    ng.ngSpice_Circ((ct.c_char_p * len(lines))(*lines))


print("Steady voltages and noise-source current")
for v12 in (10.8, 12, 13.8):
    for vbr in (7, 9):
        load(vbr=vbr, v12=v12); cmd("op")
        print(f"  supply {v12} V, breakdown {vbr} V: {value('(v(x)-v(n))/100k') * 1e6:.0f} uA, op-amp rail {value('v(avdd)'):.2f} V, output rests at {value('v(out)'):.2f} V, light {value('(v(v12)-v(led))/1k') * 1e3:.1f} mA")
print("Gain from the noise source to the controller")
for trim in (0.1, 2500, 5000):
    load(acn=1, trim=trim); cmd("ac dec 60 1 10meg")
    cmd("let m=mag(v(out))"); cmd("let a=mag(v(adc))"); cmd("meas ac pk max m"); cmd("let c=vecmax(m)*0.7071"); cmd("let ca=vecmax(a)*0.7071")
    lo = cmd("meas ac lo when m=c rise=1").split("=")[-1].split()[0]; hi = cmd("meas ac hi when a=ca fall=1").split("=")[-1].split()[0]
    print(f"  trimmer {trim:g} ohm: {value('vecmax(m)'):.1f} times, {float(lo):.0f} Hz to {float(hi) / 1e3:.0f} kHz at the controller, peaking {value('vecmax(m)') / value('mag(v(out)[length(m)*3/7])'):.2f}")
print("How much converter ripple gets through (gain at its highest)")
load(ac12=1, trim=0.1); cmd("ac dec 20 100 1meg")
for f in (1e3, 100e3, 300e3):
    i = round(20 * math.log10(f / 100))
    g = value(f"mag(v(out)[{i}])")
    print(f"  {f / 1e3:.0f} kHz: 30 mV of ripple becomes {30e3 * g:.3f} uV at the output")
print("Switching on")
load(noise=0, trim=0.1); cmd("tran 20u 1.5 0 100u")
cmd("let ii=(v(p)-v(in))/10k")
print(f"  most current into the op-amp's input: {value('vecmax(ii)') * 1e3:.3f} mA (limit 2 mA); highest output {value('vecmax(v(out))'):.2f} V")
cmd("meas tran s when v(n)=7.9 rise=1"); print("  noise source running after", cmd("meas tran s when v(n)=7.9 rise=1").split("=")[-1].split()[0], "s")
print("Random signal, for assumed noise sizes (rms at the transistor)")
for n in (2e-3, 10e-3, 30e-3, 100e-3):
    for trim in (0.1, 5000):
        load(noise=n, trim=trim); cmd("tran 2u 1.55 1.5 2u")
        lo, hi = value("vecmin(v(adc))"), value("vecmax(v(adc))")
        print(f"  {n * 1e3:.0f} mV, gain {'high' if trim < 1 else 'low '}: {lo:.2f} to {hi:.2f} V", "(clipping)" if lo < 0.06 or value("vecmin(v(out))") < 0.03 else "")
