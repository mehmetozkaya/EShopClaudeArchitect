# Lab 3, step 2: a retry loop that knows its limits

**The exercise of the guide:** when the validation fails, send a follow-up request with the document, the failed extraction and the specific error. Track which errors a retry can solve, such as a wrong format, and which it cannot, because the information is not in the document.

## Goal

The records of step 1 go through the validation. Each error gets one of three results: solved by a retry, not solved, or never tried. Solved means that the value is right in the end. When only the error is gone, and the new value is not in the document, the retry has made it worse: the text names such a value on its own line.

## What you build

`read_text`, the loop of Section 11 for any text. It can start with an answer that is there already. So step 2 uses the records of step 1, and it pays only for the retries. Step 4 uses this again for the answers of a batch.

| What the validation finds | What the loop does |
| --- | --- |
| An error, for example an order number in another form | A retry with the document, the record and the exact error |
| The same error after a retry | Stop, and hand over to a person: the document can be wrong itself |
| Another error after two retries | Stop, and hand over to a person |
| No error, but a null that accounting needs | Hand over at once: no request can find a value that is not in the document |
| No record in the answer | The same request once more, inside the same limit |

## Reference code

- `src/eshopclaude/lab3_invoice_pipeline/pipeline.py`: `read_text`, and the reasons for a person.
- `src/eshopclaude/s11_structured_output/invoice_model.py`: the checks with Pydantic.
- `src/eshopclaude/s11_structured_output/retry_loop.py`: the retry message.

## Check, without a key

```text
python -m pytest tests/lab3_invoice_pipeline/test_step2_loop.py -q
```

## Recorded output

- `recorded/step2_retry.txt`

## Look at

- The lines `changed:`: every value that is new after a retry.
- `harbor-2290`: the error stands in the document, and not in the record. What did the model do when we asked again?
- The last lines: the documents that went to a person without a retry.
