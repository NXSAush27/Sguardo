"""Audio procedurale (numpy -> pygame.mixer). Nessun file esterno."""
import math
import numpy as np
import pygame

SR = 22050


def _env(n, a=.01, d=.3):
    t = np.arange(n) / SR
    return np.minimum(t / max(a, 1e-4), 1.0) * np.exp(-t / max(d, 1e-4))


def _noise(n, rng):
    return rng.uniform(-1, 1, n)


def _fft_filter(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = ((f >= lo) & (f <= hi)).astype(float)
    return np.fft.irfft(X * m, len(x))


def _sine(freq, n, ph=0.0):
    return np.sin(2 * np.pi * freq * np.arange(n) / SR + ph)


def _snd(arr, vol=1.0):
    arr = np.asarray(arr, 'f8')
    pk = max(1e-6, np.abs(arr).max())
    a = (arr / pk * vol * 32000).astype('i2')
    st = np.ascontiguousarray(np.stack([a, a], 1))
    return pygame.sndarray.make_sound(st)


def make_sounds():
    rng = np.random.default_rng(7)
    S = {}
    n = SR * 8
    w = _fft_filter(_noise(n, rng), 80, 700)
    w *= 0.6 + 0.4 * np.sin(2 * np.pi * np.arange(n) / n * 2)
    S['wind'] = _snd(w, .7)
    t = np.arange(n) / SR
    dr = sum(np.sin(2 * np.pi * f * t + k) * a for k, (f, a) in enumerate([(55, 1), (55.7, .8), (82.4, .5), (110.5, .3), (164.9, .15)]))
    dr *= 0.8 + 0.2 * np.sin(2 * np.pi * t / 8 * 3)
    S['drone'] = _snd(dr, .55)
    m = int(SR * .35)
    f = 70 * np.exp(-np.arange(m) / SR * 7) + 32
    S['heart'] = _snd(np.sin(np.cumsum(2 * np.pi * f / SR)) * _env(m, .004, .09), .9)
    for i in range(3):
        m = int(SR * .13)
        s = _fft_filter(_noise(m, rng), 60 + i * 30, 500 + i * 120) * _env(m, .003, .04)
        S['step%d' % i] = _snd(s, .55)
    m = int(SR * 1.0)
    fr = 150 - 60 * np.arange(m) / m
    cr = (np.sign(np.sin(np.cumsum(2 * np.pi * fr / SR))) * .5 + _fft_filter(_noise(m, rng), 300, 1500) * .6) * _env(m, .02, .5)
    S['creak'] = _snd(cr, .6)
    m = int(SR * .5)
    S['thud'] = _snd(np.sin(np.cumsum(2 * np.pi * (90 * np.exp(-np.arange(m) / SR * 12) + 30) / SR)) * _env(m, .002, .1), .9)
    m = int(SR * 1.4)
    tt = np.arange(m)
    ch = (_sine(784, m) * _env(m, .005, .35) + _sine(988, m) * np.concatenate([np.zeros(int(SR * .1)), _env(m - int(SR * .1), .005, .4)]) * .7)
    S['pickup'] = _snd(ch, .5)
    m = int(SR * .3)
    S['paper'] = _snd(_fft_filter(_noise(m, rng), 2000, 9000) * _env(m, .01, .08) * (1 + .5 * np.sin(np.arange(m) * .02)), .5)
    m = int(SR * 2.2)
    sc = _fft_filter(_noise(m, rng), 400, 7000) * _env(m, .01, .5)
    sc += np.sin(np.cumsum(2 * np.pi * (2000 + 1200 * np.sin(np.arange(m) / SR * 30)) / SR)) * .2 * _env(m, .01, .4)
    sc += _sine(46, m) * 1.4 * _env(m, .005, .9)
    S['scare'] = _snd(sc, 1.0)
    # risata (formanti)
    parts = []
    for k in range(4):
        m = int(SR * .14); f0 = 440 + rng.uniform(-40, 90) + k * 6
        tt = np.arange(m) / SR
        h = sum(np.sin(2 * np.pi * f0 * hh * tt) * np.exp(-((f0 * hh - 900) / 450) ** 2) for hh in range(1, 12))
        h += sum(np.sin(2 * np.pi * f0 * hh * tt) * np.exp(-((f0 * hh - 2400) / 600) ** 2) * .4 for hh in range(1, 12))
        parts.append(h * _env(m, .01, .06)); parts.append(np.zeros(int(SR * .07)))
    S['giggle'] = _snd(np.concatenate(parts), .6)
    m = int(SR * .05)
    S['tick'] = _snd(_fft_filter(_noise(m, rng), 1500, 5000) * _env(m, .001, .01), .6)
    n2 = SR * 4
    sh = _fft_filter(_noise(n2, rng), 1200, 3800)
    sh *= .5 + .5 * np.sin(2 * np.pi * np.arange(n2) / SR * 3.0)
    S['shriek'] = _snd(sh, .6)
    m = int(SR * 2.2)
    S['ping'] = _snd((_sine(247, m) + .6 * _sine(371, m) + .3 * _sine(494, m)) * _env(m, .01, .6), .6)
    m = int(SR * 2.6)
    ch = sum(_sine(f, m) * _env(m, .005, .9) for f in (523, 659, 784, 1046)) / 4
    S['stella'] = _snd(ch, .7)
    # carillon (ninna nanna)
    mel = [(659, 1), (587, 1), (523, 2), (587, 1), (659, 1), (659, 1), (659, 2), (587, 1), (587, 1), (587, 2),
           (659, 1), (784, 1), (784, 2), (659, 1), (587, 1), (523, 1), (587, 1), (659, 1), (659, 1), (659, 2), (523, 4)]
    seq = []
    bt = .42
    for f, d in mel:
        m = int(SR * bt * d)
        t2 = np.arange(m) / SR
        v = (np.sin(2 * np.pi * f * t2) + .35 * np.sin(2 * np.pi * f * 2 * t2) + .15 * np.sin(2 * np.pi * f * 3 * t2)) * np.exp(-t2 / .55)
        seq.append(v)
    S['lullaby'] = _snd(np.concatenate(seq), .45)
    return S


class Audio:
    def __init__(self):
        self.ok = False
        self.S = {}
        self.loops = {}
        try:
            pygame.mixer.pre_init(SR, -16, 2, 512)
            if not pygame.mixer.get_init():
                pygame.mixer.init(SR, -16, 2, 512)
            pygame.mixer.set_num_channels(24)
            self.S = make_sounds()
            self.ok = True
            for name in ('wind', 'drone', 'shriek'):
                ch = pygame.mixer.Channel(len(self.loops))
                ch.play(self.S[name], loops=-1)
                ch.set_volume(0.0, 0.0)
                self.loops[name] = ch
        except Exception as e:  # nessun dispositivo audio: il gioco funziona lo stesso
            print('audio disabilitato:', e)
            self.ok = False

    @staticmethod
    def pan(pos, lis):
        dx, dz = pos[0] - lis[0], pos[1] - lis[1]
        d = math.hypot(dx, dz)
        ang = math.atan2(dx, -dz) - lis[2]
        p = math.sin(ang)
        att = 1.0 / (1.0 + d * 0.22)
        return p, att, d

    def play(self, name, pos=None, lis=None, vol=1.0):
        if not self.ok or name not in self.S:
            return
        ch = pygame.mixer.find_channel()
        if ch is None:
            return
        l = r = vol
        if pos is not None and lis is not None:
            p, att, d = self.pan(pos, lis)
            l = vol * att * math.sqrt(.5 * (1 - p) + .05); r = vol * att * math.sqrt(.5 * (1 + p) + .05)
        ch.set_volume(min(1, l), min(1, r))
        ch.play(self.S[name])

    def loop_vol(self, name, vol, pan=0.0):
        ch = self.loops.get(name)
        if ch:
            vol = max(0.0, min(1.0, vol))
            ch.set_volume(vol * math.sqrt(.5 * (1 - pan)), vol * math.sqrt(.5 * (1 + pan)))
