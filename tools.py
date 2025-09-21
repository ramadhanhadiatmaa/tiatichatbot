# tools.py
import json
from langchain.tools import tool
from illegal_index import ILLEGAL_INDEX

@tool("check_entity_status", return_direct=False)
def check_entity_status(query: str) -> str:
    """
    Cek status suatu entitas dari daftar OJK/SWI 'illegals'.
    Query bisa berupa nama aplikasi/perusahaan, domain web, email, atau nomor telepon.

    Return: JSON string, contoh:
    {
      "query": "...",
      "matches": [
        {
          "name": "...",
          "entity_type": "...",
          "activity_type": ["..."],
          "status": "ILEGAL",
          "input_date": "...",
          "description": "...",
          "score": 93,
          "matched_key": "...",
          "evidence": { "alias": [...], "web": [...], "email": [...], "phone": [...] }
        }
      ]
    }
    """
    try:
        ILLEGAL_INDEX.load_if_needed(force=False)
        hits = ILLEGAL_INDEX.search(query, limit=5, score_cutoff=80)
        matches = []
        for e, score, mkey in hits:
            matches.append({
                "name": e.name,
                "entity_type": e.entity_type,
                "activity_type": e.activity_type,
                "status": "ILEGAL",
                "input_date": e.input_date,
                "description": e.description,
                "score": score,
                "matched_key": mkey,
                "evidence": {
                    "alias": e.alias,
                    "web": e.web,
                    "email": e.email,
                    "phone": e.phone,
                }
            })
        return json.dumps({"query": query, "matches": matches}, ensure_ascii=False)
    except Exception as exc:
        return json.dumps({"query": query, "error": str(exc)}, ensure_ascii=False)
