import math
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

from galaxy import CENTER, layout
from insights import history_chart, insights, languages
from link_graphics import update
from render import Calendar, Day, SERPENTS, galaxies, profile, render, route, track
from streak import stats


def sample(year, every=7):
    first = date(year, 1, 1)
    days = (date(year + 1, 1, 1) - first).days
    return [Day(first + timedelta(days=i), int(i % every == 0), int(i % every == 0))
            for i in range(days)]


def calendar_with(year, counts):
    return Calendar(year, [Day(d.date, counts.get(d.date, 0), int(d.date in counts))
                           for d in sample(year)])


class StreakTest(unittest.TestCase):
    def test_grace_day_and_break(self):
        first = date(2024, 2, 28)
        cal = calendar_with(2024, {first: 3, date(2024, 2, 29): 10})
        self.assertEqual(stats([cal], date(2024, 3, 1))[1][0], 2)
        total, current, longest = stats([cal], date(2024, 3, 2))
        self.assertEqual((total, current[0], longest[0]), (13, 0, 2))
        self.assertEqual(stats([calendar_with(2024, {})], first), (0, (0, None), (0, None)))

    def test_profile_shares_the_current_year_and_counts_across_january(self):
        joined, today = date(2025, 12, 31), date(2026, 1, 1)
        old = calendar_with(2025, {joined: 4})
        new = calendar_with(2026, {today: 7})
        with patch('render.fetch', side_effect=[(joined, new), (joined, old)]) as fetch, \
                patch('render.render', return_value={}) as graphics, \
                patch('render.insights', return_value={}):
            card = ET.fromstring(profile(today)['streak.svg'])
            graphics.assert_called_once_with(new)
            self.assertEqual([c.args[0] for c in fetch.call_args_list], [2026, 2025])
        fields = [el.text for el in card.findall('.//{*}text')]
        self.assertEqual(fields[:3], ['11', '2', '2'])
        self.assertIn('Dec 31, 2025 – Jan 1', fields)

    def test_all_graphics_are_pinned_together_on_repeat_refreshes(self):
        readme = (Path(__file__).resolve().parents[1] / 'README.md').read_text(encoding='utf-8')
        updated = update(update(readme, 'a'*40), 'b'*40)
        self.assertNotIn('streak-stats.demolab.com', updated)
        for name in ('activity', 'vortex', 'atlas', 'streak', 'radar', 'code', 'history'):
            self.assertIn('b'*40 + '/' + name + '.svg', updated)


class InsightsTest(unittest.TestCase):
    @staticmethod
    def project(name, sizes, fork=False):
        return {'name': name, 'isFork': fork, 'stargazerCount': 1,
                'languages': {'totalSize': sum(sizes.values()),
                              'edges': [{'size': v, 'node': {'name': k}} for k, v in sizes.items()]}}

    def test_languages_balance_projects_and_exclude_forks_and_profile(self):
        repos = [self.project('one', {'Go': 10000}), self.project('two', {'C': 3, 'Go': 1}),
                 self.project('upstream', {'Rust': 700}, True), self.project('empty', {}),
                 self.project('masonhare', {'Python': 200})]
        self.assertEqual(languages(repos), (2, [('Go', 625), ('C', 375)]))
        self.assertEqual(languages(repos[2:]), (0, []))
        _, many = languages([self.project('many', {str(i): i for i in range(1, 16)})])
        self.assertEqual(len(many), 8)
        self.assertEqual(many[-1][0], 'Other')
        self.assertEqual(sum(v for _, v in many), 1000)

    def test_tape_across_years_including_a_54_week_leap_year(self):
        today = date(2028, 12, 29)
        old = calendar_with(2027, {date(2027, 1, 1): 9, date(2027, 12, 31): 7})
        new = calendar_with(2028, {date(2028, 2, 29): 5, today: 8})
        svg = history_chart([old, new], today)
        dots = {el.get('data-period'): int(el.get('data-count')) for el in svg.iter() if 'data-period' in el.attrib}
        self.assertEqual(sum(v for k, v in dots.items() if ' W' in k), 29)
        self.assertEqual(len([k for k in dots if ' W' not in k]), 365)
        self.assertEqual(sum(v for k, v in dots.items() if ' W' not in k), 20)
        self.assertEqual(dots['2028-02-29'], 5)
        self.assertIn('2028 W54', dots)

    def test_public_repo_paging_and_motion_fallback(self):
        def query(q, args):
            self.assertIn('privacy:PUBLIC', q)
            more = args['cursor'] is None
            project = self.project('a' if more else 'b', {'C': 50})
            return {'repositories': {'nodes': [project],
                    'pageInfo': {'hasNextPage': more, 'endCursor': 'page2'}}}

        cal = calendar_with(2028, {})
        cal.work = {'Commit': 3, 'PullRequest': 1}
        images = insights([cal], date(2028, 1, 1), query)
        self.assertIn(b'Public repos 2', images['radar.svg'])
        self.assertIn(b'Stars earned 2', images['radar.svg'])
        self.assertIn(b'C 100.0%', images['code.svg'])
        for data in images.values():
            self.assertIn(b'prefers-reduced-motion', data)
            self.assertIsNone(ET.fromstring(data).find('.//{*}script'))


class CalendarTest(unittest.TestCase):
    def test_grid(self):
        for year, width in [(2026, 53), (2028, 54), (2032, 53)]:
            cal = Calendar(year, sample(year))
            self.assertEqual(cal.weeks, width)
            for snake in (False, True):
                coords = {cal.position(d, snake) for d in cal.days}
                self.assertEqual(len(coords), len(cal.days))
                self.assertEqual(len({x for x, y in coords}), width)
                self.assertEqual(len({y for x, y in coords}), 7)
            for blob in render(cal).values():
                root = ET.fromstring(blob)
                self.assertIsNone(root.find('.//{*}image'), 'Hosted SVGs must be self-contained vectors')
                self.assertEqual(len(root.findall('.//*[@data-date]')), len(cal.days))

    def test_january_and_december(self):
        cal = Calendar(2026, sample(2026))
        self.assertEqual(cal.position(cal.days[0]), (48, 156))
        self.assertEqual(cal.position(cal.days[-1]), (828, 156))
        self.assertEqual(cal.position(cal.days[3], True), (81, 51))

    def test_new_year_and_dense_calendar(self):
        for count in (0, 366):
            cal = Calendar(2028, [Day(day.date, int(i < count), int(i < count))
                                  for i, day in enumerate(sample(2028))])
            images = render(cal)
            self.assertEqual(images['activity.svg'].count(b'class="lit"'), count)
            self.assertEqual(images['vortex.svg'].count(b'class="day"'), count)
            self.assertEqual(images['atlas.svg'].count(b'class="entry"'), 366)
            atlas = ET.fromstring(images['atlas.svg'])
            stars = atlas.findall(".//{*}circle[@class='target']")
            self.assertEqual(len(stars), count)
            self.assertEqual(len({(s.get('cx'), s.get('cy')) for s in stars}), count)
            for i, s in enumerate(stars):
                x, y, r = (float(s.get(key)) for key in ('cx', 'cy', 'r'))
                for other in stars[:i]:
                    gap = math.hypot(x-float(other.get('cx')), y-float(other.get('cy')))
                    self.assertGreater(gap, r+float(other.get('r')))

    def test_orbits_keep_their_positions_and_clearance(self):
        current = layout(53)
        self.assertEqual([o for o, _ in current], [o for o, _ in layout(54)[:-1]])
        self.assertGreater(len({o.speed for o, _ in current}), 1)
        for t in range(41, 80, 2):
            points = [o.project(t)[:2] for o, _ in current]
            for i, (x, y) in enumerate(points):
                self.assertTrue(330 < x < 850 and 10 < y < 264)
                for p in points[:i]:
                    self.assertGreaterEqual(math.dist((x, y), p)+.02, current[i][1])

    def test_opposing_spirals_preserve_the_core_and_full_year_spacing(self):
        positions = layout(366)
        self.assertGreater(min(space for _, space in positions), 2.5)
        for t in range(41, 81):
            for (left, _), (right, _) in zip(positions[::2], positions[1::2]):
                x, y, _ = left.project(t)
                rx, ry, _ = right.project(t)
                self.assertAlmostEqual(x+rx, 2*CENTER[0], delta=.02)
                self.assertAlmostEqual(y+ry, 2*CENTER[1], delta=.02)
                self.assertGreater(math.dist((x, y), CENTER), 20)
                self.assertTrue(10 < y < 264)
        inner, *_, outer = sorted((o for o, _ in positions[:54:2]), key=lambda o: o.radius)
        self.assertGreater(inner.speed, outer.speed)
        self.assertGreater(outer.angle - inner.angle, math.pi)

    def test_galaxy_tracks_busy_days_without_duplicate_stars(self):
        def build(count):
            days = sample(2026, 400)
            days[0] = Day(days[0].date, count, 4)
            v, a = galaxies(Calendar(2026, days))
            self.assertEqual(len(v.findall(".//*[@class='day']")), 1)
            star, = a.findall(".//{*}circle[@class='target']")
            self.assertIn(f'{count} contributions', star.get('aria-label'))
            return ET.tostring(v.find(".//*[@class='light']")), ET.tostring(a)

        self.assertEqual(build(57), build(57))
        self.assertNotEqual(build(5)[0], build(57)[0])

    def test_original_galaxy_core_and_ring_layers(self):
        banner, atlas = galaxies(Calendar(2026, sample(2026)))
        for image, radii in ((banner, ['99', '32']), (atlas, ['98', '38'])):
            sun = image.find(".//*[@id='sun']")
            self.assertEqual(sun[2].get('stop-color'), '#ffbd68' if image is banner else '#ffbe6c')
            self.assertEqual([node.get('r') for node in image.findall(".//*[@fill='url(#sun)']")][-2:], radii)
        disk = banner.find(".//*[@class='lean']")
        rings = [g for g in disk if g.get('stroke-linecap') == 'round']
        self.assertEqual(len(rings), 10)
        self.assertEqual(sum(path.get('d').count('M') for ring in rings for path in ring), 23000)

    def test_reject_incomplete_or_repeated_dates(self):
        days = sample(2026)
        for bad in (days[1:], days[:-1] + days[:1]):
            with self.assertRaises(ValueError):
                Calendar(2026, bad)

    def test_each_snake_can_cross_its_own_body(self):
        for i, (_, _, pixels, *_) in enumerate(SERPENTS):
            _, samples, _ = track(route([], i))
            # A later point must return to an earlier one while the first
            # point is still under the body, beyond a simple hairpin.
            self.assertTrue(any(
                90 < d2 - d1 < pixels - 10 and abs(p2 - p1) < 4
                for p1, d1 in samples[::8] for p2, d2 in samples[::3]
            ))

    def test_snake_routes_and_fades(self):
        for every in (1, 9, 60):
            cal = Calendar(2028, sample(2028, every))
            svg = ET.fromstring(render(cal)['activity.svg'])
            paths = [svg.find(f".//*[@id='track{i}']").get('d') for i in range(3)]
            self.assertEqual(len(set(paths)), 3)
            tiles = svg.findall(".//*[@class='lit']")
            self.assertEqual(len(tiles), cal.active)
            for tile in tiles:
                fade = tile[-1]
                times = list(map(float, fade.get('keyTimes').split(';')))
                self.assertEqual((times[0], times[-1]), (0, 1))
                self.assertEqual(sorted(set(times)), times)
                self.assertEqual(len(times), len(fade.get('values').split(';')))


if __name__ == '__main__':
    unittest.main()
