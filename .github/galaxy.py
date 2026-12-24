"""Deterministic spiral layout and SVG effects shared by the profile and atlas."""

import math
import random
import xml.etree.ElementTree as ET
from dataclasses import dataclass

STARS = ['#70f5ce', '#73caff', '#ffd273']
CENTER = (590, 137)
ATLAS = (583, 159)
ARMS = 2


def spiral(radius, arm):
    # Match the two original dust arms, including their wider outer turns.
    return math.pi * arm + 5 * math.log1p(radius / 92.5)


def plane(t, atlas=False):
    if atlas:
        return math.radians(-14), .5
    # Same precession as the original 16-second CSS lean animation.
    tilt = -12.609 - 8.01 * math.sin((t - 8.12) * .063)
    compression = .425 - .115 * math.sin((t + .63) * math.tau / 66)
    return math.radians(tilt), compression


def add(parent, tag, **attrs):
    el = ET.SubElement(parent, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})
    el.tail = '\n'
    return el


@dataclass(frozen=True)
class Orbit:
    radius: float
    angle: float

    @property
    def speed(self):
        # Faster inner turns gently wind up the spiral during the reveal.
        return .058 - .000105 * (self.radius - 75)

    def wave(self, t):
        return (self.radius - 75) * .061 - (t - 60) * .305

    def project(self, t=60, atlas=False):
        a = self.angle + (t - 60) * self.speed
        # A travelling radial oscillation keeps opposite arms in phase.
        radius = self.radius + 6 * math.sin(self.wave(t))
        depth = math.sin(a)
        x = radius * math.cos(a)
        tilt, compression = plane(t, atlas)
        y = radius * depth * compression
        cx, cy = ATLAS if atlas else CENTER
        return (round(cx + x*math.cos(tilt) - y*math.sin(tilt), 2),
                round(cy + x*math.sin(tilt) + y*math.cos(tilt), 2), depth)


def layout(n):
    """Grow opposing logarithmic spirals without moving earlier active days."""
    orbits = []
    slots = 27
    # Seven pairs of arms hold up to 378 days. Visit every third pair
    # so the next layer starts in open space between existing arms.
    offset = math.pi * 3 / 7
    for i in range(n):
        pair, arm = divmod(i, ARMS)
        band, step = divmod(pair, slots)
        # A stride coprime to the slot count fills every radius once per arm.
        u = ((step * 10 + 13) % slots) / (slots - 1)
        radius = 74 + 135 * u
        angle = spiral(radius, arm) + .011*(radius-146) + band*offset
        orbits.append(Orbit(radius, angle))
    # Measure spacing at the actual projected keyframes and in the interactive atlas.
    gaps = [100.] * n
    for t in [*range(41, 80, 2), None]:
        points = [o.project(t or 60, atlas=t is None)[:2] for o in orbits]
        for i, point in enumerate(points):
            for j in range(i):
                gap = math.dist(point, points[j])
                if gap < gaps[i]:
                    gaps[i] = gap
                if gap < gaps[j]:
                    gaps[j] = gap
    return list(zip(orbits, gaps))


def frames(i, orbit, x, y, scale):
    css = []
    wake = []
    heading = 0
    for t in range(25, 96, 2):
        f = min(1, (t - 25) / 16, (95 - t) / 16)
        f = f*f*(3 - 2*f)
        sx, sy, depth = orbit.project(t)
        # Bend the transition toward the orbit and restore exact calendar coordinates.
        arc = 4*f*(1-f) * math.sin(orbit.angle)
        px = x + f*(sx-x) + 20*arc
        py = y + f*(sy-y) + 36*arc
        crest = (.5 + .5*math.cos(orbit.wave(t)))**6
        size = 1 + f*(scale*(.91 + .1*depth + .32*crest)-1)
        css.append(f'{t}%{{transform:translate({px:.2f}px,{py:.2f}px) scale({size:.3f})}}')
        if 39 <= t <= 81:
            # Project the recent orbit onto the tilted disk. Unwrap angles so
            # the tapered streak never flips when it crosses +/-180 degrees.
            bx, by, _ = orbit.project(t-2.6)
            heading += math.remainder(math.atan2(sy-by, sx-bx) - heading, math.tau)
            length = math.hypot(sx-bx, sy-by) / 20 if 39 < t < 81 else 0
            wake.append(f'{t}%{{transform:rotate({heading:.3f}rad) scaleX({length:.3f})}}')
    return (f'@keyframes d{i}{{' + ''.join(css) + '}' +
            f'@keyframes w{i}{{' + ''.join(wake) + '}')


def gradient(defs, name, stops):
    g = add(defs, 'radialGradient', id=name)
    for offset, color, opacity in stops:
        add(g, 'stop', offset=offset, stop_color=color, stop_opacity=opacity)


def optics(defs):
    gradient(defs, 'aureole', [(0, '#bcfaff', 1), (.28, '#54bfff', .5), (1, '#2976ff', 0)])
    gradient(defs, 'haze', [(0, '#ffc27a', .66), (.27, '#995c5c', .28),
                             (.63, '#385ecd', .2), (1, '#619aff', 0)])
    for name, tint in [('mist', '#477ee9'), ('violet', '#9f73ed'),
                       ('frost', '#94d9ff'), ('ember', '#ffb16e'), ('dust', '#010616')]:
        gradient(defs, name, [(0, tint, .92), (.37, tint, .48), (1, tint, 0)])


def star(group, count, kind, i):
    """Original four-point contribution stars with activity-sensitive light."""
    power = math.log1p(count)
    if group.get('class') == 'light':
        add(group, 'path', d='M0 -1 Q-9 -.5 -20 .85 Q-8 1 0 1Z',
            fill=STARS[kind], opacity='.57', style=f'transform:scaleX(0);animation:w{i} 16s linear infinite')
    group = add(group, 'g', transform='scale(.61)')
    glow = add(group, 'g', style=f'animation:pulse {3.2+i%9*.31:.2f}s ease-in-out -{i%11*.43:.2f}s infinite alternate')
    add(glow, 'circle', r=round(20+1.7*power, 2), fill='url(#aureole)')
    if count >= 10:
        add(glow, 'path', d='M-7 -7L0 -.7 7 -7 .7 0 7 7 0 .7 -7 7 -.7 0Z',
            fill='#fff3b0', opacity=round(.65*count/(count+30), 3))
    add(group, 'path', d='M0 -14L1.8 -1.8 14 0 1.8 1.8 0 14 -1.8 1.8 -14 0 -1.8 -1.8Z',
        fill=STARS[kind])
    add(group, 'circle', r=round(3.9+.24*power, 2), fill=STARS[kind])
    add(group, 'circle', r=round(1.42+.16*power, 2), fill='white')


def clouds(disk, cal, atlas):
    """Ragged gas ridges and cool blue clusters behind the original star dust."""
    rng = random.Random(714)
    energy = cal.total / (cal.total + 450)
    # Leave both original sun circles and all ten independently turning rings intact.
    scene = ET.Element('g', {} if atlas else {'style': 'animation:ring8 16s linear infinite'})
    disk.insert(0, scene)
    add(scene, 'circle', r=280, fill='url(#haze)')
    for arm in range(ARMS):
        for j in range(100):
            r = 32 + j * 2.36
            a = spiral(r, arm) + rng.gauss(0, .19)
            x, y = r*math.cos(a), r*math.sin(a)
            fade = min(1, (r-30)/52, (276-r)/65)
            color = rng.choice(('mist', 'frost', 'mist', 'violet'))
            add(scene, 'circle', cx=round(x, 1), cy=round(y, 1), r=rng.randint(24, 59),
                fill=f'url(#{color})', opacity=round(fade*(.11+.10*energy), 3))
        for lane in range(4):
            # Dark lanes cut into the luminous edges. A correlated random walk
            # branches into smaller knots instead of tracing a smooth line.
            offset = 0
            for j in range(122):
                r = 46 + j * 1.74
                offset = .88*offset + rng.gauss(0, 2.1)
                a = spiral(r, arm) + (-.46, -.14, .12, .53)[lane] + offset/r
                x, y = r*math.cos(a), r*math.sin(a)
                shade = lane in (0, 3)
                tint = 'dust' if shade else rng.choice(('frost', 'mist', 'violet'))
                fade = min(1, (r-44)/48, (270-r)/65)
                alpha = (.39 if shade else .12+.1*energy)*fade
                add(scene, 'circle', cx=round(x, 1), cy=round(y, 1), r=rng.randint(7, 22),
                    fill=f'url(#{tint})', opacity=round(alpha, 3))

    # Granular dust pockets, warm nurseries and clusters of pinpoints.
    # Batch points by color so the browser rotates just one group of paths.
    grains = [[] for _ in range(5)]
    for i in range(195):
        r = rng.uniform(78, 248)
        a = spiral(r, i % ARMS) + rng.gauss(0, .45)
        x, y = r*math.cos(a), r*math.sin(a)
        spread = rng.uniform(2, 12)
        tone = rng.choice((0, 0, 1, 2, 3))
        if tone == 3:
            add(scene, 'circle', cx=round(x, 1), cy=round(y, 1), r=round(2*spread, 1),
                fill='url(#ember)', opacity='.21')
        for j in range(int(24 + energy*54)):
            px, py = x+rng.gauss(0, spread), y+rng.gauss(0, spread)
            grains[4 if j % 6 == 0 else tone].append(f'M{px:.1f} {py:.1f}h.01')
    for dots, (tint, size, alpha) in zip(grains, (
            ('#89bdff', 1.6, .32), ('#c0e8ff', 1.1, .60), ('#8a99ff', 2.2, .24),
            ('#ffddad', 1.2, .49), ('#eefaff', .7, .87))):
        add(scene, 'path', d=''.join(dots), fill='none', stroke=tint,
            stroke_linecap='round', stroke_width=size, opacity=alpha)
    filaments(scene)
    if not atlas:
        add(scene, 'circle', r=103, fill='url(#sun)', opacity='.72')


def filaments(scene):
    """Build branching dust lanes from wisps at three different scales."""
    rng = random.Random(178)
    palette = [('#4775d7', .074, 12), ('#659cff', .16, 4.3), ('#9edaff', .4, 1.45),
               ('#15152c', .28, 8), ('#040a19', .24, 2.4), ('#caf2ff', .72, .75)]
    batches = [[] for _ in palette]
    for i in range(280):
        radius = rng.uniform(83, 249)
        angle = spiral(radius, i % 2) + rng.gauss(0, .55)
        shadow = i % 4 == 0
        for j in range(15):
            radius += rng.gauss(0, 3)
            angle += rng.uniform(-.025, .052)
            for k in range(5):
                r = max(65, radius + rng.gauss(0, 5))
                t = angle + rng.gauss(0, .041)
                tone = (3 if k == 0 else 4) if shadow else (0, 1, 1, 2, 5)[k]
                batches[tone].append(f'M{r*math.cos(t):.1f} {r*math.sin(t):.1f}h.01')
    for (tint, opacity, size), dots in zip(palette, batches):
        add(scene, 'path', d=''.join(dots), fill='none', stroke=tint, opacity=opacity,
            stroke_width=size, stroke_linecap='round')


def background(group):
    """Drifting, distant clusters without image requests or embedded bitmaps."""
    rng = random.Random(197)
    for i in range(18):
        x = rng.choice((155, 760)) + rng.randint(-120, 120)
        y = rng.randint(-10, 170)
        add(group, 'ellipse', cx=x, cy=y, rx=rng.randint(70, 180), ry=rng.randint(33, 74),
            fill='url(#violet)' if i%2 else 'url(#mist)', opacity='.115')
    for width, opacity in [(.45, .55), (.82, .8)]:
        dust = []
        for i in range(440):
            y = rng.uniform(-18, 169)
            x = rng.gauss(819-y*.73, 57) if i%2 else rng.uniform(0, 960)
            dust.append(f'M{x:.1f} {y:.1f}h.01')
        add(group, 'path', d=''.join(dust), fill='none', stroke='#9fbefc',
            stroke_width=width, stroke_linecap='round', opacity=opacity)
    # The old background bitmap was blocked in GitHub's standalone viewer.
    # Use a distant, uneven ribbon of dust in the same part of the frame.
    mist, stars = [], []
    for i in range(190):
        y = rng.uniform(-15, 154)
        x = 825 - y*1.14 + 18*math.sin(y*.06) + rng.gauss(0, 33)
        if i % 4 == 0:
            add(group, 'ellipse', cx=round(x, 1), cy=round(y, 1),
                rx=32, ry=21, fill='url(#violet)', opacity='.085')
        for j in range(20):
            px = x + rng.gauss(0, 11)
            py = y + rng.gauss(0, 7)
            (stars if j%3 else mist).append(f'M{px:.1f} {py:.1f}h.01')
    for dots, width, alpha in [(mist, 3.5, .08), (stars, .65, .53)]:
        add(group, 'path', d=''.join(dots), fill='none', stroke='#aac8fc',
            stroke_width=width, stroke_linecap='round', opacity=alpha)


def configure(v, a, cal):
    style = '@keyframes pulse{from{opacity:.78}to{opacity:1}}'
    for defs in (v[1], a[1]):
        defs.find('{http://www.w3.org/2000/svg}style').text += style
        optics(defs)
    background(v[2][1][0])
    clouds(v[2][4][0][0], cal, atlas=False)
    clouds(a[2][7], cal, atlas=True)
