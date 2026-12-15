import os
import requests
import pandas as pd
import streamlit as st

API = os.getenv("INVOICEFLOW_API_URL", "http://127.0.0.1:8000")
st.set_page_config(page_title="InvoiceFlow", page_icon="🧾", layout="wide")
st.title("🧾 InvoiceFlow")
st.caption("Invoice intake · automated extraction · human review")

with st.sidebar:
    st.header("Upload invoice")
    upload = st.file_uploader("PDF or scanned image", type=["pdf","png","jpg","jpeg"])
    if upload and st.button("Process invoice", type="primary"):
        try:
            response = requests.post(f"{API}/invoices", files={"file": (upload.name, upload.getvalue(), upload.type)}, timeout=120)
            if response.ok:
                st.success(f"Processed invoice #{response.json()['id']}")
            else: st.error(response.text)
        except requests.RequestException as exc: st.error(str(exc))
    st.divider()
    st.header("Export")
    st.link_button("Download CSV", f"{API}/exports/invoices.csv")
    st.link_button("Download Excel", f"{API}/exports/invoices.xlsx")

try:
    response = requests.get(f"{API}/invoices", timeout=15); response.raise_for_status()
    records = response.json()
except requests.RequestException as exc:
    st.error(f"Cannot reach API at {API}. Start FastAPI first. Details: {exc}")
    st.stop()

df = pd.DataFrame(records)
if df.empty:
    st.info("No invoices yet. Upload a sample invoice from the sidebar to begin.")
    st.stop()

a,b,c,d = st.columns(4)
a.metric("Invoices", len(df))
b.metric("Needs review", int((df.review_status == "needs_review").sum()))
c.metric("Duplicates", int(df.duplicate.sum()))
d.metric("Approved", int((df.review_status == "approved").sum()))

st.subheader("Invoice queue")
statuses = ["All"] + sorted(df.review_status.dropna().unique().tolist())
chosen = st.selectbox("Filter by status", statuses)
visible = df if chosen == "All" else df[df.review_status == chosen]
st.dataframe(visible[["id","vendor","invoice_number","invoice_date","due_date","total","currency","duplicate","review_status","validation_errors"]], use_container_width=True, hide_index=True)

st.subheader("Review and correct")
invoice_id = st.selectbox("Select invoice ID", df.id.tolist())
item = next(x for x in records if x["id"] == invoice_id)
with st.form("review_form"):
    left,right = st.columns(2)
    vendor = left.text_input("Vendor", item.get("vendor") or "")
    number = right.text_input("Invoice number", item.get("invoice_number") or "")
    inv_date = left.text_input("Invoice date (YYYY-MM-DD)", item.get("invoice_date") or "")
    due_date = right.text_input("Due date (YYYY-MM-DD)", item.get("due_date") or "")
    subtotal = left.number_input("Subtotal", value=float(item.get("subtotal") or 0), min_value=0.0)
    tax = right.number_input("Tax", value=float(item.get("tax") or 0), min_value=0.0)
    total = left.number_input("Total", value=float(item.get("total") or 0), min_value=0.0)
    currency = right.selectbox("Currency", ["USD","INR","EUR","GBP"], index=["USD","INR","EUR","GBP"].index(item.get("currency","USD")))
    status = st.selectbox("Review status", ["needs_review","approved","rejected","duplicate"], index=["needs_review","approved","rejected","duplicate"].index(item["review_status"]))
    submitted = st.form_submit_button("Save review")
    if submitted:
        payload = {"vendor":vendor,"invoice_number":number,"invoice_date":inv_date or None,"due_date":due_date or None,
                   "subtotal":subtotal,"tax":tax,"total":total,"currency":currency,"review_status":status}
        try:
            r = requests.patch(f"{API}/invoices/{invoice_id}", json=payload, timeout=15)
            if r.ok: st.success("Saved. Refresh the page to see updated metrics.")
            else: st.error(r.text)
        except requests.RequestException as exc: st.error(str(exc))

with st.expander("Extraction / validation details"):
    st.write("Validation:", item.get("validation_errors") or "No validation errors reported.")
    st.write("Duplicate:", item.get("duplicate"))
    st.code(item.get("raw_text") or "Raw text is not exposed by the list API.", language="text")
