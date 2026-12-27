# CE12: Escalate or resolve

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: Escalation Rules as Code". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: thirteen unit tests, each with a message for the student |

## The texts for Udemy

**Title:** Escalate or resolve

**Learning objective:** Decide with explicit rules when a support agent hands over to a person, when it asks one question, and when it goes on by itself.

**Instructions:**

The support agent of the EShopClaude shop should solve most cases itself, and it should hand over the right ones. Today it hands over simple cases, because the customer sounds angry, and it keeps cases that only a person can decide.

The model reads the message: does the customer ask for a person, and what does the policy say? The search gives the number of customers, and our code counts the tries. Together with the sentiment and a confidence score, these are the six fields of a case. Your code decides the next step.

Complete the function `next_step(case)`. It returns one of three words:

- `"person"`: a person of the team takes over now.
- `"ask"`: the agent asks the customer for one more detail.
- `"go on"`: the agent goes on and answers the customer itself.

What the team wants:

- A customer who clearly asks for a person does not want to answer a question first.
- When the search finds more than one customer, one short question solves it. Before that, nobody can decide what this customer wants.
- The agent may explain every answer that the policy gives. It may not make up an answer that the policy does not give.
- After `MAX_TRIES` tries without progress, the agent does not go on alone.

This text does not give you the order of the checks: decide it yourself. Before you write code, answer two questions. The case has six fields: which of them say how hard a case is, and which do not? And what happens first when two things are true, for example a clear wish for a person and two customers with the same name?

How this exercise differs from the code of the lecture: here the wish for a person can also be a `"maybe"`, and the policy can say no.

**Hints:**

1. The first check that applies decides. So write the check first that must win.
2. `len(case["customers"])` says how many customers the search found.
3. A policy that says no is an answer. A policy that is silent is none.

**Solution explanation:**

The solution has four checks, and their order is a part of the answer. A clear wish for a person comes first, with no question before it. After two tries without progress a person takes over, so the agent does not ask or try again and again. Then comes the question for one more detail, when the search found more than one customer: nobody can decide a case of the wrong customer. The last check is the policy: a silent one goes to a person, because the agent must not guess.

One place is free: the check of the tries can also stand after the question or at the end. The tests accept both.

Everything else stays with the agent. A `"maybe"` stays too: the agent offers its solution, and a person takes over when the customer then asks clearly. A policy that says no is an answer that the agent can explain.

Two fields are not used at all: the sentiment and the confidence score. An angry customer can have a simple case, and a model can be very sure and wrong. The exam guide calls both unreliable signs of how hard a case is.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce12_escalate_or_resolve
python -m unittest evaluate
```

You should see `Ran 13 tests` and `OK`. A test that fails shows one sentence or more that say what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce12.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against fourteen wrong solutions, which must fail too. Among them are a rule on anger, a rule on the confidence score, three rules that mix anger with another field, a question before a clear wish, and a person for every no of the policy: each one gets the message that explains its fault. Three other right ways to write the function pass.
