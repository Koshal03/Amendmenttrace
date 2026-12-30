from difflib import SequenceMatcher
import re

def normalize(text):
    return re.sub(r"\s+", " ", text or "").strip()

def compare_clauses(old_text, new_text):
    """Token-level deterministic text diff; not a legal determination of amendment effect."""
    old=normalize(old_text); new=normalize(new_text)
    old_tokens=re.findall(r"\d+(?:\.\d+)+|\w+|[^\w\s]", old)
    new_tokens=re.findall(r"\d+(?:\.\d+)+|\w+|[^\w\s]", new)
    matcher=SequenceMatcher(a=old_tokens,b=new_tokens)
    changes=[]
    for tag,i1,i2,j1,j2 in matcher.get_opcodes():
        if tag!="equal":
            changes.append({"operation":tag,"old_text":" ".join(old_tokens[i1:i2]),"new_text":" ".join(new_tokens[j1:j2])})
    return {"similarity":round(matcher.ratio(),4),"changed":old!=new,"changes":changes,
            "warning":"Textual differences only. Confirm operative effect and defined-term interactions with a qualified reviewer."}
