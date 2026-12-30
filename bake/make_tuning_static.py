#!/usr/bin/env python3
"""Regenerate the one-second station change from the CC0 source plus original tuning sounds.

Pass the original Radiostatictstorm.wav from the linked Commons page in CREDITS.txt.
Requires numpy, scipy and FFmpeg. No station recordings or samples are used in the synth.
"""
import hashlib
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.signal import butter, sosfilt

source, output = map(Path, sys.argv[1:3])
if hashlib.sha256(source.read_bytes()).hexdigest() != 'fa3ae91a7c8b0074b04a46d3fac390d9178b7af3725bff9507583995a2c3c122':
    raise SystemExit('Use the original Radiostatictstorm.wav recording.')
sr = 44100
n = sr
t = np.arange(n) / sr
rng = np.random.default_rng(17)
audio = np.frombuffer(subprocess.check_output([
    'ffmpeg', '-v', 'error', '-ss', '12.3', '-i', str(source), '-t', '1', '-ac', '1',
    '-ar', str(sr), '-f', 'f32le', '-']), dtype='<f4')

def filtered(a, lo, hi):
    return sosfilt(butter(2, (lo, hi), btype='bandpass', fs=sr, output='sos'), a)

def rms(a):
    return np.sqrt(np.mean(a*a))

def smooth(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)

# A station ghosts through for a quarter second. Original two-note riff and drum synthesis.
bleed = np.zeros(n)
for s, f in ((.38, 164.81), (.49, 196), (.578, 146.83)):
    tp = np.maximum(t-s, 0)
    env = smooth(tp/.013)*np.exp(-tp*23)
    bleed += env * (.60*np.sin(2*np.pi*f*tp) + .28*np.sin(4*np.pi*f*tp) + .19*np.sin(6*np.pi*f*tp))
for s in (.386, .577):
    tp = np.maximum(t-s, 0)
    bleed += smooth(tp/.006)*np.exp(-tp*37)*(.57*np.sin(2*np.pi*(53*tp+4*(1-np.exp(-22*tp))))+.24*rng.normal(size=n))
bleed = filtered(np.tanh(2.5*bleed), 480, 2350)
gate = smooth((t-.33)/.08)*(1-smooth((t-.56)/.105))
bleed *= .082*gate/max(rms(bleed), 1e-5)

# A short, slightly unstable heterodyne sweep on either side of the station.
w1 = np.exp(-((t-.29)/.046)**2)
w2 = np.exp(-((t-.66)/.041)**2)
p1 = 2*np.pi*(625*t+1850*(t-.29)**2)
p2 = 2*np.pi*(495*t-1800*(t-.66)**2)
whistle = (.074*np.sin(p1)+.02*np.sin(2*p1+.15*np.sin(96*t)))*w1+.063*np.sin(p2+.23*np.sin(93*t))*w2
hiss = filtered(audio, 260, 7400)
hiss *= .193/(rms(hiss)+1e-6)
hiss *= (1-.46*gate)*(.89+.11*np.cos(20*np.pi*(t-.18)))
mix = np.tanh(1.25*(hiss+whistle+bleed))*.91
mix *= smooth(t/.055)*(1-smooth((t-.70)/.30))
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(sr),'-ac','1','-i','-','-map_metadata','-1','-c:a','aac','-b:a','96k',str(output)], input=mix.astype('<f4').tobytes(),check=True)
