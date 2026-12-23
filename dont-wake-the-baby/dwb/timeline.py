"""Shot list and clocks.

Everything on screen is a function of story time T. T = 0 is the flag drop; the race runs from
there to the collision at T = TC and the disaster continues on the same axis. Each shot maps film
frames to story time, so the edit can jump ahead, overlap or drop into slow motion without
touching any animation.
"""
import numpy as np

FPS = 30
FRAMES = 1800
TC = 8.14            # story time of the collision (checked against the race solve)
FC = 597             # film frame of the collision


class Shot:
    def __init__(self, name, f0, f1, t0, rate=1., t1=None, note=''):
        self.name, self.f0, self.f1, self.t0, self.note = name, f0, f1, t0, note
        self.rate = rate if t1 is None else (t1 - t0) / ((f1 - f0) / FPS)

    def T(self, f):
        """Story time at film frame f (rate may be a callable easing over the shot)."""
        if callable(self.rate):
            return self.t0 + self.rate((np.asarray(f, float) - self.f0) / FPS)
        return self.t0 + (np.asarray(f, float) - self.f0) / FPS * self.rate

    def u(self, f):
        return (f - self.f0) / (self.f1 - self.f0)


def _d(f):
    """Disaster clock: story time tracks film time from the collision until the slow-motion orbit."""
    return TC + (f - FC) / FPS


SLOW = .20                              # rate of the orbit shot
_o0, _o1 = 1290, 1386
_LOST = (_o1 - _o0) / FPS * (1 - SLOW)  # film seconds that did not pass in the story


def _e(f):
    return _d(f) - _LOST


SHOTS = [
    Shot('01_nursery', 0, 84, -5.0, note='wide crane descends from the room to the mattress'),
    Shot('02_grid', 84, 120, -2.2, note='four cars on the grid, engines trembling'),
    Shot('03_flag', 120, 150, -1.0, note='robot referee drops the flag'),
    Shot('04_launch', 150, 183, 0.0, note='track-level launch past the lens'),
    Shot('05_bumper', 183, 255, 1.02, t1=3.12, note='bumper camera: pass on the banking, then the loop'),
    Shot('06_jump', 255, 324, 2.90, rate=.345, note='the jump in front of the sleeping face'),
    Shot('07_wheels', 324, 363, 4.66, rate=.50, note='axle height along the headboard, red and blue trading lanes above the sleeper'),
    Shot('08_aerial', 363, 405, 4.30, note='aerial reveal of the whole circuit'),
    Shot('09_helix', 405, 450, 5.92, rate=.80, note='rear chase down the spiral'),
    Shot('10_belly', 450, 498, 6.92, rate=.52, note='the blanket breathes under the track'),
    Shot('11_nose', 498, 534, 6.92, rate=.50, note='sleeping face, cars slide past in the foreground'),
    Shot('12_rivals', 534, 594, 7.16, t1=TC - .06, note='door to door into the last corner'),
    Shot('13_crash', 594, 627, _d(594), note='contact: red goes through the tower'),
    Shot('14_piano', 627, 663, _d(627), note='blocks hit the big red button'),
    Shot('15_wince', 663, 690, _d(663), note='the crowd winces'),
    Shot('16_eyelid', 690, 768, _d(690), note='silence; an eyelid twitches, then opens'),
    Shot('17_freeze', 768, 804, _d(768), note='every toy freezes'),
    Shot('18_giant', 804, 870, _d(804), note='the baby rises like a mountain'),
    Shot('19_stretch', 870, 936, _d(870), note='an innocent stretch hits the spiral'),
    Shot('20_chase', 936, 1116, _d(936), note='continuous chase with the yellow car'),
    Shot('21_skid', 1116, 1170, _d(1116), note='yellow skids to a halt short of the line'),
    Shot('22_yawn', 1170, 1236, _d(1170), note='deep breath and an enormous yawn'),
    Shot('23_wind', 1236, 1290, _d(1236), note='the hurricane crosses the circuit'),
    Shot('24_orbit', _o0, _o1, _d(_o0), rate=SLOW, note='slow orbit of the airborne yellow car'),
    Shot('25_cry', 1386, 1440, _e(1386), note='one short cry'),
    Shot('26_settle', 1440, 1548, _e(1440), note='peace returns to the wide shot'),
    Shot('27_finish', 1548, 1665, _e(1548), note='battered yellow car wobbles over the line'),
    Shot('28_victory', 1665, 1770, _e(1665), note='half-buried robot raises the flag'),
    Shot('29_black', 1770, 1800, _e(1770), note='cut to black'),
]
BY = {s.name[:2]: s for s in SHOTS}


def shot_at(f):
    for s in SHOTS:
        if s.f0 <= f < s.f1:
            return s
    return SHOTS[-1]


def story(f):
    return shot_at(f).T(f)


def film_to_story(sec):
    """Story time for a film time in seconds, on the disaster clock."""
    f = sec * FPS
    if f <= _o0:
        return _d(f)
    if f < _o1:
        return _d(_o0) + (f - _o0) / FPS * SLOW
    return _e(f)


def story_to_film(T):
    """Inverse of film_to_story on the disaster clock (film seconds)."""
    s = FC / FPS + (T - TC)
    a = _o0 / FPS
    if s <= a:
        return s
    k = a + (s - a) / SLOW
    return k if k < _o1 / FPS else s + _LOST


def check():
    f = 0
    for s in SHOTS:
        assert s.f0 == f, s.name
        f = s.f1
    assert f == FRAMES
