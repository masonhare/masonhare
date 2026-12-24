"""Build the three profile graphics from one public GitHub year calendar."""

import json
import math
import os
import urllib.request
import xml.etree.ElementTree as ET
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

ART = Path(__file__).parent / 'art'
SVG = 'http://www.w3.org/2000/svg'
ET.register_namespace('', SVG)
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
LEVELS = ['NONE', 'FIRST_QUARTILE', 'SECOND_QUARTILE', 'THIRD_QUARTILE', 'FOURTH_QUARTILE']
GREENS = ['#203044', '#0e603b', '#07934a', '#2cc962', '#8cfa97']
STARS = ['#70f5ce', '#73caff', '#ffd273']


@dataclass(frozen=True)
class Day:
    date: date
    count: int
    level: int

    @property
    def label(self):
        return f'{self.count} contribution' + ('' if self.count == 1 else 's')


def fetch(year):
    query = """
    query($from: DateTime!, $to: DateTime!) {
      user(login: "masonhare") {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date contributionCount contributionLevel } }
          }
        }
      }
    }
    """
    args = {'from': f'{year}-01-01T00:00:00Z', 'to': f'{year}-12-31T23:59:59Z'}
    req = urllib.request.Request('https://api.github.com/graphql',
        data=json.dumps({'query': query, 'variables': args}).encode(),
        headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
                 'Content-Type': 'application/json', 'User-Agent': 'masonhare-calendar'})
    with urllib.request.urlopen(req, timeout=30) as response:
        result = json.load(response)
    if result.get('errors'):
        raise RuntimeError(result['errors'][0]['message'])
    calendar = result['data']['user']['contributionsCollection']['contributionCalendar']
    days = [Day(date.fromisoformat(d['date']), d['contributionCount'],
                LEVELS.index(d['contributionLevel']))
            for w in calendar['weeks'] for d in w['contributionDays']]
    if sum(d.count for d in days) != calendar['totalContributions']:
        raise ValueError('Daily counts disagree with GitHub total')
    return days


class Calendar:
    def __init__(self, year, days):
        first = date(year, 1, 1)
        if (len(days) != (date(year + 1, 1, 1) - first).days or
                any(d.date != first + timedelta(days=i) or d.count < 0 or
                    (d.count == 0) != (d.level == 0) for i, d in enumerate(days))):
            raise ValueError('Incomplete or inconsistent calendar')
        self.year = year
        self.days = days
        self.start = first - timedelta(days=(first.weekday() + 1) % 7)
        self.weeks = (days[-1].date - self.start).days // 7 + 1
        self.total = sum(d.count for d in days)
        self.active = sum(bool(d.count) for d in days)
        self.headline = f'{self.total:,} contributions in {year}'

    def position(self, day, snake=False):
        col, row = divmod((day.date - self.start).days, 7)
        origin, width, top, height = (63, 936, 51, 18) if snake else (48, 780, 96, 15)
        return round(origin + width * col / (self.weeks - 1), 2), top + height * row


def load(name):
    return ET.parse(ART / (name + '.svg')).getroot()


def add(parent, tag, **attrs):
    el = ET.SubElement(parent, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})
    el.tail = '\n'
    return el


def mark(el, day):
    el.set('data-date', day.date.isoformat())
    el.set('data-count', str(day.count))
    el.set('data-level', str(day.level))


def legend(group, cal):
    group[0][0].text = f'GITHUB ACTIVITY  /  {cal.year}'
    group[0][1].text = f'{cal.total:,} contributions'
    group[0][2].text = f'{cal.active} stars · one per active day'


def orbit(i, n):
    # Distribute stars along spiral arms around the existing galaxy artwork.
    radius = 38 + 179 * math.sqrt((i + .5) / n)
    angle = i * 2.399963 + radius * .012
    return radius, angle


def frames(i, n, x, y, size):
    radius, angle = orbit(i, n)
    css = []
    for t in range(25, 96, 2):
        f = min(1, (t - 25) / 16, (95 - t) / 16)
        f = f * f * (3 - 2 * f)
        a = angle + (t - 60) * .043
        sx = 590 + radius * math.cos(a)
        sy = 137 + radius * (.42 * math.sin(a) - .19 * math.cos(a))
        px, py = x + f * (sx - x), y + f * (sy - y)
        scale = 1 + f * (size - 1)
        css.append(f'{t}%{{transform:translate({px:.2f}px,{py:.2f}px) scale({scale:.2f})}}')
    return f'@keyframes d{i}{{' + ''.join(css) + '}'


def atlas_entry(targets, day, x, y, star):
    label = day.date.strftime('%a, %b ') + f'{day.date.day}, {day.date.year}'
    entry = add(targets, 'g', **{'class': 'entry'})
    attrs = {'class': 'target', 'role': 'button', 'aria-label': f'{label}, {day.label}',
             'fill': 'transparent'}
    if star:
        add(entry, 'circle', cx=star[0], cy=star[1], r=9, tabindex=-1, **attrs)
    add(entry, 'rect', x=x-7.5, y=y-7.5, width=15, height=15, tabindex=0, **attrs)
    read = add(entry, 'g', **{'class': 'readout'})
    if star:
        add(read, 'circle', cx=star[0], cy=star[1], r=11, fill='none', stroke='white')
    add(read, 'rect', x=x-7, y=y-7, width=14, height=14, rx=3, fill='none', stroke='white')
    add(read, 'rect', x=42, y=242, width=282, height=55, rx=10, fill='#0b1c30', stroke='#65dfc1')
    add(read, 'text', x=183, y=265, font_size=16, font_weight='bold', fill='white').text = label
    add(read, 'text', x=183, y=284, font_size=14, fill='#79eed0').text = day.label


def galaxies(cal):
    v, a = load('vortex'), load('atlas')
    chart, art = v[2][5], a[2]
    chart[1].text = cal.headline
    chart[3].text = f'{cal.active} active days'
    art[-1].text = cal.headline
    key = v[2][-1]
    v[2].remove(key)
    legend(key, cal)
    legend(art[6], cal)
    css = []
    for day in cal.days:
        x, y = cal.position(day)
        if day.date.day == 1:
            month = day.date.strftime('%b')
            add(chart, 'text', x=x-6, y=76).text = month
            add(art, 'text', x=x-6, y=354, font_size=13, fill='#bcd4e8').text = month
        color = GREENS[day.level]
        mark(add(art, 'rect', x=x-6, y=y+274, width=12, height=12, rx=2.5, fill=color), day)
        star = None
        if day.count:
            i = len(css)
            kind = int(day.count > 1) + int(day.count >= 5)
            tint = STARS[kind]
            radius, angle = orbit(i, cal.active)
            star = (round(583 + radius * math.cos(angle), 2),
                    round(159 + radius * (.46 * math.sin(angle) - .22 * math.cos(angle)), 2))
            size = (3.2, 4.3, 5.5)[kind]
            g = add(art, 'g', transform=f'translate({star[0]} {star[1]}) scale({size})')
            add(g, 'circle', r=3.45, fill='url(#glow)')
            add(g, 'path', d='M0 -2.25Q.17 -.17 2 0Q.17 .17 0 2.25Q-.17 .17 -2 0Q-.17 -.17 0 -2.25', fill=tint)
            add(g, 'circle', r=.68, fill=tint)
            add(g, 'circle', r=.3, fill='white')
            css.append(frames(i, cal.active, x, y, (.45, .65, .85)[kind]))
            particle = add(v[2], 'g', style=f'animation-name:d{i};transform:translate({x}px,{y}px)',
                           **{'class': 'day'})
            add(particle, 'title').text = f'{day.date} · {day.label}'
            add(particle, 'circle', r=25, fill='url(#blue)', **{'class': 'light'})
            light = add(particle, 'g', fill=tint, **{'class': 'light'})
            add(light, 'circle', r=5)
            add(light, 'path', d='M0 -16L2 -2 16 0 2 2 0 16 -2 2 -16 0 -2 -2Z')
            add(light, 'circle', r=2, fill='white')
            tile = add(particle, 'g', **{'class': 'square'})
            mark(particle, day)
        else:
            tile = add(chart, 'g', transform=f'translate({x} {y})')
            mark(tile, day)
        add(tile, 'rect', x=-6, y=-6, width=12, height=12, rx=2.6, fill=color)
        atlas_entry(a[3], day, x, y+280, star)
    v[2].append(key)
    v[1][1].text += '\n' + '\n'.join(css)
    return v, a


def track(points):
    """Closed cubic path and distance at each tile for paced SVG motion."""
    tangents = []
    for i, p in enumerate(points):
        prev, nxt = points[i-1], points[(i+1) % len(points)]
        left, right = abs(p-prev), abs(nxt-p)
        direction = (p-prev)/left + (nxt-p)/right
        tangents.append(direction / max(.001, abs(direction)) * min(30, left*.34, right*.34))

    def xy(z):
        return f'{z.real:.2f} {z.imag:.2f}'

    path = 'M' + xy(points[0])
    lengths, distance = {}, 0
    for i, p in enumerate(points):
        j = (i+1) % len(points)
        end = points[j]
        lengths[p] = distance
        a, b = p + tangents[i], end - tangents[j]
        path += f'C{xy(a)} {xy(b)} {xy(end)}'
        last = p
        for k in range(1, 33):
            t = k / 32
            u = 1 - t
            cur = u**3*p + 3*u*u*t*a + 3*u*t*t*b + t**3*end
            distance += abs(cur - last)
            last = cur
    return path, lengths, distance


def snake(cal):
    s = load('activity')
    s[2].text = '@media(prefers-reduced-motion:reduce){.moving{display:none}.lit{opacity:1!important}}'
    s[1].text = f'{cal.headline} across {cal.active} active days. Three snakes follow the active dates.'
    labels, moving = s[6], s[-1]
    s.remove(moving)
    labels[3].text = f'{cal.active} active days'
    labels[4].set('x', '190')
    labels[4].text = cal.headline
    labels[5].set('x', '766')
    labels[5].text = 'Less'
    add(labels, 'text', x=946, y=199, fill='#d5deea').text = 'More'
    for i, icon in enumerate(labels[6:11]):
        icon.set('transform', f'translate({821+i*26} 193.8)')
    plain = labels[6][0][0]
    tiles = {}
    for day in cal.days:
        x, y = cal.position(day, snake=True)
        if day.date.day == 1:
            add(labels, 'text', x=x-7, y=27).text = day.date.strftime('%b')
        base = deepcopy(plain)
        base.set('x', str(x-7))
        base.set('y', str(y-7))
        mark(base, day)
        base.tail = '\n'
        s.append(base)
        if day.count:
            icon = deepcopy(labels[6+day.level][0][0])
            icon.set('class', 'lit')
            icon.set('transform', f'translate({x} {y})')
            tiles[complex(x, y)] = icon

    # Sweep the upper and lower halves in opposite directions, weaving within weeks.
    route = [complex(42, 99)]
    for upper in (True, False):
        xs = sorted({p.real for p in tiles if (p.imag < 105) == upper}, reverse=not upper)
        for i, x in enumerate(xs):
            column = [p for p in tiles if p.real == x and (p.imag < 105) == upper]
            route.extend(sorted(column, key=lambda z: z.imag, reverse=bool(i % 2)))
        if not xs:
            route.append(complex(520, 72 if upper else 135))
        if upper:
            route.append(complex(1016, 99))
    path, lengths, distance = track(route)
    s.find(".//*[@id='track']").set('d', path)
    # Keep body segment spacing consistent as the path grows. The original
    # three heads are 6.8 seconds apart on a 30-second reference clock.
    duration = distance / 86
    for motion in moving.iter(f'{{{SVG}}}animateMotion'):
        start = float(motion.get('begin')[:-1])
        motion.set('begin', f'{start*duration/30:.6f}s')
        motion.set('dur', f'{duration:.6f}s')
    for p, icon in tiles.items():
        phase = (lengths[p]/distance - 13.97138/30) % 1
        # Start each tile cycle at the first snake's arrival. Reset after
        # its tail passes, then repeat for the other two snakes.
        times = [0]
        values = [1]
        for head in (0, 6.8/30, 13.6/30):
            if head:
                times.append(head)
                values.append(1)
            times.extend([head+.001, head+.091, head+.112])
            values.extend([0, 0, 1])
        times.append(1)
        values.append(1)
        add(icon, 'animate', attributeName='opacity',
            keyTimes=';'.join(f'{t:.6f}' for t in times), values=';'.join(map(str, values)),
            dur=f'{duration:.6f}s', begin=f'{(phase-1)*duration:.6f}s', repeatCount='indefinite')
        s.append(icon)
    s.append(moving)
    return s


def render(cal):
    vortex, atlas = galaxies(cal)
    result = {}
    for name, root in [('vortex', vortex), ('atlas', atlas), ('activity', snake(cal))]:
        data = ET.tostring(root, encoding='utf-8') + b'\n'
        svg = ET.fromstring(data)
        actual = {el.get('data-date'): (int(el.get('data-count')), int(el.get('data-level')))
                  for el in svg.iter() if el.get('data-date')}
        if actual != {str(d.date): (d.count, d.level) for d in cal.days}:
            raise ValueError(f'{name} does not match GitHub')
        result[name + '.svg'] = data
    return result


if __name__ == '__main__':
    year = date.today().year  # Actions uses the profile's Pacific time zone.
    calendar = Calendar(year, fetch(year))
    print(calendar.headline, calendar.active, 'active days,', calendar.weeks, 'weeks')
    for filename, content in render(calendar).items():
        Path(filename).write_bytes(content)
