"""Check reviewed numbered House print transcriptions. No HTML pagination inference."""
from dataclasses import dataclass
import re


def require(condition, label):
    if not condition:
        raise ValueError(label)


@dataclass(frozen=True)
class Print:
    congress: int
    bill: int
    version: str
    year: int
    report: int

    @property
    def url(self):
        package = f'BILLS-{self.congress}hr{self.bill}{self.version.lower()}'
        return f'https://www.govinfo.gov/content/pkg/{package}/pdf/{package}.pdf'


class Sheets:
    def __init__(self, spec, packet):
        require(spec.version == 'RH' and packet['pdf'] == spec.url, 'print source')
        cover = packet['cover']
        require(f'{spec.congress}TH CONGRESS' in cover
                and any(re.fullmatch(r'\d+(?:ST|ND) SESSION H\. R\. ' + str(spec.bill), s) for s in cover)
                and f'[Report No. {spec.congress}–{spec.report}]' in cover
                and f'fiscal year ending September 30, {spec.year},' in ' '.join(cover), 'cover')
        self.pages = {}
        for sheet in packet['pages']:
            page = sheet['printed']
            require(type(page) is int and page > 1 and page == sheet['sheet']
                    and page not in self.pages, 'sheet')
            require(sheet['running'] == f'•HR {spec.bill} {spec.version}', 'running title')
            footer = sheet['footer']
            require(footer.startswith('VerDate ') and re.findall(r'\bFrm (\d+) ', footer) == [f'{page:05}']
                    and footer.endswith(f'\\H{spec.bill}.{spec.version} H{spec.bill}'), 'footer')
            body = []
            for n, line in enumerate(sheet['lines'], 1):
                number, _, text = line.partition(' ')
                require(number == str(n) and text and not re.search(
                    r'VerDate|\bFrm \d|\$\$_JOB|•HR|\bSfmt\b', text), 'body numbering')
                body.append(text)
            require(0 < len(body) <= 25, 'body size')
            self.pages[page] = body

    def line(self, loc):
        page, n = loc
        require(page in self.pages and 1 <= n <= len(self.pages[page]), 'line absent')
        return self.pages[page][n-1]

    def account(self, span, loc, ordinal=None):
        # Require a complete contiguous heading and the next account or closing clause.
        start, headings, stop, following = span
        require(headings and start[1]+len(headings)-1 <= len(self.pages.get(start[0], [])),
                'split heading')
        for i, heading in enumerate(headings):
            require(heading.isupper() and self.line((start[0], start[1]+i)) == heading, 'heading')
        require(self.line(stop) == following, 'end boundary')
        body = (start[0], start[1]+len(headings))
        require(body <= loc < stop, 'outside account')
        for page in range(body[0], stop[0]+1):
            require(page in self.pages, 'discontinuous account')
            for n, text in enumerate(self.pages[page], 1):
                if body <= (page, n) < stop:
                    require(not text.isupper() or re.fullmatch(r'SEC\. \d+\. \$[0-9,]+\.', text),
                            'intervening heading')
        text = self.line(loc)
        tokens = re.findall(r'\$(?:0|[1-9]\d{0,2}(?:,\d{3})*)(?!\d|[.,]\d)', text)
        require(len(tokens) == text.count('$') and tokens, 'dollar tokens')
        require((ordinal is None and len(tokens) == 1) or ordinal in range(1, len(tokens)+1),
                'ambiguous amount')
        return dict(heading=list(headings), start=start, end_exclusive=stop, page_line=loc,
                    ordinal=ordinal or 1, reported_dollars=int(tokens[(ordinal or 1)-1][1:].replace(',', '')))
