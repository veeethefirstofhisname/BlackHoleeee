"""core/gl_march.h: who of the brass band plays which note of the march and when. Read from the notes that tool/music.py really set (work/music/music_band.npz, written by `music.py make band`), so eyes and ears agree.
  march.py            writes core/gl_march.h            Run it again whenever band() in music.py or the recording has changed
The recording has two of most instruments, the band that is seen one: trumpet, trumpet, clarinet (melody, then the upper voice of the trio), trombone (melody of the third part, then the trio), horn (first voice), snare, bass drum, tuba"""
import os, numpy as np, mu_bank
PLAYER = (('trumpet', (0,)), ('trumpet 2', (1,)), ('clarinet', (2, 3)), ('trombone', (5, 7)), ('horn', (8,)), ('snare drum', (11,)), ('bass drum', (12,)), ('tuba', (13,)))
SLIDE = (0, .080, .160, .235, .290, .330, .360)                                       # metres that the slide of the trombone is out in its seven positions (a real one: .08 more each; the arms of our people end before)
def position(k, was):
    """the position of a note: the smallest one, but the neighbour of the one before if that is as near"""
    p = [h - k for h in (46, 53, 58, 62, 65, 70) if 0 <= h - k < 7]; return min(p, key=lambda q: q + .35 * abs(q - was))
def drop(k, open_): return min([h - k for h in open_ if h >= k] or [0])
KEYS = (0, 2, 1, 3, 6, 5, 7)                                                           # which of three valves are down for so many half tones below the open tube: 1 first, 2 second, 4 third
OPEN = {0: (58, 65, 70, 74, 77, 82), 1: (58, 65, 70, 74, 77, 82), 4: (53, 57, 60, 63, 65, 67, 69, 70, 72), 7: (34, 41, 46, 50, 53, 58)}
def extra(i, k, was):
    if i in OPEN: return KEYS[min(drop(k, OPEN[i]), 6)]
    if i == 3: return position(k, was)
    if i == 2: return max(0, min(8, 8 - round((k - 58) % 19 * .45)))                   # clarinet: how many fingers are down, more for lower notes
    return 0
def main():
    z = np.load(os.path.join(mu_bank.WORK, 'music_band.npz'), allow_pickle=True); L = z['log']; T = float(z['length']); assert abs(T - 100) < 1e-6; out = []; n0 = 0; rows = []; first = []
    for i, (name, parts) in enumerate(PLAYER):
        q = np.concatenate([L[L[:, 0] == p] for p in parts]); q = q[np.argsort(q[:, 1])]; first.append(n0); was = 0; line = []
        for j, (_, t, d, k, v, _) in enumerate(q):
            nxt = q[j + 1, 1] if j + 1 < len(q) else T; t = max(t, 0.); d = min(d, max(nxt - t, .03)); was = extra(i, int(round(k)), was); line.append('{%d,%d,%d,%d,%d}' % (round(t * 1000 / 2), round(d * 1000 / 2), int(round(k)), round(v * 100), was))
        rows.append('    // ' + name + '\n    ' + ', '.join(line)); n0 += len(q)
    first.append(n0); h = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'core', 'gl_march.h')
    s = f'''// The march "Six One Four" as the eight people of the band play it: who, when, which note. Made by tool/march.py from the notes that were set for sounds/music/music_band.flac; do not edit.
#pragma once
#include <array>

namespace gl {{ namespace march {{

constexpr double kLength = {T:g}, kBeat = {60 / 115.2:.6f};                       // seconds of the loop, and of one of its 192 beats
enum Part : int {{ Trumpet, Trumpet2, Clarinet, Trombone, Horn, Snare, BassDrum, Tuba, kParts }};
/// start and length in steps of 2 ms, pitch (60 is c'), how strong (0 to 100), and what the hands do: three valves (1, 2, 4), the position of the slide (0 to 6), or how many fingers of the clarinet are down
struct Note {{ unsigned short start, length; unsigned char pitch, strong, hand; double from() const {{ return start * .002; }} double to() const {{ return (start + length) * .002; }} }};
constexpr std::array<double, 7> kSlide{{{{{', '.join('%g' % x for x in SLIDE)}}}}};             // metres that the slide of the trombone is out
constexpr std::array<int, kParts + 1> kFirst{{{{{', '.join(map(str, first))}}}}};
inline const Note* notes() {{ static const Note n[] = {{
''' + ',\n'.join(rows).replace('    // trumpet\n', '    // trumpet\n') + '''
    }; return n; }

}}  // namespace gl::march
'''
    open(h + '.new', 'w').write(s); os.replace(h + '.new', h); print(h, len(s), 'bytes', n0, 'notes', first)
if __name__ == '__main__': main()
