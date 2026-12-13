# Verified role line · native expanded receipt

Base cbdf4bc93b9f7240e878770a2900587f9ad9c8c6. This is a source-only work
checkpoint. No API payloads, personal vote marks, publication or profile edits.

IssueDetail carries the evidence response member ID separately from the selected
profile. ActionReceipt renders VerifiedRoleLine inside expanded details only.
The resolver requires both IDs, the precise House question and session, parent
reference, local date and Clerk source. It checks supplied raw and projected
identities and sources. Only generated proof can supply a link. Unsupported
or conflicting inputs return no markup. The card, existing sources and title
remain independent of the optional line.

The compiler verifies the prior inventory bytes and exact stage receipts.
One match is eligible for the native vote slot, M001184 on house:118:1:497.
BILLSTATUS establishes sponsorship and the Record at H4835 establishes direct
presentation. The two IH resolutions have **no vote binding**. The introduction
variant requires the exact document ID, measure, stage, day, member, source URL
and XML digest. It is tested in isolation for a future document surface.
F000477 has no eligible positive here. No absence claim is rendered.

## Offline checks

From repository root with Python 3.11+, Node 24 and the frontend lockfile
dependencies installed, run these commands. Set CHROMIUM_PATH to a system
Chromium executable if Playwright's bundled browser is unavailable.

    set -e
    sh checkpoints/role-ledger/replay.sh
    (cd checkpoints/role-inventory && sha256sum -c SHA256SUMS && python -B -m unittest test_inventory)
    python -B checkpoints/role-card/compile.py
    node checkpoints/role-card/dispositions.mjs | sha256sum
    cd frontend
    node --test tests/verified-role.test.mjs
    node tests/role-phone.cjs

The compiler compares in memory by default. Its --write option regenerates
only lib/roleEvidence.mjs. The operator stream SHA-256 is
1d0714e9816b4d36f6074ac196b6caaf6c6b73eb8b2606189b53b6e43ce5d2a5.
It retains all 92 outstanding inventory entries including the seven prior
controls and four text holds. Three separate routing entries identify
eligible source types. A missing cosponsor field remains open even when
sponsorship is verified. For card-level diagnostics roleDecision returns
a disposition without logging traffic or exposing queue copy on the card.

Phone verification uses static React rendering of ActionReceipt and two
separate introduction examples with the app CSS at 320px. TEST_A and TEST_B
are synthetic issue contexts. Fixtures omit positions. Link targets are
checked against pinned sources without visiting them. This does not establish
live link availability, API coverage, hydration or production visibility.
