# Lab 4, step 5: two sources, two numbers

**The exercise of the guide:** test with sources that disagree, for example two credible sources with different statistics. The synthesis must keep both values with their sources, and choose neither one. And the report must show what is well established and what is contested.

## Goal

A survey is published now. Harbor Dock promises 10 days, and 23 shops waited 17 days on average. Both numbers must stand in the report, side by side, with their sources.

## What you build

`wrong_places`: it finds each claim that does not stand in the part of the report where it belongs.

The merge of Section 13 says which part that is, and the model has not seen this result. So two ways to sort the claims are compared: the one of the model and the one of code.

| The claims together | Their part |
| --- | --- |
| Two publishers, one value | WELL ESTABLISHED |
| Two publishers, two values | CONTESTED |
| One publisher, and a new value later | CHANGED OVER TIME |
| One publisher, one value | ONE SOURCE ONLY |

A claim is there when one line of this part has its value, its document and its date. So a report that picks one number fails, and so does a report with the mean value of both.

## Reference code

- `src/eshopclaude/lab4_research_pipeline/follow.py`: `parts_of` and `wrong_places`.
- `src/eshopclaude/s13_reliability/merge.py`: `merge` and `lost_claims`.
- `src/eshopclaude/lab4_research_pipeline/agents.py`: the prompt of `report-writer`, with the five parts.

## Check, without a key

```text
python -m pytest tests/lab4_research_pipeline/test_step5_two_numbers.py -q
```

## Recorded output

- `recorded/step5_two_numbers.txt`

## Look at

- The part CONTESTED: both numbers, both sources, and what each source says about itself.
- The delivery time of Harbor Dock in `recorded/step3_findings_as_data.txt`. In which part did it stand before the survey?
