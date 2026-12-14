# Ukraine security assistance funding

Run `sh assistance.sh` and `python -B -m unittest test_assistance` here. The first rebuilds the public discovery snapshot. Both check the frozen comparison design, reviewed public extracts and decision fingerprints offline. The provision judgments are manual. A changed record needs fresh review.

## One shared effect

* [304](https://clerk.house.gov/Votes/2023304) on July 13, 2023 proposed inserting a prohibition in H.R. 2670, subtitle A of title XVIII. It would bar making federal funds available to provide security assistance to Ukraine even under another Act. The overlap is by purpose. The amendment never names USAI. The [floor substitute §1223](https://www.govinfo.gov/content/pkg/CREC-2023-07-12/pdf/CREC-2023-07-12-house.pdf#page=107) extends the initiative under [§1250](https://www.govinfo.gov/content/pkg/PLAW-114publ92/html/PLAW-114publ92.htm), which expressly identifies security assistance to Ukrainian forces. The original authority illustrates the purpose only. The separate strike of §1223 and two other sections failed on Roll 303.
* [148](https://clerk.house.gov/Votes/2024148) on April 20, 2024 proposed reducing every dollar amount in H.R. 8035 to zero. The [Part A amended supplemental text](https://www.govinfo.gov/content/pkg/CREC-2024-04-20/pdf/CREC-2024-04-20-house.pdf#page=38) includes $13,772,460,000 for USAI through September 30, 2025 within a larger allocation. It incorporates [§8148 terms](https://www.govinfo.gov/content/pkg/PLAW-118publ47/html/PLAW-118publ47.htm) covering assistance to Ukraine’s security forces. The prior amendment addressing §§401–403 and 407 failed on Roll 147.

Both proposals would withhold new funds for direct security assistance through USAI if enacted. The first is a general purpose restriction in an authorization bill. The second would zero the new allocation along with unrelated dollar amounts in a separate appropriations bill. They are independent proposals with different legal operations. Neither was a standalone decision on that program. The comparison establishes no cancellation of existing funds, equivalence of all covered expenses, available balance or reason for a vote.

## Independent but outside the test

[305](https://clerk.house.gov/Votes/2023305) would strike [§750](https://www.govinfo.gov/content/pkg/CREC-2023-07-12/pdf/CREC-2023-07-12-house.pdf#page=76) in H.R. 2670. That section requires a feasibility study of collaboration on injury treatment centers. It neither creates the centers nor allocates USAI funds. Compared with 148 this is a distinct legislative episode without the shared funding effect.

All three amendments were rejected in Committee of the Whole. No member attribution follows.

## Source boundaries

assistance.json holds selected official excerpts with whitespace joined, including partial context around provisions. Compare the complete operative sentences and insertion instructions separately. Blank section markers and the punctuation after “following” vary across report and floor extracts. No full-document equality is assumed. PDF fragments are page references. The result locator names the preceding recorded question because identical disposition lines recur on one page. No individual vote rows are required. Prior amendments are sequence checks only.

## Test-only finding and evidence

The first sentence under “One shared effect” is the fixed comparison. The fixture
may show it only for two distinct, directly relevant, independently admitted
actions in the same synthetic owner and edition. Each action must match its own
question, stage, operative language, limitation and reviewed document digest.
The 2023 program authority supplies context for the type of assistance. Its
historical appropriation period cannot establish a 2023 balance. The 2024 zeroing
instruction needs both the account proviso and its incorporated terms. The
study amendment and duplicates cannot fill a missing receipt.

The offline test mounts the existing ActionReceipt component with the two reasons,
exceptions and source links. The second fixture deliberately lacks one action.
The same complete evidence works independently for either synthetic owner.
No route, profile, ballot, comparison of members or editorial selection is added.
The script checks exact hrefs without following them. It cannot establish that
a reader understood the comparison or that any person endorsed it.

From this directory run with backend dependencies installed

```sh
sh assistance.sh
PYTHONPATH=../../backend python -B -m unittest test_finding_map test_member_first test_assistance test_selector_shadow test_selection_diff
cd ../../frontend
node tests/finding-map.cjs
```

Use the existing frontend dependencies and a test environment with esbuild on
the Node resolution path. Set CHROMIUM_PATH for a system Chromium. The browser
bundle stays in memory. No server or attachment is required.
