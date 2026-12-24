"""Build the profile graphics from GitHub's public contribution calendars."""

import json
import math
import os
import urllib.request
import xml.etree.ElementTree as ET
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from galaxy import add, configure, frames, layout, star as draw_star
from streak import streak_card
from insights import insights

ART = Path(__file__).parent / 'art'
SVG = 'http://www.w3.org/2000/svg'
ET.register_namespace('', SVG)
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
LEVELS = ['NONE', 'FIRST_QUARTILE', 'SECOND_QUARTILE', 'THIRD_QUARTILE', 'FOURTH_QUARTILE']
GREENS = ['#203044', '#0e603b', '#07934a', '#2cc962', '#8cfa97']


@dataclass(frozen=True)
class Day:
    date: date
    count: int
    level: int

    @property
    def label(self):
        return f'{self.count} contribution' + ('' if self.count == 1 else 's')


def graphql(query, args):
    req = urllib.request.Request('https://api.github.com/graphql',
        data=json.dumps({'query': query, 'variables': args}).encode(),
        headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
                 'Content-Type': 'application/json', 'User-Agent': 'masonhare-calendar'})
    with urllib.request.urlopen(req, timeout=30) as response:
        result = json.load(response)
    if result.get('errors'):
        raise RuntimeError(result['errors'][0]['message'])
    return result['data']['user']


def fetch(year):
    query = """
    query($from: DateTime!, $to: DateTime!) {
      user(login: "masonhare") {
        createdAt
        contributionsCollection(from: $from, to: $to) {
          totalCommitContributions
          totalIssueContributions
          totalPullRequestContributions
          totalPullRequestReviewContributions
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date contributionCount contributionLevel } }
          }
        }
      }
    }
    """
    args = {'from': f'{year}-01-01T00:00:00Z', 'to': f'{year}-12-31T23:59:59Z'}
    user = graphql(query, args)
    collection = user['contributionsCollection']
    calendar = collection['contributionCalendar']
    days = [Day(date.fromisoformat(d['date']), d['contributionCount'],
                LEVELS.index(d['contributionLevel']))
            for w in calendar['weeks'] for d in w['contributionDays']]
    if sum(d.count for d in days) != calendar['totalContributions']:
        raise ValueError('Daily counts disagree with GitHub total')
    cal = Calendar(year, days)
    cal.work = {key: collection[f'total{key}Contributions']
                for key in ('Commit', 'Issue', 'PullRequest', 'PullRequestReview')}
    return date.fromisoformat(user['createdAt'][:10]), cal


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


def mark(el, day):
    el.set('data-date', day.date.isoformat())
    el.set('data-count', str(day.count))
    el.set('data-level', str(day.level))


def legend(group, cal):
    group[0][0].text = f'GITHUB ACTIVITY  /  {cal.year}'
    group[0][1].text = f'{cal.total:,} contributions'
    unit = 'star' if cal.active == 1 else 'stars'
    group[0][2].text = f'{cal.active} {unit} · one per active day'
    for i, row in enumerate(group[0][3]):
        row[0].set('transform', f'scale({(.62, .78, 1.05)[i]})')
        draw_star(row[0], (1, 3, 8)[i], i, i)


def atlas_entry(targets, day, x, y, star):
    label = day.date.strftime('%a, %b ') + f'{day.date.day}, {day.date.year}'
    entry = add(targets, 'g', **{'class': 'entry'})
    attrs = {'class': 'target', 'role': 'button', 'aria-label': f'{label}, {day.label}',
             'fill': 'transparent'}
    if star:
        add(entry, 'circle', cx=star[0], cy=star[1], r=star[2], tabindex=-1, **attrs)
    add(entry, 'rect', x=x-7.5, y=y-7.5, width=15, height=15, tabindex=0, **attrs)
    read = add(entry, 'g', **{'class': 'readout'})
    if star:
        # Keep the trace on the right side of the atlas above the calendar
        # so it cannot cross the legend or cover the date readout.
        link = f'M{star[0]} {star[1]} V305 C{star[0]} 336 {x} 307 {x} {y}'
        add(read, 'path', d=link, fill='none', stroke='#0a1022', stroke_width=3, opacity=.72)
        add(read, 'path', d=link, fill='none', stroke='#a6ffe5', stroke_width=1.4,
            stroke_dasharray='2 4', stroke_linecap='round')
        add(read, 'circle', cx=star[0], cy=star[1], r=star[2]+1, fill='none', stroke='white')
    add(read, 'rect', x=x-7, y=y-7, width=14, height=14, rx=3, fill='none', stroke='white')
    add(read, 'rect', x=42, y=242, width=282, height=55, rx=10, fill='#0b1c30', stroke='#65dfc1')
    add(read, 'text', x=183, y=265, font_size=16, font_weight='bold', fill='white').text = label
    add(read, 'text', x=183, y=284, font_size=14, fill='#79eed0').text = day.label


def galaxies(cal):
    v, a = load('vortex'), load('atlas')
    configure(v, a, cal)
    positions = layout(cal.active)
    chart, art = v[2][5], a[2]
    chart[1].text = cal.headline
    chart[3].text = f'{cal.active} active days'
    art[-1].text = cal.headline
    if cal.active:
        peak = max(cal.days, key=lambda d: d.count)
        label = f'Peak day   {peak.date:%b} {peak.date.day}  ·  {peak.label}'
        add(art, 'text', x=834, y=496, text_anchor='end', font_size=12, fill='#ffd38a').text = label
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
            orbit, space = positions[i]
            sx, sy, depth = orbit.project(atlas=True)
            # Reserve space for the largest apparent size on the near side.
            size = min(.54 + .17*math.log1p(day.count), space/10.5)
            star = (sx, sy, min(10, round(.49*space, 2)))
            g = add(art, 'g', transform=f'translate({sx} {sy}) scale({size*(1+.11*depth):.3f})')
            draw_star(g, day.count, kind, i)
            css.append(frames(i, orbit, x, y, size))
            particle = add(v[2], 'g', style=f'animation-name:d{i};transform:translate({x}px,{y}px)',
                           **{'class': 'day'})
            add(particle, 'title').text = f'{day.date} · {day.label}'
            light = add(particle, 'g', **{'class': 'light'})
            draw_star(light, day.count, kind, i)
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
    """Closed cubic path with arc-length samples for paced SVG motion."""
    tangents = []
    for i, p in enumerate(points):
        prev, nxt = points[i-1], points[(i+1) % len(points)]
        left, right = abs(p-prev), abs(nxt-p)
        direction = (p-prev)/left + (nxt-p)/right
        tangents.append(direction / max(.001, abs(direction)) * min(30, left*.34, right*.34))

    def xy(z):
        return f'{z.real:.2f} {z.imag:.2f}'

    path = 'M' + xy(points[0])
    samples, distance = [], 0
    for i, p in enumerate(points):
        j = (i+1) % len(points)
        end = points[j]
        a, b = p + tangents[i], end - tangents[j]
        path += f'C{xy(a)} {xy(b)} {xy(end)}'
        last = p
        for k in range(1, 33):
            t = k / 32
            u = 1 - t
            cur = u**3*p + 3*u*u*t*a + 3*u*t*t*b + t**3*end
            distance += abs(cur - last)
            samples.append((cur, distance))
            last = cur
    return path, samples, distance


# Tail-to-head indices into the original sprite artwork, target body length
# in pixels, and preferred loop centers on the outward and return legs.
SERPENTS = (
    (1, 48, 234, (124, 478, 676, 897), (242, 586, 794)),
    (50, 86, 214, (280, 553, 815), (163, 395, 667, 918)),
    (88, 137, 246, (185, 405, 728), (295, 510, 762)),
)
XLINK = '{http://www.w3.org/1999/xlink}href'


def curl(style):
    """Local control points. The exit crosses the entry before the tail clears it."""
    if style == 0:  # A teardrop, crossing diagonally on the way out.
        return [(-20, 7), (20, 42), (23, 64), (1, 77), (-23, 63),
                (-19, 40), (18, 9)]
    if style == 1:  # A tilted loop with a wider, sweeping exit.
        return [(-24, 3), (12, 20), (22, 49), (2, 65), (-26, 54),
                (-24, 30), (4, 16), (27, 11)]
    # A figure eight. Each lobe passes over the preceding stretch of body.
    return [(-33, 7), (11, 52), (34, 70), (51, 54), (43, 34),
            (21, 31), (-16, 53), (-36, 70), (-54, 55), (-49, 35),
            (-24, 31), (24, 6)]


def lane(tiles, index, returning):
    # Divide target rows between snakes. Each snake traverses the entire
    # calendar in both directions. Keep the middle row with its nearest lane.
    row = (1, 2, 0)[index] + (4 if returning else 0)
    baseline = 51 + 18 * row
    direction = -1 if returning else 1
    preferred = SERPENTS[index][4 if returning else 3]
    targets = [p for p in tiles if p.imag == baseline or
               (p.imag == 105 and row == 4)]
    # Steer between adjacent squares when both fit under the blue head.
    # This avoids a rapid zigzag in weeks with consecutive active dates.
    if row == 4:
        columns = {}
        for p in targets:
            columns.setdefault(p.real, []).append(p.imag)
        targets = [complex(x, sum(ys)/len(ys)) for x, ys in columns.items()]
    controls = sorted(targets, key=lambda p: (p.real, p.imag))
    # Prefer open space for loops. Even a packed year can turn between columns.
    for j, anchor in enumerate(preferred):
        style = (j + index + int(returning)) % 3
        candidates = range(max(120, anchor-90), min(942, anchor+90), 3)
        def clearance(x):
            gap = min((abs(x-p.real) for p in controls), default=100)
            return min(gap, 74) - abs(x-anchor)*.27
        x = max(candidates, key=clearance)
        gap = min((abs(x-p.real) for p in controls), default=100)
        if gap < 45:
            style = 0
        depth = min((baseline-44 if returning else 166-baseline)/78,
                    (1.13, .94, 1.02)[(index+j) % 3])
        loop = [complex(x+dx, baseline+direction*dy*depth) for dx, dy in curl(style)]
        # Insert as a unit so the backtracking arcs never get sorted away.
        pos = next((k for k, p in enumerate(controls) if p.real > x), len(controls))
        controls[pos:pos] = loop

    # Bend long transits through quiet months, away from the labels.
    result = []
    for p in controls:
        if result and p.real-result[-1].real > 110:
            start = result[-1]
            gap = p.real-start.real
            result.extend([complex(start.real+gap*.32, baseline+direction*29),
                           complex(start.real+gap*.73, baseline+direction*5)])
        result.append(p)
    return result[::-1] if returning else result


def route(tiles, index):
    return ([complex(61, 96)] + lane(tiles, index, False) +
            [complex(1016, 105)] + lane(tiles, index, True))


def animate_body(moving, artwork, index, length, start, duration):
    """Space sprites by arc length and paint the neck above older coils."""
    tail, head, pixels, *_ = SERPENTS[index]
    track_id = f'#track{index}'
    count = round(pixels / 3.1)
    shadows = add(moving, 'g', transform='translate(0 1.8)')
    body = add(moving, 'g', id=f'snake{index}')

    def place(parent, sprite, step):
        part = deepcopy(sprite)
        motion = part[-1]
        motion[0].set(XLINK, track_id)
        offset = (start - step * pixels / count / length) % 1
        motion.set('begin', f'{-offset*duration:.6f}s')
        motion.set('dur', f'{duration:.6f}s')
        parent.append(part)

    shadow = artwork[tail-1][0]
    for step in range(count, -1, -1):
        if step % 2 == 0:
            place(shadows, shadow, step)
        if step == 0:
            place(body, artwork[head], step)
            continue
        source = head - max(1, round(step*(head-tail)/count))
        place(body, artwork[source], step)
        if index == 2 and step % 2 == 0 and step+3 <= count:
            # Paint jewels just behind the new segments so they remain
            # visible without drawing the tail on top of the neck.
            place(body, artwork[head+1], step+3)


def illuminate(icon, events, duration):
    """Fade each collected square back in, including across the loop boundary."""
    hits = sorted(events)
    # Cut the circular timeline at the longest quiet stretch. Group close
    # passes so the tile stays dark while a snake doubles back over it.
    gaps = [(t-hits[i-1] + (1 if i == 0 else 0), t) for i, t in enumerate(hits)]
    _, first = max(gaps)
    times, values = [], []
    for t in sorted((h-first) % 1 for h in hits):
        if times and t < times[-1] + .002:
            del times[-2:]
            del values[-2:]
        else:
            times.extend([t, t+.001])
            values.extend([1, 0])
        times.extend([t+1.85/duration, t+2.42/duration])
        values.extend([0, 1])
    times.append(1)
    values.append(1)
    add(icon, 'animate', attributeName='opacity',
        keyTimes=';'.join(f'{t:.7f}' for t in times), values=';'.join(map(str, values)),
        dur=f'{duration:.6f}s', begin=f'{(first-1)*duration:.6f}s', repeatCount='indefinite')


def choreography(s, moving, tiles):
    artwork = list(moving)
    del moving[:]
    template = s.find(".//*[@id='track']")
    s[3].remove(template)
    paths = [track(route(tiles, i)) for i in range(3)]
    duration = max(d for _, _, d in paths) / 104
    hits = {p: [] for p in tiles}
    for i, (path, samples, distance) in enumerate(paths):
        add(s[3], 'path', id=f'track{i}', d=path)
        # Stagger the opening coils across the width of the calendar.
        start = (.4875, .2375, .95625)[i]
        animate_body(moving, artwork, i, distance, start, duration)
        for p in tiles:
            # Count incidental passes through other rows during a loop too.
            # A continuous contact contributes only one fade per encounter.
            inside = False
            for point, length in samples:
                contact = abs(p-point) <= 11
                if contact and not inside:
                    hits[p].append((length/distance - start) % 1)
                inside = contact
    for p, icon in tiles.items():
        illuminate(icon, hits[p], duration)
        s.append(icon)
    s.append(moving)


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

    choreography(s, moving, tiles)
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


def profile(today):
    joined, calendar = fetch(today.year)
    history = [fetch(y)[1] for y in range(joined.year, today.year)]
    history.append(calendar)
    print(calendar.headline, calendar.active, 'active days,', calendar.weeks, 'weeks')
    images = render(calendar)
    images['streak.svg'] = streak_card(history, joined, today)
    images.update(insights(history, today, graphql))
    return images


if __name__ == '__main__':
    # Actions uses the profile's Pacific time zone.
    for filename, content in profile(date.today()).items():
        Path(filename).write_bytes(content)
