import math
import unittest
from datetime import date, timedelta
from xml.etree import ElementTree as ET

from galaxy import CENTER, layout
from render import Calendar, Day, SERPENTS, galaxies, render, route, track


def sample(year, every=7):
    first = date(year, 1, 1)
    days = (date(year + 1, 1, 1) - first).days
    return [Day(first + timedelta(days=i), int(i % every == 0), int(i % every == 0))
            for i in range(days)]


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
