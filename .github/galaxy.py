"""Deterministic spiral layout and SVG effects shared by the profile and atlas."""

import math
import random
import xml.etree.ElementTree as ET
from dataclasses import dataclass

STARS = ['#55ffcb', '#6acbff', '#ffc560']
CENTER = (586, 137)
ATLAS = (586, 159)
TILT = math.radians(-12)
ARMS = 3


def add(parent, tag, **attrs):
    el = ET.SubElement(parent, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})
    el.tail = '\n'
    return el


def spiral(radius, arm):
    return math.tau * arm / ARMS + 2.52 * math.log(radius / 217) + .15


@dataclass(frozen=True)
class Orbit:
    radius: float
    angle: float

    @property
    def speed(self):
        return .018 + .015 * (1 - self.radius / 250)

    def project(self, t=60, atlas=False):
        a = self.angle + (t - 60) * self.speed
        depth = math.sin(a)
        x = self.radius * math.cos(a)
        y = self.radius * depth * (.5 if atlas else .442)
        cx, cy = ATLAS if atlas else CENTER
        return (round(cx + x*math.cos(TILT) - y*math.sin(TILT), 2),
                round(cy + x*math.sin(TILT) + y*math.cos(TILT), 2), depth)

    def separation(self, other):
        # Bound the closest approach across the visible orbit. The tilt is
        # a rotation, so only the disk's foreshortening can shrink the gap.
        delta = abs(math.remainder(self.angle - other.angle, math.tau))
        delta = max(0, delta - 20 * abs(self.speed - other.speed))
        return math.hypot(self.radius - other.radius,
                          2*math.sqrt(self.radius*other.radius)*math.sin(delta/2)) * .442


def layout(n):
    """Prefer the luminous arms, widening into the disk as the year fills."""
    rng = random.Random(821)
    orbits = []
    for i in range(n):
        gap = min(24, 127 / math.sqrt(i+1))
        best = -1
        for k in range(40):
            r = math.sqrt(rng.uniform(52**2, 239**2))
            angle = spiral(r, i % ARMS) + rng.gauss(0, .065 + .025*k)
            candidate = Orbit(r, angle)
            space = min((candidate.separation(p) for p in orbits), default=100)
            if space > best:
                best, chosen = space, candidate
            if space >= gap:
                break
        orbits.append(chosen)
    # Keep bright cores separated even in a fully populated leap year.
    return [(p, min((p.separation(q) for q in orbits if q is not p), default=100))
            for p in orbits]


def frames(i, orbit, x, y, scale):
    css = []
    for t in range(25, 96, 2):
        f = min(1, (t - 25) / 16, (95 - t) / 16)
        f = f*f*(3 - 2*f)
        sx, sy, depth = orbit.project(t)
        # Bend the transition toward the orbit and restore exact calendar coordinates.
        arc = 4*f*(1-f) * math.sin(orbit.angle)
        px = x + f*(sx-x) + 20*arc
        py = y + f*(sy-y) + 36*arc
        size = 1 + f*(scale*(1 + .11*depth)-1)
        css.append(f'{t}%{{transform:translate({px:.2f}px,{py:.2f}px) scale({size:.3f})}}')
    return f'@keyframes d{i}{{' + ''.join(css) + '}'


def gradient(defs, name, stops):
    g = add(defs, 'radialGradient', id=name)
    for offset, color, opacity in stops:
        add(g, 'stop', offset=offset, stop_color=color, stop_opacity=opacity)


def optics(defs):
    for i, tint in enumerate(STARS):
        gradient(defs, f'halo{i}', [(0, '#ffffff', .96), (.1, tint, .85),
                                     (.27, tint, .38), (.55, tint, .12), (1, tint, 0)])
    gradient(defs, 'core', [(0, '#ffffff', 1), (.12, '#fffced', 1),
                            (.28, '#ffe4aa', .96), (.44, '#ffac61', .64),
                            (.67, '#ff7862', .23), (1, '#ff638f', 0)])
    gradient(defs, 'diskLight', [(0, '#ffe9b0', .9), (.16, '#ec8769', .5),
                                 (.34, '#985ae9', .34), (.72, '#204cbf', .25),
                                 (1, '#13164b', 0)])
    for name, tint in [('mist', '#4485ff'), ('violet', '#b569ff'), ('frost', '#83dbff')]:
        gradient(defs, name, [(0, tint, .8), (.34, tint, .44), (1, tint, 0)])


def star(group, count, kind, i):
    """The diffraction rays, core and halo grow continuously with activity."""
    power = math.log1p(count)
    tint = STARS[kind]
    glow = add(group, 'g', style=f'animation:pulse {3.2+i%9*.31:.2f}s ease-in-out -{i%11*.43:.2f}s infinite alternate')
    add(glow, 'circle', r=round(14+3.4*power, 2), fill=f'url(#halo{kind})',
        opacity=round(.54 + .45 * count/(count+7), 3))
    if count >= 5:
        add(glow, 'path', d='M-14 0L0 -.7 14 0 0 .7Z', fill=tint, opacity='.86',
            transform=f'scale({.78+power*.18:.2f} 1)')
    if count >= 10:
        add(glow, 'path', d='M-7 -7L0 -.7 7 -7 .7 0 7 7 0 .7 -7 7 -.7 0Z',
            fill='#fff3b0', opacity=round(count/(count+30), 3))
    add(group, 'path', d='M0 -10Q.55 -.7 8.5 0Q.55 .7 0 10Q-.55 .7 -8.5 0Q-.55 -.7 0 -10',
        fill=tint)
    add(group, 'path', d='M0 -7Q.5 -.45 6 0Q.5 .45 0 7Q-.5 .45 -6 0Q-.5 -.45 0 -7',
        fill='#ffffff')
    add(group, 'circle', r=round(1.7+.17*power, 2), fill='white')


def layer(parent, speed, atlas):
    if atlas:
        return add(parent, 'g')
    # All layers align with the interactive chart at 60% of the animation.
    return add(parent, 'g', style=f'animation:spin 16s linear infinite;--s:{-60*speed:.6f}rad;--e:{40*speed:.6f}rad')


def nebula(defs, parent, cal, atlas=False):
    """Draw gas, dust and the central bulge separately from the data stars."""
    optics(defs)
    rng = random.Random(714)
    energy = cal.total / (cal.total + 450)
    cx, cy = ATLAS if atlas else CENTER
    disk = add(parent, 'g', transform=f'translate({cx} {cy}) rotate(-12) scale(1 {".5" if atlas else ".442"})')
    add(disk, 'circle', r=298, fill='url(#diskLight)')
    gas = layer(disk, .022, atlas)
    for arm in range(ARMS):
        # Overlapping translucent gas clouds give the arms ragged edges.
        for j in range(76):
            r = 24 + j*3.35
            a = spiral(r, arm) + rng.gauss(0, .053)
            tint = rng.choice(('mist', 'violet', 'mist', 'frost'))
            alpha = (1 - (r/282)**3) * (.16 + .16*energy)
            add(gas, 'circle', cx=round(r*math.cos(a), 1), cy=round(r*math.sin(a), 1),
                r=rng.randint(22, 57), fill=f'url(#{tint})', opacity=round(alpha, 3))
        # Thin branching filaments. The shaded edge separates adjacent arms.
        for j in range(32):
            start = rng.uniform(28, 174)
            length = min(256-start, rng.uniform(30, 112))
            offset = rng.gauss(0, .094)
            points = []
            for k in range(26):
                r = start + length*k/25
                a = spiral(r, arm) + offset + .024*math.sin(k*.43+arm)
                points.append(f'{r*math.cos(a):.1f} {r*math.sin(a):.1f}')
            add(gas, 'path', d='M'+'L'.join(points), fill='none', stroke_linecap='round',
                stroke=rng.choice(('#6aaaff', '#d2f4ff', '#121331', '#9b84ff')),
                stroke_width=rng.choice((.6, 1, 2, 4, 7)), opacity=round(rng.uniform(.04, .15), 3))
    # Batch fine dust by color and radius band to keep the SVG lightweight.
    for lo, hi in ((22, 98), (98, 177), (177, 267)):
        dust = layer(disk, Orbit((lo+hi)/2, 0).speed, atlas)
        for width, color, opacity, density in [
                (.8, '#9bbaff', .5, 1230), (1.3, '#8feaff', .54, 480),
                (1.6, '#edeaff', .75, 170), (2.2, '#ffc7aa', .47, 60)]:
            dots = []
            for j in range(int(density*(.66 + energy))):
                r = rng.uniform(lo, hi)
                a = spiral(r, j % ARMS) + rng.gauss(0, .1 if j%5 else .34)
                dots.append(f'M{r*math.cos(a):.1f} {r*math.sin(a):.1f}h.01')
            add(dust, 'path', d=''.join(dots), fill='none', stroke=color,
                stroke_linecap='round', stroke_width=width, opacity=opacity)
        # Knots of gas along the arm edges break up the smooth spiral.
        for j in range(40):
            r = rng.uniform(lo, hi)
            a = spiral(r, j % ARMS) + rng.gauss(0, .16)
            knot = add(dust, 'g', transform=f'translate({r*math.cos(a):.1f} {r*math.sin(a):.1f})')
            color = rng.choice(('violet', 'violet', 'frost', 'mist'))
            for k in range(4):
                add(knot, 'circle', cx=round(rng.gauss(0, 8), 1), cy=round(rng.gauss(0, 8), 1),
                    r=rng.randint(5, 22), fill=f'url(#{color})', opacity=round(.12+energy*.25, 2))
    add(disk, 'circle', r=102, fill='url(#core)', opacity='.88')
    nucleus = add(parent, 'g', transform=f'translate({cx} {cy})')
    add(nucleus, 'circle', r=round(33+energy*18, 2), fill='url(#core)')
    add(nucleus, 'ellipse', rx=116, ry=3.5, fill='url(#core)', opacity='.74')
    add(nucleus, 'ellipse', rx=1.4, ry=34, fill='url(#core)', opacity='.76')
    add(nucleus, 'ellipse', rx=10, ry=5, fill='#fffef3')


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


def configure(v, a, cal):
    # Keep the existing starfield, meteors, keyboard animation and chart.
    # The galaxy itself uses identical geometry in the banner and atlas.
    style = """
@keyframes spin{from{transform:rotate(var(--s))}to{transform:rotate(var(--e))}}
@keyframes pulse{from{opacity:.68}to{opacity:1}}
"""
    v[1][1].text += style
    a[1][0].text += style
    cloud = v[2][4]
    nebula(v[1], cloud, cal)
    background(v[2][1][0])
    atlas_cloud = a[2][7]
    nebula(a[1], atlas_cloud, cal, atlas=True)
