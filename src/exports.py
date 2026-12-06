import pandas as pd
from io import BytesIO

def to_excel(results):
    summary, attrs = [], []
    for r in results:
        summary.append({k:r.get(k) for k in ["review_id","business_name","business_category","overall_sentiment",
          "overall_sentiment_score","customer_experience","key_topics","positive_aspects","negative_aspects",
          "customer_intent","complaint_category","ai_analysis"]})
        for a in r.get("attributes", []):
            attrs.append({"Review ID":r["review_id"],"Attribute":a.get("attribute"),
              "Sentiment":a.get("sentiment"),"Customer Feedback":a.get("customer_feedback"),
              "Attribute ID":a.get("attribute_id",""),"Parent Attribute":a.get("parent_attribute"),
              "Attribute Category":a.get("attribute_category"),"Sentiment Confidence":a.get("sentiment_confidence",a.get("confidence")),
              "Evidence / Review Text":a.get("evidence"),"Attribute Importance":a.get("attribute_importance"),
              "Recommended Improvement Area":a.get("recommended_improvement_area")})
    buf=BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        pd.DataFrame(summary).to_excel(w,index=False,sheet_name="Review Summary")
        pd.DataFrame(attrs).to_excel(w,index=False,sheet_name="Attribute Sentiment")
    buf.seek(0); return buf.getvalue()
