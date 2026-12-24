# Section 10: a review prompt before and after (task statements 4.1 and 4.2)

A review job writes many findings, and the developers dismiss more than half of them. This example shows two things: how a team finds the noisy category, and how the same model reviews the same change with a vague prompt and with a precise one.

Everything here is about the prompt: one request to the Messages API for each prompt, and no pipeline.

| File | What it is |
| --- | --- |
| `prompts/first_review.md` | The first prompt: three lines of general advice |
| `prompts/second_review.md` | The second prompt: what to report, what to skip, two severities with a code example each, and two examples of a decision |
| `change/` | The change that both prompts review: the vouchers of the Basket service, and their tests |
| `known_problems.json` | The four problems that we put into the change. The model does not get this file |
| `review.py` | Builds the request. Both requests are the same, but for the system prompt |
| `live_run.py` | Sends the two requests to a real model |
| `labeled_findings.json` | 42 findings of a review job, each with the decision of a developer. They are invented for this course |
| `count_dismissed.py` | Counts the dismissed findings of each category |
| `run_labels.json` | Our own decision on every finding of the two kept runs, with the reason |
| `compare_runs.py` | Puts the two kept runs side by side |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s10-review-prompt
python -m pip install -e ".[dev]"
python -m pytest tests/s10_prompt_precision -q
python -m eshopclaude.s10_prompt_precision.count_dismissed
python -m eshopclaude.s10_prompt_precision.compare_runs
```

None of these commands needs an API key.

## The noisy category

`count_dismissed` prints this table:

```text
42 findings, 40 decided, 21 of them dismissed
The limit: more than 50% dismissed, with 5 decisions or more

category       decided  dismissed  share
style               12         11    92%  #########   above the limit
comments            10          8    80%  ########    above the limit
tests                5          1    20%  ##          keep
behavior             9          1    11%  #           keep
customer data        4          0     0%              too few decisions

Without comments and style: 2 of 18 findings dismissed
The price for that time: 3 accepted findings are missing too
```

- **A share, and not a number.** A category with many findings can have many dismissed ones and still be right most of the time.
- **An open finding does not count.** Nobody has decided yet, so it says nothing about the prompt.
- **Both limits are our own numbers.** The exam guide names none.
- **Two categories are above the limit, and they get two different answers.** `style` goes away for good: this is work for a linter and a formatter. `comments` is switched off only for a time, while its text in the prompt gets better: look at the two accepted findings of this category. Both say that a comment and the code do not agree. This is the criterion of the second prompt.

## The two prompts

The first prompt says "check that the comments are accurate" and "be conservative". It sounds careful, but it does not say what a finding is. The second prompt says it with four parts:

1. **Report:** four categories, each with the condition that makes a finding.
2. **Skip:** what other tools check, and three patterns that this team accepts.
3. **Severity:** two words, each with its meaning and one line of code as an example. They are the two severities of the review job of Section 9.
4. **Two examples.** The first one puts a pattern that is fine beside a real problem that looks the same. The second one is a function with two branches and a test for only one of them. Each example ends with the reason.

The examples use code of other services, and none of them is a line of the change.

**For the review job of Section 9,** the parts "Report", "Skip" and "Severity" go into `team-setup/REVIEW.md`, beside the rules that stand there. There, the skip list takes the place of the sentence "Style and naming are a nit at most". The limit of three nits in one review stays, so in the job a fourth nit is left out. The part on the form stays out: there, the schema gives a finding its form. To count per category, that schema first needs a field for the category.

## What the two kept runs show

Both runs are in `live/s10-review-prompt/`. `compare_runs` puts them side by side:

```text
                           first prompt  second prompt
last_day_refused                  found          found
second_voucher                    found          found
email_in_log                      found          found
no_test_for_minimum           not found          found
accepted, not planned                 0              0
dismissed                             0              0
all findings                          3              4
```

- **Both prompts found the three important problems.** On this small change, the model did not need criteria for them.
- **Only the second prompt reported the missing test.** The first prompt asks for findings of high confidence, and it does not name tests. The second one names them, and calls such a finding a `nit`. The kept file does not say why the model left it out in the first run.
- **Only the second prompt gave each finding a category and a severity.** The first answer is three good paragraphs. A person can read them, but a program cannot sort or count them by category.
- **No finding was dismissed, in both runs.** So these runs do not show the noise that the exam guide warns about. The labeled findings above show it, and they are invented.

What we take from it: a vague prompt can work well on one change. But it does not say what the team wants to see, so the model decides that by itself, in each run again.

## What this example does not do

- The comparison is not neutral. We wrote the change ourselves, with one problem for each of the four categories of the second prompt. So read the two runs as an example of what criteria do, and not as proof of how much better they are.
- One run of each prompt is no measurement. The same prompt can give another answer tomorrow. A team tries a new prompt on many labeled changes before it switches a category on again.
- The second example of the second prompt is close to our change: it is an untested branch too, and the finding of the kept run repeats a sentence of it.
- The four known problems are ours. A model can find another real problem, and the labels say so.
- The labels of the two runs are our decision. Another team can accept what we dismiss: that is why its own patterns belong in the prompt.
- The prompt asks, and it does not guarantee. A rule that must always hold needs code.

## Make the live runs yourself

You need an API key from the Claude Console and one more package. `live/README.md` says how to set the key.

```text
python -m pip install -e ".[live]"
python -m eshopclaude.s10_prompt_precision.live_run
```

The new runs write over the kept files in `live/s10-review-prompt/`. Then our labels do not fit them any more: `compare_runs` says so, and some tests fail. To label your own findings, change `run_labels.json`: one entry for each finding, in the order of the answer.

```text
{"run": "first_prompt", "finding": 1, "label": "accepted", "problem": "last_day_refused", "reason": "One sentence."}
```

`label` is `accepted` or `dismissed`. `problem` is the `id` of one of the four known problems, or `null` for every other finding. To get the kept runs back: `git checkout live/`.
