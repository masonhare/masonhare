"""Animated public profile charts. No external fonts, scripts or private repo data."""

import math
from collections import Counter
from datetime import timedelta
from xml.etree import ElementTree as ET

from galaxy import add

MINT, SKY, GOLD, WHITE, MUTED = '#61efd0', '#7acaff', '#ffd078', '#edf5ff', '#a1b6cf'
PALETTE = (MINT, SKY, GOLD, '#ba9aff', '#fa8d94', '#4da1ec', '#e596d5', '#869ab4')
REPOS = """
query($cursor:String) {
  user(login:"masonhare") {
    repositories(ownerAffiliations:[OWNER], privacy:PUBLIC, first:50, after:$cursor) {
      pageInfo { endCursor hasNextPage }
      nodes {
        name isFork stargazerCount
        languages(first:100, orderBy:{field:SIZE,direction:DESC}) {
          totalSize edges { size node {name} }
        }
      }
    }
  }
}
"""


def repositories(query):
    cursor = None
    while True:
        page = query(REPOS, {'cursor': cursor})['repositories']
        yield from page['nodes']
        if not page['pageInfo']['hasNextPage']:
            return
        cursor = page['pageInfo']['endCursor']


def languages(repos):
    """Average each project's byte shares, then round to exactly 100.0%."""
    scores = Counter()
    projects = 0
    for repo in repos:
        data = repo['languages']
        total = data['totalSize']
        if not total or repo['isFork'] or repo['name'].lower() == 'masonhare':
            continue
        projects += 1
        for edge in data['edges']:
            scores[edge['node']['name']] += edge['size'] / total
    if not projects:
        return 0, []
    rows = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    # Combine minor languages and any bytes beyond the API's first 100 edges.
    if len(rows) > 8 or sum(scores.values()) < projects - 1e-9:
        rows = rows[:7]
        rows.append(('Other', projects - sum(v for _, v in rows)))
    shares = [value * 1000 / projects for _, value in rows]
    units = list(map(int, shares))
    order = sorted(range(len(rows)), key=lambda i: shares[i] - units[i], reverse=True)
    for i in order[:1000-sum(units)]:
        units[i] += 1
    return projects, [(name, n) for (name, _), n in zip(rows, units)]


CSS = """
text{font-family:'Segoe UI',Arial,sans-serif;font-variant-numeric:tabular-nums}
.mono{font-family:Consolas,'Liberation Mono',monospace}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes draw{0%,6%{stroke-dashoffset:1}32%,88%{stroke-dashoffset:0}100%{stroke-dashoffset:-1}}
@keyframes grow{0%,5%{transform:scaleX(.02)}34%,100%{transform:scaleX(1)}}
@keyframes pulse{0%,28%,100%{opacity:.07}12%{opacity:.85}}
@keyframes pass{0%{transform:translateX(-40px)}85%,100%{transform:translateX(910px)}}
.sweep{animation:spin 10s linear infinite}
.trace{stroke-dasharray:1 1;animation:draw 10s ease-in-out infinite}
.bar{animation:grow 10s cubic-bezier(.22,.65,.3,1) infinite}
.halo{opacity:.12;animation:pulse 6s ease-in-out infinite}
.cursor{animation:pass 12s linear infinite}
@media(prefers-reduced-motion:reduce){*{animation:none!important}.cursor,.sweep{display:none}}
"""


def label(g, x, y, value, size=13, color=MUTED, anchor='start', weight=400, mono=False):
    el = add(g, 'text', x=x, y=y, text_anchor=anchor, font_size=size,
             font_weight=weight, fill=color)
    if mono:
        el.set('class', 'mono')
    el.text = str(value)
    return el


def panel(w, h, title, desc):
    svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width=str(w), height=str(h),
                     viewBox=f'0 0 {w} {h}', role='img', **{'aria-labelledby': 'title desc'})
    add(svg, 'title', id='title').text = title
    add(svg, 'desc', id='desc').text = desc
    add(svg, 'style').text = CSS
    defs = add(svg, 'defs')
    for key, colors in [('night', ('#0e1c31', '#080f1e')), ('aqua', ('#56edcd', '#458bf2'))]:
        grad = add(defs, 'linearGradient', id=key, x2='90%', y2='100%')
        for i, color in enumerate(colors):
            add(grad, 'stop', offset=i, stop_color=color)
    dots = add(defs, 'pattern', id='dots', width=14, height=14, patternUnits='userSpaceOnUse')
    add(dots, 'circle', cx=7, cy=7, r=.65, fill='#7dbbff', opacity='.19')
    add(svg, 'rect', x=.5, y=.5, width=w-1, height=h-1, rx=14, fill='url(#night)', stroke='#293d55')
    add(svg, 'rect', x=1, y=1, width=w-2, height=h-2, rx=14, fill='url(#dots)')
    add(svg, 'path', d='M21 16l2.4 7L30 25l-6.6 2L21 34l-2.4-7L12 25l6.6-2Z', fill=MINT)
    label(svg, 37, 31, title, 18, WHITE, weight=650)
    return svg


def radar(history, repos):
    work = sum((Counter(cal.work) for cal in history), Counter())
    values = [('Commits', work['Commit']), ('Pull requests', work['PullRequest']),
              ('Reviews', work['PullRequestReview']), ('Issues', work['Issue']),
              ('Stars earned', sum(r['stargazerCount'] for r in repos)), ('Public repos', len(repos))]
    svg = panel(430, 328, 'GitHub activity', ', '.join(f'{name} {n}' for name, n in values))
    label(svg, 411, 30, f'SINCE {history[0].year}', 11, MINT, 'end', 600, True)
    chart = add(svg, 'g', transform='translate(215 166)')
    def point(i, radius):
        angle = math.tau * i / 6
        return round(radius*math.sin(angle), 2), round(-radius*math.cos(angle), 2)

    def polygon(points, **attrs):
        return add(chart, 'polygon', points=' '.join(f'{x},{y}' for x, y in points), **attrs)

    for radius in (21, 42, 63, 84):
        polygon([point(i, radius) for i in range(6)], fill='none', stroke='#344c68')
    for i in range(6):
        x, y = point(i, 84)
        add(chart, 'path', d=f'M0 0L{x} {y}', stroke='#344c68')
    for i in range(60):
        x, y = point(i/10, 90)
        a, b = point(i/10, 94 if i % 5 == 0 else 91)
        add(chart, 'path', d=f'M{x} {y}L{a} {b}', stroke='#5682a6')
    scan = add(chart, 'g', **{'class': 'sweep'})
    for i in range(8):
        add(scan, 'path', d='M0 0L0 -89A89 89 0 0 0 -8 -88.64Z',
            transform=f'rotate({-5*i})', opacity=.19-.022*i, fill=MINT)
    add(scan, 'path', d='M0 0V-90', stroke=MINT, opacity='.65')
    # A small central hub makes even zero-count axes individually visible.
    peak = max(1, max(n for _, n in values))
    points = [point(i, 9 + 75*math.log1p(n)/math.log1p(peak)) for i, (_, n) in enumerate(values)]
    polygon(points, fill='url(#aqua)', fill_opacity='.32', stroke='#55bdc5', stroke_width=1.5)
    polygon(points, fill='none', stroke=MINT, stroke_width=2.3, pathLength=1, **{'class': 'trace'})
    coords = [(215, 51, 'middle'), (318, 111, 'start'), (318, 211, 'start'),
              (215, 273, 'middle'), (112, 211, 'end'), (112, 111, 'end')]
    for i, ((name, n), (x, y), (tx, ty, align)) in enumerate(zip(values, points, coords)):
        add(chart, 'circle', cx=x, cy=y, r=8, fill=GOLD, style=f'animation-delay:-{6-i}s', **{'class': 'halo'})
        add(chart, 'circle', cx=x, cy=y, r=4, fill=GOLD, stroke='#0b1b2c', stroke_width=1.4)
        label(svg, tx, ty, name, 13, '#c0d1e5', align)
        label(svg, tx, ty+18, f'{n:,}', 16, GOLD, align, 650, True)
    label(svg, 215, 313, 'Public activity  ·  Logarithmic scale', 12, MUTED, 'middle')
    return svg


def breakdown(repos):
    count, rows = languages(repos)
    svg = panel(430, 328, 'Languages', ', '.join(f'{n} {v/10:.1f}%' for n, v in rows) or 'No language data')
    label(svg, 411, 30, f'{count} PUBLIC PROJECT' + ('S' if count != 1 else ''), 11, MINT, 'end', 600, True)
    if not rows:
        label(svg, 215, 163, 'No public language data yet', 15, WHITE, 'middle')
    x = 20
    for i, (name, value) in enumerate(rows):
        color = PALETTE[i]
        width = 390 * value/1000
        add(svg, 'rect', x=round(x, 2), y=52, width=round(width, 2), height=14, rx=2,
            fill=color, stroke='#0c192c', stroke_width=1)
        x += width
        y = 94 + i*27
        add(svg, 'rect', x=20, y=y-9, width=9, height=9, rx=3, fill=color)
        label(svg, 38, y, name, 14, WHITE, weight=500)
        g = add(svg, 'g', transform=f'translate(168 {y-7})')
        add(g, 'rect', width=168, height=6, rx=3, fill='#20344c')
        add(g, 'rect', width=round(168*value/max(n for _, n in rows), 2), height=6, rx=3, fill=color,
            style=f'animation-delay:{i*.13:.2f}s;animation-fill-mode:backwards', **{'class': 'bar'})
        label(svg, 410, y, f'{value/10:.1f}%', 14, color, 'end', 600, True)
    label(svg, 20, 313, 'Average byte share per project  ·  Forks excluded', 12)
    return svg


def history_chart(history, today):
    total = sum(c.total for c in history)
    by_date = {d.date: d.count for c in history for d in c.days}
    start = today - timedelta(days=364)
    days = [start + timedelta(days=i) for i in range(365)]
    year_totals = ', '.join(f'{c.year}: {c.total}' for c in history)
    annual = sum(by_date.get(d, 0) for d in days)
    peak = max(days, key=lambda d: by_date.get(d, 0))
    best = by_date.get(peak, 0)
    top = 104 + 26 * len(history)
    svg = panel(876, top+200, 'Contribution history', f'{year_totals}. Last 365 days: {annual:,}.')
    label(svg, 853, 31, f'{total:,} all time', 17, GOLD, 'end', 650, True)
    label(svg, 21, 58, 'One dot per week', 13)
    label(svg, 852, 58, 'YEAR TOTAL', 11, MUTED, 'end', 600, True)
    weekly = []
    for cal in history:
        weeks = [0] * cal.weeks
        for day in cal.days:
            weeks[(day.date - cal.start).days // 7] += day.count
        weekly.append(weeks)

    def dot(x, y, n, limit, key, future=False):
        strength = math.log1p(n)/math.log1p(max(limit, 1))
        color = '#24364e' if future else '#435873'
        if n:
            color = SKY if strength < .53 else MINT if strength < .83 else GOLD
        r = 1.15 if future else 1.5 + 4.3*strength
        if n and strength > .52:
            add(svg, 'circle', cx=x, cy=y, r=round(r+2.2, 2), fill=color,
                style=f'animation-delay:{-6+x/154:.2f}s', **{'class': 'halo'})
        el = add(svg, 'circle', cx=x, cy=y, r=round(r, 2), fill=color, data_count=n, data_period=key)
        add(el, 'title').text = f'{key} · {n:,} contribution' + ('' if n == 1 else 's')

    highest = max(map(max, weekly))
    for i, (cal, weeks) in enumerate(zip(history, weekly)):
        y = 80 + 26*i
        label(svg, 21, y+5, cal.year, 14, WHITE, weight=600, mono=True)
        label(svg, 852, y+5, f'{cal.total:,}', 15, WHITE, 'end', 600, True)
        for col, count in enumerate(weeks):
            dot(round(80 + col*696/(len(weeks)-1), 2), y, count, highest,
                f'{cal.year} W{col+1:02}', cal.start+timedelta(weeks=col) > today)
    add(svg, 'path', d=f'M21 {top-27}H854', stroke='#2a4059')
    label(svg, 21, top, 'Last 365 days', 16, WHITE, weight=600)
    label(svg, 853, top, f'{annual:,} contributions', 14, MINT, 'end', 600, True)
    sunday = start - timedelta(days=(start.weekday()+1) % 7)
    step = 763 / ((today-sunday).days//7)
    for i, name in ((1, 'Mon'), (3, 'Wed'), (5, 'Fri')):
        label(svg, 21, top+48+15*i, name, 12)
    for d in days:
        col, row = divmod((d-sunday).days, 7)
        x = round(73 + step*col, 2)
        if d.day == 1:
            label(svg, x, top+25, d.strftime('%b'), 12, MUTED, 'middle')
        dot(x, top+44+15*row, by_date.get(d, 0), best, str(d), d not in by_date)
    scan = add(svg, 'g', **{'class': 'cursor'})
    add(scan, 'rect', x=0, y=68, width=13, height=top-105, rx=6, fill=MINT, opacity='.07')
    add(scan, 'rect', x=0, y=top+36, width=13, height=106, rx=6, fill=MINT, opacity='.08')
    add(scan, 'circle', cx=6.5, cy=top+144, r=2, fill=MINT)
    note = f'Busiest day   {peak:%b} {peak.day}, {peak.year}   ·   {best:,} contributions' if best else 'No contributions yet'
    label(svg, 21, top+178, note, 13, WHITE)
    label(svg, 720, top+178, 'Less', 12, MUTED, 'end')
    for i, color in enumerate(('#435873', SKY, MINT, GOLD)):
        add(svg, 'circle', cx=737+18*i, cy=top+174, r=1.5+1.4*i, fill=color)
    label(svg, 852, top+178, 'More', 12, MUTED, 'end')
    return svg


def insights(history, today, query):
    repos = list(repositories(query))
    charts = {'radar': radar(history, repos), 'code': breakdown(repos),
              'history': history_chart(history, today)}
    return {name + '.svg': ET.tostring(chart, encoding='utf-8') + b'\n' for name, chart in charts.items()}
