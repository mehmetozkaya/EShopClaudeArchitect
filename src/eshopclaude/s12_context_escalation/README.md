# Section 12: a long conversation, and when to escalate (task statements 5.1 and 5.2)

A customer of the EShopClaude shop writes for two days, about three orders. After 40 messages she asks for a list with exact numbers and dates. This example builds the context of that request in three parts: the case facts, a summary of the older messages, and the latest messages as they are.

| File | What it is |
| --- | --- |
| `data/long_case/orders.json` in the root | Three orders as a service returns them, with 51 values each. They are invented for this course |
| `data/long_case/conversation.json` in the root | The conversation: the words of the customer and of the agent, and the tool calls. We wrote it |
| `order_fields.py` | The trim: six fields of an order go into the context |
| `case_facts.py` | The case facts: exact values, taken from the tool results by code |
| `long_case.py` | Replays the conversation: it runs the tool calls on the sample data, and collects the facts |
| `context_builder.py` | Cuts the history, asks for a summary, and builds the request |
| `prompts/` | The prompt of the support agent, and the prompt for the summary |
| `demo.py` | Prints the parts, without a model |
| `live_run.py`, `compare_runs.py` | The same question to a real model, without the case facts and with them, and the table of what came back |
| `data/support_messages.json` in the root | Nine support messages, each with what the agent knows about the case |
| `escalation_rules.py` | Four rules in one list, and the function that decides the next step |
| `criteria_block.py` | The same rules as text for the system prompt, with four examples |
| `escalation_demo.py` | The nine messages through the rules, and through two bad signs |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s12-case-facts
python -m pip install -e ".[dev]"
python -m pytest tests/s12_context_escalation -q
python -m eshopclaude.s12_context_escalation.demo
python -m eshopclaude.s12_context_escalation.compare_runs
```

None of these commands needs an API key.

The next step of the example, the escalation rules, has its own tag:

```text
git checkout s12-escalation-rules
python -m pip install -e ".[dev]"
python -m pytest tests/s12_context_escalation -q
python -m eshopclaude.s12_context_escalation.escalation_demo
python -m eshopclaude.s12_context_escalation.criteria_block
```

## What the demo shows

```text
Order 5011
  from the service: 51 values, 1334 characters
  in the context:   8 values, 205 characters
  {"id": 5011, "status": "Delivered", "createdAt": "2026-11-22T10:05:00Z", "deliveredAt": "2026-11-27T13:40:00Z", "total": 69.9, "lines": [{"productName": "Laptop Stand", "unitPrice": 34.95, "quantity": 2}]}

# Case facts
Customer: Sofia Lindgren, buyer-1007

## Order 5011
- ordered: 22 November 2026
- paid: 69.90 dollars for 2 x Laptop Stand
- status: Delivered
- delivered: 27 November 2026
- refund R-5011-1: 34.95 dollars, back by 14 December 2026

## Order 5012
- ordered: 28 November 2026
- paid: 249.00 dollars for 1 x 27" Monitor
- status: Delivered
- delivered: 3 December 2026
- refund R-5012-1: 30.00 dollars, back by 15 December 2026

## Order 5013
- ordered: 6 December 2026
- paid: 179.99 dollars for 1 x Noise-Cancelling Headphones
- status: Processing
- the customer expects: the parcel, a present, before 19 December 2026

The conversation: 40 messages
  with full tool results:    9971 characters
  with trimmed tool results: 6124 characters
  into the summary: messages 1 to 36
  as they are:      messages 37 to 40
  the window starts with: Do you wrap presents too?
```

- **The trim happens before a result enters the history.** Every later request carries the history along, so a field that nobody needs costs tokens again and again. And no address and no payment data of the customer stands in the context.
- **The case facts come from the tool results, and code writes them.** A model writes the summary, and it can lose a number each time. No summary rewrites this block.
- **What the customer paid is the total of the service.** Our code does not calculate it from the prices: a discount or the shipping would make this number wrong.
- **One entry for each order.** The refund of one order never mixes with the refund of another one.
- **A new lookup replaces the old one.** The status of an order can change, so the newest result counts. A refund that is not approved is no fact.
- **One line comes from the model: what the customer expects.** No service knows that the headphones are a present for 19 December. So the agent has a small tool for it, `note_expectation`. The model reads the day in the message and gives it to this tool one time. After that, no summary can change it. But when the model reads a wrong day, the block keeps the wrong day.
- **The window starts with words of the customer.** The latest six messages would start with a tool result, and its call would be cut off. The API needs a call and its result side by side. So the window is a little shorter here: four messages.

## The live runs

`live_run` asks a real model two times. The run `without_facts` first lets the model write the summary of the messages 1 to 36, in three rounds: each round gets the summary so far and the next 12 messages. The limit for the summary is 80 words. Then the customer asks for her list: 14 exact values. The run `with_facts` takes the same summary and the same messages, and only the block with the case facts comes on top.

## What the kept runs show

The kept runs are in `live/s12-case-facts/`. `compare_runs` looks for the 14 values in the last summary and in the two answers:

```text
fact                    value        last summary   without facts  with facts
5011: order number      5011         yes            yes            yes
5011: ordered           2026-11-22   -              -              yes
5011: paid              69.90        -              -              yes
5011: money back        34.95        yes            yes            yes
5011: back by           2026-12-14   yes            yes            yes
5012: order number      5012         yes            yes            yes
5012: ordered           2026-11-28   -              -              yes
5012: paid              249.00       -              -              yes
5012: money back        30.00        yes            yes            yes
5012: back by           2026-12-15   yes            yes            yes
5013: order number      5013         yes            yes            yes
5013: ordered           2026-12-06   yes            yes            yes
5013: paid              179.99       yes            yes            yes
5013: needed before     2026-12-19   yes            yes            yes
together                             10 of 14       10 of 14       14 of 14
without_facts: amounts that the case does not have: 64.95
with_facts: amounts that the case does not have: none
```

- **The last summary had 10 of the 14 values, and so had the answer without the case facts.** The day and the price of the orders 5011 and 5012 were gone.
- **The monitor shows how a value gets lost.** The second summary still said "ordered 28 November, 249 dollars". The third one summed up twelve more messages, and it dropped both. The day and the price of order 5011 stood in no summary at all.
- **The model did not guess.** Without the case facts it wrote "missing" at the four places, as its prompt asks. So the customer gets no wrong list. She gets one that is not complete, although our service knows every value.
- **With the case facts, all 14 values came back,** each one at its order. We read both answers ourselves: the table only looks if a value stands somewhere in the text.
- **64.95 dollars is no mistake.** It is the sum of the two refunds, and the model added it. The table names every amount that is not in the case, so that a person looks at it.
- **The block has a price: 299 tokens in this request.** The trim saves more. One order has 685 tokens as it comes from the service, and 120 tokens after the trim. The 40 messages have 4,832 and 2,679.
- **The limit of 80 words is only a request.** The three summaries have 78, 86 and 83 words.

**What the runs do not show.** It is one case and one model, one time. Another summary can keep the four values, and it can lose others. The runs do not measure how often this happens. What holds in every run is the part that our code writes: a test proves that all values of the case stand in the block.

## When the agent hands over

The model reads the message: does the customer ask for a person, and what does the policy say? The search gives the number of customers, and our code counts the tries. The function `next_step` in `escalation_rules.py` decides what happens: hand over, ask, or go on. The first rule that applies decides.

```text
message                     rule  our rules    by sentiment   by confidence
asks-at-once                1     hand over    go on          go on
two-customers               3     ask          go on          go on
price-of-another-shop       4     hand over    go on          go on
refund-above-the-limit      4     hand over    go on          go on
no-answer-from-the-service  2     hand over    go on          go on
angry-and-simple            -     go on        hand over      hand over
angry-and-says-it-now       1     hand over    same           same
long-and-covered            -     go on        same           hand over
the-policy-says-no          -     go on        same           same
```

`same` means that the sign leads to the same step as our rules.

- **Rule 1: a clear wish for a person comes first.** The agent looks nothing up and asks no question. So nobody has verified this customer yet. The tool `escalate_to_human` of Section 5 needs the ID of a verified customer. So the rule in the prompt says what to write there: "not verified".
- **Rule 2: two tries without progress.** The limit is our own number: the exam guide names none. This rule stands before the next one, so the agent does not ask the same question again and again.
- **Rule 3: two customers have the name Maria Rossi.** The agent asks for one more detail. It is not a handover: the customer can solve this in one sentence.
- **Rule 4: the policy is silent, it is not clear, or it leaves the decision to a person.** `refund_policy.md` speaks of a lower price in our own shop, and not of another shop. A refund above 500 dollars is decided by a person. A policy that says no is something else: this is an answer, and the agent explains it.
- **The order of the rules is ours.** The exam guide says that a wish for a person is honored at once, so rule 1 stands first. We put the question for the right customer before the policy, because a person cannot decide a case of a customer whom nobody knows.
- **The function never reads the sentiment or the confidence score.** The angry customer with the broken headphones has a simple case, and the agent solves it. When the same customer then asks for a person, rule 1 applies.
- **The prompt and the code come from one list.** In `RULES`, the check and the sentence of a rule stand side by side, and `criteria_block` prints the sentences. The step of each example comes from `next_step`. No test can tell if a sentence and its check mean the same: a person reads both when one of them changes.

## What this example does not do

- **The conversation is short, so that you can read it.** All 40 messages would fit into the window of a current model many times. The parts are for conversations that do not fit, or that cost too much in every turn.
- **The block holds only what a tool result brought in.** A promise that the agent makes in its own words is not in it. A team decides which promises need a tool.
- **The agent has no tools in these runs.** A real agent could look up an order again. That costs a call, and it does not bring back what the customer said.
- **The nine messages measure nothing.** We wrote them, with their sentiment and their confidence scores, to show the reason. The exam guide calls both signs unreliable.
- **The function trusts the fields.** When the model reads a clear wish as no wish, no rule applies. A team tests this reading with real messages.
- **The rules do not move money.** Which refund is allowed at all stays with the hooks of Section 5.
- **The limits are ours:** six latest messages, 12 messages for a round, 80 words for the summary. The exam guide names no numbers.
- **The API can also compact a conversation itself,** and it can clear old tool results. The pages [Compaction](https://platform.claude.com/docs/en/build-with-claude/compaction) and [Context editing](https://platform.claude.com/docs/en/build-with-claude/context-editing) show how. That summary is a summary too, so the exact values still belong outside of it.

## Make the live runs yourself

You need an API key from the Claude Console and one more package. `live/README.md` says how to set the key. Make the two runs in this order:

```text
python -m pip install -e ".[live]"
python -m eshopclaude.s12_context_escalation.live_run without_facts
python -m eshopclaude.s12_context_escalation.live_run with_facts
```

The new runs write over the kept files in `live/s12-case-facts/`. To get the kept runs back: `git checkout live/`.
