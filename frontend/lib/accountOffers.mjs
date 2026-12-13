// Scope and exact text checked by checkpoints/prior-text/test_sequence.py.
const print = "https://www.govinfo.gov/content/pkg/BILLS-118hr4665rh/pdf/BILLS-118hr4665rh.pdf";
const record = "https://www.govinfo.gov/content/pkg/CREC-2023-09-28/html/CREC-2023-09-28-pt1-PgH";

function entry(roll, printed, page, line, account, dollars, offerPage, decisionPage, text, paired) {
  const action = "house:118:1:" + roll;
  return Object.freeze({
    action, parent: "118hr4665", stage: "floor", question: "On Agreeing to the Amendment",
    recorded: "2023-09-28", report: "118-216", part: "D", printed,
    voteSources: Object.freeze(["https://clerk.house.gov/Votes/2023" + roll,
      "https://clerk.house.gov/evs/2023/roll" + roll + ".xml"]),
    decision: Object.freeze({ action, stage: "recorded", result: "rejected",
      page: decisionPage, source: record + "4802-2.htm" }),
    offer: Object.freeze({ action, stage: "offered", date: "2023-09-28", text,
      page: offerPage, source: record + "4719-3.htm", account, dollars, printPage: page,
      line, printSource: print + "#page=" + page, offsetSource: paired ? print + "#page=296" : null }),
  });
}

export default Object.freeze([
  entry(463, "10", 22, 8,
    "Commission on Security and Cooperation in Europe, Salaries and Expenses",
    "$2,908,000", "H4759", "H4804",
    "Page 22, line 8, after the dollar amount, insert ``(reduced by $2,908,000)''. Page 296, line 17, after the dollar amount, insert ``(increased by $2,908,000)''.", true),
  entry(464, "13", 24, 8,
    "U.S. Agency for International Development (USAID), Operating Expenses",
    "$607,404,000", "H4760", "H4804",
    "Page 24, line 8, after the first dollar amount, insert ``(reduced by $607,404,000)''.", false),
  entry(465, "15", 25, 21,
    "USAID Capital Investment Fund",
    "$230,599,000", "H4761", "H4805",
    "Page 25, line 21, after the dollar amount, insert ``(reduced by $230,599,000)''. Page 296, line 17, after the dollar amount, insert ``(increased by $230,599,000)''.", true),
]);
