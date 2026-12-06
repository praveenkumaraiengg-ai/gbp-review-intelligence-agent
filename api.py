from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
import pandas as pd, io
from src.analyzer import analyze_with_ollama
from src.storage import save, history
from src.exports import to_excel

app=FastAPI(title="GBP Review Intelligence Agent", version="1.0.0")
class Review(BaseModel):
    review_id: str="UNASSIGNED"
    business_name: str=""
    business_category: str="General"
    review_text: str
    custom_attributes: list[str]=[]

@app.get("/health")
def health(): return {"status":"ok","agent":"review-intelligence"}
@app.post("/analyze")
def analyze(payload: Review):
    try:
        data=payload.model_dump()
        result=analyze_with_ollama(data); save(data,result)
        return result
    except Exception as e: raise HTTPException(400,str(e))
@app.get("/history")
def get_history():
    return [{"review_id":r[0],"business_name":r[1],"category":r[2],"sentiment":r[3],"processed_at":r[4]} for r in history()]
@app.post("/analyze-excel")
async def analyze_excel(file: UploadFile=File(...)):
    if not file.filename.lower().endswith((".xlsx",".xls")): raise HTTPException(400,"Upload an .xlsx or .xls file")
    df=pd.read_excel(io.BytesIO(await file.read()))
    if "Review Text" not in df.columns and "review_text" not in df.columns: raise HTTPException(400,"Excel must contain a 'Review Text' column")
    results=[]
    for _,row in df.fillna("").iterrows():
        data=row.to_dict()
        normalized={"review_id":data.get("Review ID","UNASSIGNED"),"business_name":data.get("Business Name",""),
          "business_category":data.get("Business Category","General"),"review_text":data.get("Review Text",data.get("review_text",""))}
        try:
            r=analyze_with_ollama(normalized); save(normalized,r); results.append(r)
        except Exception as e:
            results.append({"review_id":normalized["review_id"],"business_name":normalized["business_name"],
              "business_category":normalized["business_category"],"overall_sentiment":"Failed","ai_analysis":str(e),"attributes":[]})
    return StreamingResponse(io.BytesIO(to_excel(results)),media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      headers={"Content-Disposition":"attachment; filename=review_intelligence_report.xlsx"})
