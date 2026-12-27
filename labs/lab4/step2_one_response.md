# Lab 4, step 2: two calls in one response

**The exercise of the guide:** let the coordinator start several subagents in a single response, and measure how much faster this is than one after the other.

## Goal

Two runs with the same question and the same subagents. Step 1 started both in one response. Now the coordinator starts one, waits for its report, and then starts the other one.

## What you build

`times`: it reads the start and the end of each subagent, and it measures two things:

- **together:** the time from the first start to the last report. This is what a user waits for.
- **alone:** the working times of all subagents, added. This is the least that the same work needs one after the other.

It also says if one response started them all: then their calls have the same message ID.

Only one sentence in the prompt of the coordinator is different between the two runs: `IN_ONE_RESPONSE` or `ONE_AFTER_THE_OTHER`.

## Reference code

- `src/eshopclaude/lab4_research_pipeline/follow.py`: `subagent_runs` and `times`.
- `src/eshopclaude/lab4_research_pipeline/coordinator.py`: the two sentences.

## Check, without a key

```text
python -m pytest tests/lab4_research_pipeline/test_step2_time.py -q
```

## Recorded output

- `recorded/step2_one_after_the_other.txt`
- `recorded/step1_two_subagents.txt`, for comparison

## Look at

- The last lines of both files. In which run is "both reports are there after" longer than the two working times together, and why?
- The second prompt of the slower run. Does it use something from the first report? This is the one good reason to wait.
