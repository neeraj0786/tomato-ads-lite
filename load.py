import duckdb
db = duckdb.connect('ads.duckdb')
for t in ['orders', 'ad_clicks', 'ad_impressions', 'campaigns', 'restaurants', 'sessions', 'calendar']:
    db.execute(f"CREATE OR REPLACE TABLE {t} AS SELECT * FROM read_csv_auto('data/{t}.csv')")
print('loaded')
