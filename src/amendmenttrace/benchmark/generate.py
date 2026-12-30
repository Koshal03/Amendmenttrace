"""Create 48 deterministic synthetic benchmark tasks. These are not expert-validated gold labels."""
import json
from pathlib import Path
CATEGORIES=["document_understanding","amendment_interpretation","financial_calculation","evidence_retrieval",
"conflicting_information","missing_information","compliance_reasoning","multi_document_reasoning"]
def build_tasks():
    tasks=[]
    for ci,cat in enumerate(CATEGORIES):
        for j in range(6):
            n=ci*6+j+1
            tasks.append({
              "task_id":f"AT-{n:03d}","category":cat,"difficulty":["easy","medium","hard"][j%3],
              "input":{"case_id":f"SYN-{n:03d}","documents":[],"question":f"Synthetic {cat.replace('_',' ')} task {j+1}; populate source documents before evaluation."},
              "gold":{"expected_status":"UNANNOTATED","expected_answer":None,"evidence":[],"review_state":"requires_human_annotation"},
              "scoring":{"automated_fields":["status","operative_version_id","actual"],"human_review_required":True},
              "synthetic":True
            })
    return tasks
def main(out="data/benchmark/tasks_v0.1.json"):
    p=Path(out);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps({"schema_version":"0.1","notice":"48 task shells; not populated or validated ground truth","tasks":build_tasks()},indent=2))
    print(f"Wrote {len(build_tasks())} task shells to {p}")
if __name__=="__main__": main()
