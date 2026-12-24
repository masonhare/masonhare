"""Lifetime stats from the same daily counts that drive the animated calendar."""

from datetime import timedelta


def stats(calendars, today):
    """Return total contributions and (length, last active day) for each streak."""
    run = 0
    current = longest = (0, None)
    for cal in calendars:
        for day in cal.days:
            if day.date > today:
                break
            run = run + 1 if day.count else 0
            if run > longest[0]:
                longest = run, day.date
            # Today is still in progress. Give yesterday's streak until midnight.
            if run and (today - day.date).days <= 1:
                current = run, day.date
    return sum(cal.total for cal in calendars), current, longest


def stamp(day, year=True):
    return f'{day:%b} {day.day}' + (f', {day.year}' if year else '')


def span(streak, today):
    length, end = streak
    if not length:
        return 'No streak yet'
    start = end - timedelta(days=length - 1)
    first = stamp(start, start.year != today.year)
    if length == 1:
        return first
    return first + ' – ' + stamp(end, end.year != today.year)


def streak_card(calendars, joined, today):
    total, current, longest = stats(calendars, today)
    year = calendars[-1]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="876" height="146" viewBox="0 0 876 146"
     role="img" aria-labelledby="title">
  <title id="title">{total:,} all time. {year.headline}. Current streak of {current[0]} days. Longest streak of {longest[0]} days.</title>
  <defs>
    <linearGradient id="bg" x2="1" y2="1"><stop stop-color="#102039"/><stop offset="1" stop-color="#080f1e"/></linearGradient>
  </defs>
  <style>
    @keyframes orbit{{to{{transform:rotate(360deg)}}}}
    .orbit{{animation:orbit 9s linear infinite}}
    @media(prefers-reduced-motion:reduce){{.orbit{{animation:none}}}}
  </style>
  <rect x=".5" y=".5" width="875" height="145" rx="14" stroke="#293d55" fill="url(#bg)"/>
  <path d="M219 26v94M438 26v94M657 26v94" stroke="#30435d"/>
  <g transform="translate(548 48)">
    <circle r="29" stroke="#ffd078" stroke-width="2" fill="none"/>
    <g class="orbit"><circle cx="29" r="6" fill="#ffd078" opacity=".28"/><circle cx="29" r="3" fill="#fff3ca"/></g>
  </g>
  <path transform="translate(536 5)" fill="#FFCA69" fill-rule="evenodd"
        d="M13 1C15 9 6 8 7 14C5 13 5 10 5 10C0 18 6 24 12 24C23 24 24 10 13 1ZM14 12C14 16 9 15 9 19A3.5 3.5 0 0 0 16 18Q16 15 14 12Z"/>
  <g font-family="Segoe UI,Arial,sans-serif" fill="#f5f7fa" text-anchor="middle">
    <g font-size="28" font-weight="700">
      <text x="328" y="58">{total:,}</text>
      <text x="548" y="58">{current[0]}</text>
      <text x="766" y="58">{longest[0]}</text>
      <text x="110" y="58">{year.total:,}</text>
    </g>
    <g font-size="16" font-weight="600">
      <text x="110" y="97" fill="#61efd0">Contributions in {year.year}</text>
      <text x="328" y="97" fill="#7acaff">All contributions</text>
      <text x="548" y="97" fill="#ffd078">Current streak</text>
      <text x="766" y="97" fill="#ffd078">Longest streak</text>
    </g>
    <g font-size="13" fill="#a1b6cf">
      <text x="110" y="120">{year.active} active day{'s' if year.active != 1 else ''}</text>
      <text x="328" y="120">Since {stamp(joined)}</text>
      <text x="548" y="120">{span(current, today) if current[0] else stamp(today, False)}</text>
      <text x="766" y="120">{span(longest, today)}</text>
    </g>
  </g>
</svg>
""".encode('utf-8')
