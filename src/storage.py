import sqlite3, os, json
from pathlib import Path
from datetime import datetime, timezone

DB = os.getenv("DATABASE_PATH", "data/reviews.db")
def connect():
    Path(DB).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS review_analysis (
        id INTEGER PRIMARY KEY AUTOINCREMENT, review_id TEXT, business_name TEXT,
        business_category TEXT, review_text TEXT, overall_sentiment TEXT,
        result_json TEXT, processed_at TEXT)""")
    c.commit()
    return c

def save(review, result):
    c = connect()
    c.execute("INSERT INTO review_analysis(review_id,business_name,business_category,review_text,overall_sentiment,result_json,processed_at) VALUES(?,?,?,?,?,?,?)",
              (result["review_id"], result["business_name"], result["business_category"],
               review.get("review_text", review.get("Review Text","")), result["overall_sentiment"],
               json.dumps(result), datetime.now(timezone.utc).isoformat()))
    c.commit(); c.close()

def history():
    c=connect()
    rows=c.execute("SELECT review_id,business_name,business_category,overall_sentiment,processed_at FROM review_analysis ORDER BY id DESC").fetchall()
    c.close()
    return rows
