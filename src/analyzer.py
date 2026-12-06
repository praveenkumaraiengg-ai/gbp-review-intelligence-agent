import json, re, os
from typing import Any

CATEGORY_ATTRIBUTES = {
    "restaurant": {
        "Food & Beverage": ["food quality", "taste", "portion size", "food temperature", "menu variety"],
        "Service": ["staff behaviour", "service quality", "waiting time", "hospitality"],
        "Environment": ["ambience", "cleanliness", "seating"],
        "Commercial": ["pricing", "value for money", "billing"]
    },
    "hotel": {
        "Room & Facilities": ["room quality", "cleanliness", "amenities", "comfort"],
        "Service": ["staff behaviour", "hospitality", "check-in experience", "response time"],
        "Commercial": ["pricing", "value for money"]
    },
    "healthcare": {
        "Clinical Care": ["doctor expertise", "treatment quality", "patient care"],
        "Operations": ["waiting time", "appointment management", "billing"],
        "Environment": ["cleanliness", "facilities", "staff behaviour"]
    },
    "retail": {
        "Products": ["product quality", "product availability", "offers"],
        "Service": ["staff assistance", "customer service", "billing speed"],
        "Commercial": ["pricing", "return policy", "value for money"],
        "Environment": ["store cleanliness"]
    },
    "banking": {
        "Service": ["staff behaviour", "customer support", "issue resolution"],
        "Operations": ["transaction speed", "loan processing", "digital banking"],
        "Commercial": ["transparency", "charges"]
    },
    "automobile": {
        "Service": ["service quality", "technician expertise", "staff behaviour"],
        "Operations": ["delivery punctuality", "spare parts availability", "vehicle condition"],
        "Commercial": ["repair cost", "pricing"],
        "Support": ["customer support"]
    }
}

# Small transparent lexicon fallback: runs locally and requires no API credentials.
POSITIVE = {"good","great","excellent","friendly","helpful","quick","fast","clean","delicious","fresh",
            "professional","polite","comfortable","smooth","wonderful","amazing","satisfied","excellent"}
NEGATIVE = {"bad","poor","slow","rude","dirty","expensive","costly","late","broken","unhelpful",
            "terrible","worst","delay","delayed","unprofessional","cold","unhygienic","disappointed",
            "overpriced","problem","issue","complaint"}

def _sentiment(text: str):
    words = re.findall(r"[a-z']+", text.lower())
    pos = neg = 0
    for i, word in enumerate(words):
        if word in POSITIVE or word in NEGATIVE:
            # Handle common local negation so phrases such as "not clean" are not scored positive.
            window = words[max(0, i-3):i]
            negated = any(w in {"not", "never", "no", "isn't", "wasn't", "aren't", "wasnt"} for w in window)
            if word in POSITIVE:
                if negated: neg += 1
                else: pos += 1
            else:
                if negated: pos += 1
                else: neg += 1
    if pos and neg: label = "Mixed"
    elif pos: label = "Positive"
    elif neg: label = "Negative"
    else: label = "Neutral"
    total = pos + neg
    confidence = round(min(0.98, 0.55 + (abs(pos-neg) / max(1, len(words))) * 4 + (0.08 if total else 0)), 2)
    return label, confidence

def _all_attributes(category: str, custom_attributes: list[str]):
    key = category.strip().lower()
    found = {}
    for cat, groups in CATEGORY_ATTRIBUTES.items():
        if cat in key or key in cat:
            found.update(groups)
    if not found:
        found = {"Customer Experience": ["service quality", "staff behaviour", "pricing", "cleanliness"]}
    if custom_attributes:
        found.setdefault("Custom", [])
        found["Custom"].extend(custom_attributes)
    return found

def analyze_review(review: dict[str, Any]) -> dict[str, Any]:
    text = str(review.get("review_text", review.get("Review Text", ""))).strip()
    if not text:
        raise ValueError("Review text is required")
    category = str(review.get("business_category", review.get("Business Category", "General")))
    attributes = _all_attributes(category, review.get("custom_attributes", []))
    low = text.lower()
    extracted = []
    # Match attribute phrase or a small synonym set. Evidence is returned verbatim from the review.
    synonyms = {
        "staff behaviour": ["staff","team","employee","waiter","receptionist"],
        "service quality": ["service","served"],
        "waiting time": ["waited","waiting time","wait time","queue","delay","long wait"],
        "cleanliness": ["clean","dirty","hygiene","hygienic"],
        "pricing": ["price","pricing","expensive","costly","cheap","overpriced","value"],
        "food quality": ["food","meal","dish","quality"],
        "taste": ["taste","tasty","delicious","flavour","flavor"],
        "ambience": ["ambience","atmosphere","environment"],
        "doctor expertise": ["doctor","physician"],
        "treatment quality": ["treatment","diagnosis"],
        "facilities": ["facility","facilities","equipment"],
        "billing": ["bill","billing","charge"],
        "product quality": ["product","quality"],
        "product availability": ["available","availability","stock"],
        "customer support": ["support","helpdesk"],
        "transaction speed": ["transaction","transfer"],
        "loan processing": ["loan"],
        "digital banking": ["app","online banking","digital"],
        "repair cost": ["repair","cost"],
        "vehicle condition": ["vehicle","car"]
    }
    for group, names in attributes.items():
        for attr in names:
            terms = synonyms.get(attr, [attr])
            if any(term in low for term in terms):
                # Sentence-level evidence, preserving punctuation and context.
                sentences = re.split(r"(?<=[.!?])\s+|\s*,?\s+but\s+|\s+although\s+", text, flags=re.IGNORECASE)
                evidence = [s.strip(" ,") for s in sentences if any(t in s.lower() for t in terms)]
                ev = " ".join(evidence) or text
                sentiment, conf = _sentiment(ev)
                extracted.append({
                    "attribute": attr.title(),
                    "attribute_category": group,
                    "parent_attribute": group,
                    "sentiment": sentiment,
                    "sentiment_confidence": conf,
                    "customer_feedback": ev,
                    "evidence": ev,
                    "attribute_importance": "High" if sentiment in ("Negative","Mixed") else "Normal",
                    "recommended_improvement_area": f"Review {attr}" if sentiment in ("Negative","Mixed") else ""
                })
    overall, overall_conf = _sentiment(text)
    positive = [x["attribute"] for x in extracted if x["sentiment"] == "Positive"]
    negative = [x["attribute"] for x in extracted if x["sentiment"] in ("Negative","Mixed")]
    return {
        "review_id": str(review.get("review_id", review.get("Review ID", "UNASSIGNED"))),
        "business_name": str(review.get("business_name", review.get("Business Name", ""))),
        "business_category": category,
        "overall_sentiment": overall,
        "overall_sentiment_score": overall_conf,
        "customer_experience": text,
        "key_topics": ", ".join(x["attribute"] for x in extracted),
        "positive_aspects": ", ".join(positive),
        "negative_aspects": ", ".join(negative),
        "customer_intent": "Share appreciation" if overall == "Positive" else ("Raise a concern" if overall == "Negative" else "Share experience"),
        "complaint_category": ", ".join(negative),
        "ai_analysis": f"Local analysis identified {len(extracted)} mentioned attribute(s). Unmentioned attributes are not assigned a sentiment.",
        "attributes": extracted
    }

def analyze_with_ollama(review: dict[str, Any]):
    """Optional richer local model. Falls back to deterministic local analysis if unavailable."""
    if os.getenv("USE_OLLAMA", "false").lower() != "true":
        return analyze_review(review)
    try:
        import requests
        prompt = {
            "role": "You are a customer review intelligence engine. Return JSON only. Identify only attributes supported by review evidence. Sentiments: Positive, Negative, Neutral, Mixed.",
            "input": review,
            "schema": {"overall_sentiment":"", "overall_confidence":0.0, "customer_experience_summary":"",
                       "customer_intent":"","complaint_categories":[],"attributes":[
                           {"attribute":"","parent_attribute":"","attribute_category":"","sentiment":"",
                            "confidence":0.0,"customer_feedback":"","evidence":"","recommended_improvement_area":""}]}
        }
        r = requests.post(os.getenv("OLLAMA_BASE_URL","http://localhost:11434") + "/api/generate",
                          json={"model":os.getenv("OLLAMA_MODEL","llama3.1"),"prompt":json.dumps(prompt),"stream":False,
                                "format":"json"}, timeout=120)
        r.raise_for_status()
        data = json.loads(r.json()["response"])
        # Keep stable export schema while accepting local model output.
        base = analyze_review(review)
        base["overall_sentiment"] = data.get("overall_sentiment", base["overall_sentiment"])
        base["overall_sentiment_score"] = data.get("overall_confidence", base["overall_sentiment_score"])
        base["attributes"] = data.get("attributes", base["attributes"])
        base["ai_analysis"] = data.get("customer_experience_summary", base["ai_analysis"])
        return base
    except Exception:
        return analyze_review(review)
