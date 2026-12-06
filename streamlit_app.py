import streamlit as st, pandas as pd, requests, io, os
from src.analyzer import analyze_with_ollama
from src.exports import to_excel
from src.storage import save

st.set_page_config(page_title="GBP Review Intelligence",page_icon="🔎",layout="wide")
st.title("🔎 GBP Review Sentiment & Attribute Intelligence")
st.caption("Assignment 3 • Analyze customer feedback at review and attribute level. Works locally without an API key.")
api=os.getenv("API_URL","http://localhost:8000")
tab1,tab2,tab3=st.tabs(["Single Review","Bulk Excel","About"])
with tab1:
    c1,c2=st.columns(2)
    with c1:
        rid=st.text_input("Review ID","R-1001")
        business=st.text_input("Business name","The Green Fork")
        category=st.selectbox("Business category",["Restaurant","Hotel","Healthcare","Retail","Banking","Automobile","General"])
        custom=st.text_input("Custom attributes (comma separated)")
    with c2:
        review=st.text_area("Customer review", "The staff were very friendly and helpful. The service was quick, but the waiting area was not clean. Prices are also slightly expensive.",height=170)
    if st.button("Analyze review",type="primary"):
        payload={"review_id":rid,"business_name":business,"business_category":category,"review_text":review,
                 "custom_attributes":[x.strip() for x in custom.split(",") if x.strip()]}
        try:
            result=analyze_with_ollama(payload); save(payload,result)
            st.session_state["last_result"]=result
        except Exception as e: st.error(str(e))
    if st.session_state.get("last_result"):
        r=st.session_state["last_result"]
        st.subheader("Review-level intelligence")
        m1,m2,m3=st.columns(3); m1.metric("Overall sentiment",r["overall_sentiment"]); m2.metric("Confidence",r["overall_sentiment_score"]); m3.metric("Attributes found",len(r["attributes"]))
        st.write(r["ai_analysis"])
        if r["attributes"]: st.dataframe(pd.DataFrame(r["attributes"]),use_container_width=True)
        else: st.info("No configured attributes were explicitly identified in this review.")
with tab2:
    st.write("Upload an Excel workbook with columns: **Review Text** (required), Review ID, Business Name, Business Category (optional).")
    f=st.file_uploader("Upload review workbook",type=["xlsx","xls"])
    if f and st.button("Process workbook",type="primary"):
        df=pd.read_excel(f); results=[]; bar=st.progress(0)
        for i,(_,row) in enumerate(df.fillna("").iterrows()):
            d={"review_id":row.get("Review ID","UNASSIGNED"),"business_name":row.get("Business Name",""),
               "business_category":row.get("Business Category","General"),"review_text":row.get("Review Text",row.get("review_text",""))}
            try: res=analyze_with_ollama(d); save(d,res); results.append(res)
            except Exception as e: st.warning(f"Row {i+2}: {e}")
            bar.progress((i+1)/max(1,len(df)))
        st.success(f"Processed {len(results)} review(s)")
        st.download_button("Download two-sheet Excel report",to_excel(results),"review_intelligence_report.xlsx",
          "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
with tab3:
    st.markdown("""**Capabilities**\n- Review-level sentiment and customer intent.\n- Category-aware attribute identification and evidence extraction.\n- Positive, Negative, Neutral and Mixed attribute sentiment.\n- Confidence indicators and recommended improvement areas.\n- Persistent SQLite history and two-sheet Excel export.\n\n**Model note:** The default engine is a transparent local lexical baseline, not a calibrated LLM. Enable optional Ollama in `.env` for local LLM analysis without a hosted API key.""")
