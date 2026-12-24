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
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195"
     role="img" aria-labelledby="title">
  <title id="title">{total:,} total contributions. Current streak of {current[0]} days. Longest streak of {longest[0]} days.</title>
  <rect x=".5" y=".5" width="494" height="194" rx="5" stroke="#303B47" fill="#10161F"/>
  <path d="M165 27v144M330 27v144" stroke="#8b949e" stroke-width="1.5"/>
  <path d="M234 34a40 40 0 1 0 27 0" fill="none" stroke="#FFCA69" stroke-width="5"/>
  <path transform="translate(235.5 17)" fill="#FFCA69" fill-rule="evenodd"
        d="M13 1C15 9 6 8 7 14C5 13 5 10 5 10C0 18 6 24 12 24C23 24 24 10 13 1ZM14 12C14 16 9 15 9 19A3.5 3.5 0 0 0 16 18Q16 15 14 12Z"/>
  <g font-family="Segoe UI,Arial,sans-serif" fill="#f5f7fa" text-anchor="middle">
    <g font-size="28" font-weight="700">
      <text x="82.5" y="80">{total:,}</text>
      <text x="247.5" y="80">{current[0]}</text>
      <text x="412.5" y="80">{longest[0]}</text>
    </g>
    <g font-size="14">
      <text x="82.5" y="116">Total Contributions</text>
      <text x="247.5" y="140" fill="#62DFBF" font-weight="700">Current Streak</text>
      <text x="412.5" y="116">Longest Streak</text>
    </g>
    <g font-size="12" fill="#a5abb4">
      <text x="82.5" y="146">{stamp(joined)} – Present</text>
      <text x="247.5" y="166">{span(current, today) if current[0] else stamp(today, False)}</text>
      <text x="412.5" y="146">{span(longest, today)}</text>
    </g>
  </g>
</svg>
""".encode('utf-8')
