import streamlit as st
from decimal import Decimal
from datetime import date
import tempfile, pathlib
from amendmenttrace.schemas import CovenantRule
from amendmenttrace.finance.calculator import calculate
from amendmenttrace.ingestion.processor import process_bytes, sha256_bytes
from amendmenttrace.storage import init_db, add_document, list_documents, get_document, delete_document, search_evidence
from amendmenttrace.contracts.compare import compare_clauses
from amendmenttrace.waivers import waiver_status

st.set_page_config(page_title="AmendmentTrace",page_icon="📑",layout="wide")
init_db()
st.title("📑 AmendmentTrace")
st.caption("Evidence-first credit agreement and covenant research workbench")
st.warning("Research prototype. Synthetic/demo use only. Not legal advice, not a credit decision, and not a substitute for executed-document review.")

tabs=st.tabs(["Overview","Documents","Evidence search","Covenant calculator","Amendment comparison","Waiver tracker"])
with tabs[0]:
    docs=list_documents()
    a,b,c=st.columns(3)
    a.metric("Documents",len(docs))
    b.metric("Extracted pages",sum(d.get("page_count") or 0 for d in docs))
    c.metric("Extracted characters",sum(d.get("character_count") or 0 for d in docs))
    st.subheader("Research workflow")
    st.markdown("1. Upload agreements, amendments and financial statements.  2. Inspect extracted text and page references.  3. Compare clause text and resolve effective versions.  4. Calculate ratios from verified inputs.  5. Record evidence and review uncertainty.")
    st.info("No LLM-generated conclusion is treated as verified. Add an LLM provider only behind evidence-grounded, schema-validated extraction and human review.")
with tabs[1]:
    st.subheader("Upload documents")
    uploads=st.file_uploader("Choose PDF, DOCX or Excel files",type=["pdf","docx","xlsx","xlsm"],accept_multiple_files=True)
    category=st.selectbox("Document category",["credit_agreement","amendment","financial_statement","waiver","other"])
    use_ocr=st.checkbox("Attempt Tesseract OCR for scanned PDF pages",True)
    if st.button("Process uploads",disabled=not uploads):
        for f in uploads:
            try:
                pages,meta=process_bytes(f.name,f.getvalue(),use_ocr)
                docid=add_document(f.name,category,f.type,sha256_bytes(f.getvalue()),pages,meta)
                st.success(f"Processed {f.name}: {len(pages)} page/block records (ID {docid[:8]}).")
            except Exception as e: st.error(f"{f.name}: {e}")
    docs=list_documents()
    st.subheader("Document register")
    if docs:
        st.dataframe([{"ID":d["id"],"Filename":d["filename"],"Category":d["category"],"Pages":d["page_count"],"Characters":d["character_count"],"Uploaded":d["uploaded_at"]} for d in docs],use_container_width=True)
        selected=st.selectbox("Inspect document",options=[d["id"] for d in docs],format_func=lambda x:next(d["filename"] for d in docs if d["id"]==x))
        if selected:
            doc=get_document(selected)
            for page in doc["pages"]:
                with st.expander(f"Page / record {page['page_number']} · {page['extraction_method']}"):
                    st.text_area("Extracted text",page["text"],height=180,key=f"p{selected}{page['page_number']}")
            if st.button("Delete selected document",key="delete_doc"):
                delete_document(selected); st.rerun()
    else: st.info("No documents uploaded yet.")
with tabs[2]:
    st.subheader("Search extracted evidence")
    q=st.text_input("Search words or phrase")
    if st.button("Search evidence",disabled=len(q.strip())<3):
        hits=search_evidence(q)
        st.write(f"{len(hits)} matching page(s)")
        for h in hits:
            with st.expander(f"{h['filename']} · page {h['page']} · score {h['score']}"):
                st.write(h["text"])
                st.caption(f"Document ID: {h['document_id']}")
with tabs[3]:
    st.subheader("Agreement-configurable covenant calculation")
    metric=st.selectbox("Metric",["debt_to_ebitda","interest_coverage","current_ratio","dscr"])
    threshold=Decimal(str(st.number_input("Contractual threshold",value=3.0,min_value=0.0)))
    operator=st.selectbox("Rule",["max","min"],format_func=lambda x:"Actual must be at most threshold" if x=="max" else "Actual must be at least threshold")
    kw={"covenant_id":st.text_input("Covenant ID","COV-001"),"metric":metric,"threshold":threshold,"operator":operator}
    if metric=="debt_to_ebitda":
        kw.update(debt=Decimal(str(st.number_input("Total debt",value=100.0))),cash=Decimal(str(st.number_input("Cash nettable under agreement",value=0.0))),ebitda=Decimal(str(st.number_input("Agreement-defined EBITDA",value=40.0))),addbacks=Decimal(str(st.number_input("Eligible add-backs",value=0.0))),addback_cap=Decimal(str(st.number_input("Contractual add-back cap",value=0.0))))
    elif metric=="interest_coverage":
        kw.update(ebitda=Decimal(str(st.number_input("Agreement-defined EBITDA / numerator",value=40.0))),interest=Decimal(str(st.number_input("Agreement-defined interest expense",value=8.0))))
    elif metric=="current_ratio":
        kw.update(current_assets=Decimal(str(st.number_input("Eligible current assets",value=60.0))),current_liabilities=Decimal(str(st.number_input("Eligible current liabilities",value=30.0))))
    else:
        kw.update(ebitda=Decimal(str(st.number_input("Cash flow available for debt service (CFADS)",value=40.0))),debt_service=Decimal(str(st.number_input("Debt service",value=20.0))))
    st.caption("Enter values according to the executed agreement's definitions. The calculator does not decide which accounting adjustments are legally permitted.")
    if st.button("Calculate covenant"):
        result=calculate(CovenantRule(**kw))
        st.json(result.model_dump(mode="json"))
with tabs[4]:
    st.subheader("Compare clause text")
    old=st.text_area("Original clause",height=180)
    new=st.text_area("Amended clause",height=180)
    if st.button("Compare clauses",disabled=not(old.strip() and new.strip())):
        result=compare_clauses(old,new)
        st.metric("Text similarity",f"{result['similarity']:.1%}")
        st.write("Text changed:",result["changed"])
        st.json(result["changes"])
        st.warning(result["warning"])
with tabs[5]:
    st.subheader("Waiver / exception date checker")
    title=st.text_input("Waiver title","Illustrative waiver")
    start=st.date_input("Effective from",date.today())
    expiry=st.date_input("Expires on",date.today())
    asof=st.date_input("Check status as of",date.today(),key="waiver_asof")
    if st.button("Check waiver status"):
        st.success(waiver_status(start,expiry,asof))
    st.caption("This is a date-status utility only. It does not extract or interpret waiver language.")
