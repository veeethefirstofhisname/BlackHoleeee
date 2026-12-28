# reads a SoundFont 2 bank: which recording a preset uses for a key and a force, with its loop, pitch, place and envelope
import numpy as np, struct
GEN = {5: 'modenv_pitch', 7: 'modenv_fc', 8: 'fc', 9: 'q', 17: 'pan', 34: 'attack', 35: 'hold', 36: 'decay', 37: 'sustain', 38: 'release', 41: 'inst', 43: 'keys', 44: 'vels', 48: 'atten', 51: 'coarse', 52: 'fine', 53: 'sample', 54: 'mode', 56: 'scale', 58: 'root', 0: 's0', 1: 's1', 2: 'l0', 3: 'l1', 4: 's0c', 45: 'l0c', 50: 'l1c', 12: 's1c'}
ADDS = {'pan', 'atten', 'coarse', 'fine', 'attack', 'hold', 'decay', 'sustain', 'release', 'fc', 'q', 'modenv_fc', 'modenv_pitch'}


class Bank:
    def __init__(self, path):
        self.map = np.memmap(path, dtype=np.uint8, mode='r'); self.c = {}; b = self.map
        def walk(a, e):
            while a + 8 <= e:
                k = bytes(b[a:a + 4]).decode('latin1'); n = struct.unpack('<I', bytes(b[a + 4:a + 8]))[0]
                if k in ('RIFF', 'LIST'): walk(a + 12, a + 8 + n)
                else: self.c[k] = (a + 8, n)
                a += 8 + n + (n & 1)
        walk(0, len(b))
        def tab(k, t): a, n = self.c[k]; return np.frombuffer(bytes(b[a:a + n]), dtype=t)
        self.phdr = tab('phdr', [('name', 'S20'), ('prog', '<u2'), ('bank', '<u2'), ('bag', '<u2'), ('x', '<u4', 3)]); self.pbag = tab('pbag', '<u2').reshape(-1, 2); self.pgen = tab('pgen', '<u2').reshape(-1, 2)
        self.inst = tab('inst', [('name', 'S20'), ('bag', '<u2')]); self.ibag = tab('ibag', '<u2').reshape(-1, 2); self.igen = tab('igen', '<u2').reshape(-1, 2)
        self.shdr = tab('shdr', [('name', 'S20'), ('a', '<u4'), ('e', '<u4'), ('l0', '<u4'), ('l1', '<u4'), ('rate', '<u4'), ('root', 'u1'), ('corr', 'i1'), ('link', '<u2'), ('type', '<u2')]); a, n = self.c['smpl']; self.pcm = np.frombuffer(self.map[a:a + (n & ~1)], dtype='<i2')

    @staticmethod
    def zones(bag, gen, a, e, last):
        out, base = [], {}
        for z in range(a, e):
            g = {}
            for k, v in gen[bag[z][0]:bag[z + 1][0]]:
                n = GEN.get(int(k))
                if n: g[n] = (int(v) & 255, int(v) >> 8) if n in ('keys', 'vels') else int(v) if n in ('inst', 'sample', 'root', 'mode') else int(np.int16(v))
            if last not in g:
                if z == a: base = g
                continue
            out.append({**base, **g})
        return out

    def names(self): return [(int(p['bank']), int(p['prog']), p['name'].split(b'\0')[0].decode('latin1')) for p in self.phdr[:-1]]

    def preset(self, bank, prog):
        out = []
        for i, p in enumerate(self.phdr[:-1]):
            if (p['bank'], p['prog']) != (bank, prog): continue
            for pz in self.zones(self.pbag, self.pgen, p['bag'], self.phdr[i + 1]['bag'], 'inst'):
                n = pz['inst']
                for z in self.zones(self.ibag, self.igen, self.inst[n]['bag'], self.inst[n + 1]['bag'], 'sample'):
                    k = [max(pz.get('keys', (0, 127))[0], z.get('keys', (0, 127))[0]), min(pz.get('keys', (0, 127))[1], z.get('keys', (0, 127))[1])]; v = [max(pz.get('vels', (0, 127))[0], z.get('vels', (0, 127))[0]), min(pz.get('vels', (0, 127))[1], z.get('vels', (0, 127))[1])]
                    if k[0] > k[1] or v[0] > v[1]: continue
                    s = self.shdr[z['sample']]; q = {'keys': k, 'vels': v}
                    for g in ADDS: q[g] = z.get(g, {'attack': -12000, 'hold': -12000, 'decay': -12000, 'release': -12000, 'fc': 13500}.get(g, 0)) + pz.get(g, 0)
                    q['name'] = s['name'].split(b'\0')[0].decode('latin1'); q['rate'] = int(s['rate']); q['root'] = z['root'] if z.get('root', 255) < 128 else int(s['root']); q['scale'] = z.get('scale', 100); q['loop'] = z.get('mode', 0) & 1; q['type'] = int(s['type'])
                    q['cents'] = q['coarse'] * 100 + q['fine'] + int(s['corr']); q['s0'] = int(s['a']) + z.get('s0', 0) + 32768 * z.get('s0c', 0); q['s1'] = int(s['e']) + z.get('s1', 0) + 32768 * z.get('s1c', 0); q['l0'] = int(s['l0']) + z.get('l0', 0) + 32768 * z.get('l0c', 0) - q['s0']; q['l1'] = int(s['l1']) + z.get('l1', 0) + 32768 * z.get('l1c', 0) - q['s0']
                    out.append(q)
        return out

    def wave(self, q): return self.pcm[q['s0']:q['s1']].astype(np.float32) / 32768
