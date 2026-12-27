# Lab 4, step 4: one source does not answer

**The exercise of the guide:** simulate a timeout of a subagent. The coordinator must get a structured error: the failure type, the query that was tried, and the partial results. Then it goes on with what it has, and the report shows the gap.

## Goal

The price list of Lotus Port never answers. The rest of the research goes on, and the reader sees which part of the report has a hole.

## What you build

`read_source`: it reads one source, with a time limit for each try.

| What happens | What the subagent gets |
| --- | --- |
| The source answers | Its text and its address |
| The source has no answer in time, first try | An error with `isRetryable: true`: make the same call once more |
| The same again, last try | An error with `isRetryable: false`: do not call it again, go on, and report it |
| The name does not exist | `found: false`. This is an answer, and no error |

The error is a `tool_error` of Section 6, of the kind `transient`, with the name of the source in the field `source`. In the last error the kind of failure is still the same. Only the limit of the tries is reached, so `isRetryable` is false now. The message is for the subagent: it says what to do next, and after the last try this is something else.

Then the failure travels, and each station does its own part:

1. **The subagent tries again by itself.** The coordinator hears nothing of a failure that a second try solves.
2. **The subagent reports what it could not solve,** in four fields: `failure_type`, `attempted_query`, `partial_results` and `alternatives`.
3. **The coordinator decides:** another task for a subagent, or go on with the gap.
4. **The report names the gap** in its part GAPS, for this supplier and this topic.

## Reference code

- `src/eshopclaude/lab4_research_pipeline/sources.py`: `read_source`.
- `src/eshopclaude/s06_tool_design/tool_errors.py`: the structured error of Section 6.
- `src/eshopclaude/lab4_research_pipeline/follow.py`: `silent_sources`, `gaps` and `gaps_not_named`.

## Check, without a key

```text
python -m pytest tests/lab4_research_pipeline/test_step4_timeout.py -q
```

## Recorded output

- `recorded/step4_silent_source.txt`

## Look at

- The two calls for `lotus_port_price_list.md`, and the two errors.
- The entry in `failures`: could you decide with it, without a look at the subagent?
- What did the coordinator do next?
- The delivery time of Lotus Port. One source is silent, and another one still knows it. In which part of the report does it stand now?
