"""Use immutable URLs so GitHub cannot mix old and new cached graphics."""

import re
import sys
from pathlib import Path

BASE = 'https://raw.githubusercontent.com/masonhare/masonhare/'
FILES = ('atlas.svg', 'vortex.svg', 'activity.svg')


def update(text, sha):
    if not re.fullmatch('[0-9a-f]{40}', sha):
        raise ValueError('Expected full commit ID')
    for name in FILES:
        pattern = r'(?<=\()(?:\./|' + re.escape(BASE) + r'(?:main|[0-9a-f]{40})/)' + re.escape(name) + r'(?=[ )])'
        text, changes = re.subn(pattern, BASE + sha + '/' + name, text)
        if changes != 1:
            raise ValueError(f'Expected one README link for {name}')
    # Replace the external stats URL on first publish, then pin each new
    # card alongside the other graphics without breaking its centered layout.
    pattern = r'(?<=<img src=")[^"]+(?=" alt="GitHub contributions, current streak and longest streak")'
    text, changes = re.subn(pattern, BASE + sha + '/streak.svg', text)
    if changes != 1:
        raise ValueError('Expected one streak card in README')
    return text


if __name__ == '__main__':
    readme = Path('README.md')
    text = readme.read_text(encoding='utf-8')
    readme.write_text(update(text, sys.argv[1]), encoding='utf-8')
