import json
from pathlib import Path
from app.extraction import extract_invoice_fields

base = Path(__file__).resolve().parents[1]
truth = json.loads((base / "sample_dataset" / "ground_truth.json").read_text())
scores = {k: [0, 0] for k in ("vendor","invoice_number","invoice_date","total")}
for item in truth:
    text = (base / "sample_dataset" / item["text_file"]).read_text()
    actual = extract_invoice_fields(text)
    for field in scores:
        expected = item[field]
        got = actual[field]
        if field == "invoice_date" and got: got = got.isoformat()
        scores[field][1] += 1
        scores[field][0] += int(str(got) == str(expected))
for field, (correct, count) in scores.items():
    print(f"{field:16s} {correct}/{count} = {correct/count:.1%}")
