"""Offline checks on four bounded sequences of offered text preceding FAA No. 10."""
from hashlib import sha256
import re


def inventory(text):
    pages = [int(x) for x in re.findall(r'\bpage (\d+)', text, re.I)]
    ranges = [[int(a), int(b)] for a, b in re.findall(
        r'\bPage (\d+),(?:(?!\bPage ).)*?through page (\d+)', text)]
    return dict(sha256=sha256(text.encode()).hexdigest(),
                headings=list(map(int, re.findall(r'AMENDMENT NO\. (\d+) OFFERED', text))),
                pages=sorted(set(pages)), ranges=ranges,
                references=re.findall(r'\b546\b|[Ff]light simulator|[Aa]dvanced simulation training', text))
