"""Single investigator. The harness owns provenance, the model owns intent."""

from .pdf_tools import norm


def bibliography(passage, ref):
    text = norm(ref.get("text", ""))
    return str(passage["page"]) == str(ref.get("page")) and len(text) >= 24 and text in norm(passage["text"])
