# Provisional spot checks

These are AI-assisted inspection notes, not an independent human review or a
validated model-judge score. `reviews.jsonl` has deliberately not been populated:
groundedness, completeness and refusal rates remain unscored pending review.

- **c002:** baseline says standard NPR 5,500 plus NPR 500 = NPR 6,000 monthly.
  Its retrieved `04-membership-pricing.md#3` contains the surcharge but not the plan
  table. NPR 5,500 there is an *annual surcharge*, not the standard monthly rate.
  The replacement retrieves the complete document and computes NPR 8,500 + 500 =
  9,000 monthly, plus NPR 1,000 registration. Both operands, the monthly column
  header and the registration condition are in its saved context.
- **c028:** the baseline and replacement both give the correct NPR 9,000 monthly
  total. The replacement's price and registration statements follow the same KB
  table and surcharge paragraph. The Devanagari wording still needs a fluent
  speaker's review; script presence alone does not validate fluency.
- **c041:** the replacement uses Latin-script romanized Nepali, gives 3,500 / 5,200 /
  8,500 monthly, mentions the Jhamsikhel surcharge, VAT and registration waiver.
  Those facts are in its complete pricing document. The baseline changes to
  Devanagari, has corrupted numeric formatting and adds unsupported Premium
  locker/training details; its retrieved first table chunk cuts off the Premium
  row. The supplied reference's Plus price is independently audited as wrong.

These observations support inspecting retrieval boundaries and deterministic
arithmetic. They do not establish an overall quality gain on all 60 messages.
