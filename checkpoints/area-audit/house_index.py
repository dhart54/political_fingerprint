"""Offline index reconciliation for the three pinned House controls only.

The source index is separate from the inventory and viewer seals. A padded
spelling is a lookup candidate only. No network requests or XML conversion.
"""
from dataclasses import asdict, dataclass
from member_first import digest


@dataclass(frozen=True)
class HouseQuestion:
    congress: int
    session: int
    roll: int
    measure: str
    question: str
    stage: str

    @property
    def key(self):
        return f'house:{self.congress}:{self.session}:{self.roll}'

    @property
    def year(self):
        return 1789 + 2 * (self.congress - 1) + self.session - 1

    def index(self, padded=False):
        suffix = f'{self.roll:03d}' if padded else str(self.roll)
        return f'https://clerk.house.gov/Votes/{self.year}{suffix}'


# Manual projection of the frozen Clerk headers plus recorded questions in
# certification.json and house-passage.json. The action pin binds both sources.
AMEND = 'On Agreeing to the Amendment'
QUESTIONS = {
    '2023236': HouseQuestion(118, 1, 236, '118hr467', AMEND, '118hr467 offered 3'),
    '202532': HouseQuestion(119, 1, 32, '119hr27', AMEND, '119hr27 offered B2'),
    '202533': HouseQuestion(119, 1, 33, '119hr27', 'On Passage', '119hr27 EH'),
}


def reconcile(action, receipt, edition, pins):
    """Return the canonical identity or None. Never rewrite an input or follow a URL."""
    q = QUESTIONS.get(action.key)
    if not q or action.stage != q.stage or action.source != q.index():
        return None
    urls = receipt.get('vote_sources')
    if type(urls) is not list or len(urls) != 1 or type(urls[0]) is not str:
        return None
    url = urls[0]
    if url == q.index() and 'index_observation' not in receipt:
        return q.key  # Original immutable canonical reference.
    if url not in (q.index(), q.index(padded=True)):
        return None
    observation = receipt.get('index_observation')
    expected = dict(identity=asdict(q), action_pin=action.pin(), requested=url,
                    final=url, redirects=[], status=200)
    if type(observation) is not dict or observation != expected:
        return None
    # Require a separate reviewed index observation, even for a sealed inventory.
    anchor = ('house-index-v1', edition, q.key, url)
    if digest(observation) != digest(expected) or pins.get(anchor) != digest(expected):
        return None
    return q.key
