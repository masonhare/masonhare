import unittest
from datetime import date, timedelta
from xml.etree import ElementTree as ET

from render import Calendar, Day, render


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

    def test_reject_incomplete_or_repeated_dates(self):
        days = sample(2026)
        for bad in (days[1:], days[:-1] + days[:1]):
            with self.assertRaises(ValueError):
                Calendar(2026, bad)


if __name__ == '__main__':
    unittest.main()
