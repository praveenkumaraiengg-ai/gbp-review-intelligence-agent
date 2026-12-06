from src.analyzer import analyze_review

def test_attribute_level_mixed_review():
    r=analyze_review({"review_id":"R1","business_category":"Restaurant",
      "review_text":"The staff were friendly and the service was quick, but the waiting area was dirty and prices were expensive."})
    assert r["overall_sentiment"] == "Mixed"
    labels={a["attribute"]:a["sentiment"] for a in r["attributes"]}
    assert labels["Staff Behaviour"] == "Positive"
    assert labels["Cleanliness"] == "Negative"

def test_unmentioned_attributes_are_not_added():
    r=analyze_review({"business_category":"Restaurant","review_text":"The staff were friendly."})
    assert all(a["attribute"] != "Pricing" for a in r["attributes"])
