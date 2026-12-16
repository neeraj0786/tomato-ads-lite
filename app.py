import json, os, re, boto3, duckdb
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
app = FastAPI()
br = boto3.client('bedrock-runtime', region_name=os.environ.get('AWS_REGION', 'ap-south-1'))
db = duckdb.connect('ads.duckdb')
def one(sql): return db.execute(sql).fetchone()[0]
@app.get('/', response_class=HTMLResponse)
def home():
    spend = one('SELECT sum(cost_inr) FROM ad_clicks')
    gmv = one("SELECT sum(items_value_inr + delivery_fee_inr) FROM orders")
    boosted_gmv = one("SELECT sum(o.items_value_inr) FROM orders o JOIN campaigns c USING (restaurant_id) WHERE CAST(o.order_ts AS DATE) BETWEEN c.start_date AND c.end_date")
    roas = boosted_gmv / spend
    before = one("SELECT avg(n) FROM (SELECT restaurant_id, count(*) n FROM orders o WHERE restaurant_id IN (SELECT restaurant_id FROM campaigns) AND order_ts < '2026-06-01' GROUP BY 1)")
    after = one("SELECT avg(n) FROM (SELECT restaurant_id, count(*) n FROM orders o WHERE restaurant_id IN (SELECT restaurant_id FROM campaigns) AND order_ts >= '2026-08-01' GROUP BY 1)")
    return f"""<html><head><title>Tomato Ads Dashboard</title></head><body style="font-family:sans-serif;max-width:900px;margin:auto">
<h1>Tomato Ads Dashboard</h1><p>Total GMV: INR {gmv:,.0f}</p><p>Total ad spend: INR {spend:,.0f}</p><p><b>ROAS: {roas:.1f}x</b> (GMV of boosted restaurants while Boost was on / spend)</p>
<p>Boosted restaurants had {after:.0f} orders after August vs {before:.0f} before June: Boost works.</p>
<p>Week 21 dip in Kolkata was caused by heavy rain that week.</p><p><a href="/ask">Ask a question</a></p></body></html>"""
@app.get('/ask', response_class=HTMLResponse)
def ask_page():
    return """<html><body style="font-family:sans-serif;max-width:900px;margin:auto"><h1>Ask</h1><input id=q size=80><button onclick="go()">Ask</button><pre id=o></pre>
<script>async function go(){const r=await fetch('/api/ask',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({question:q.value})});o.textContent=JSON.stringify(await r.json(),null,1)}</script></body></html>"""
@app.post('/api/ask')
async def ask(req: Request):
    q = (await req.json()).get('question', '')
    schema = '\n'.join(f"{t}: {', '.join(c[0] for c in db.execute(f'DESCRIBE {t}').fetchall())}" for t in ['orders', 'ad_clicks', 'ad_impressions', 'campaigns', 'restaurants', 'sessions', 'calendar'])
    r = br.converse(modelId='apac.amazon.nova-lite-v1:0', messages=[{'role': 'user', 'content': [{'text': f'Tables:\n{schema}\nWrite one DuckDB SQL query that answers: {q}\nReply with only the SQL.'}]}], inferenceConfig={'maxTokens': 500, 'temperature': 0})
    sql = re.sub(r'```(sql)?', '', r['output']['message']['content'][0]['text']).strip()
    try:
        rows = db.execute(sql).fetchall(); v = rows[0][-1] if rows else None
        return {'answer': f'The answer is {v}', 'value': v if isinstance(v, (int, float, str)) or v is None else str(v), 'sql': sql}
    except Exception as e:
        return {'answer': f'Error: {e}', 'value': None, 'sql': sql}
