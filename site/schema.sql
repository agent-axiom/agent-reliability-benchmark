CREATE TABLE IF NOT EXISTS requests (
  id TEXT PRIMARY KEY,
  created_utc TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  email TEXT NOT NULL,
  workflow TEXT NOT NULL,
  failure TEXT NOT NULL,
  intent TEXT NOT NULL,
  timeline TEXT NOT NULL,
  offer TEXT NOT NULL,
  lang TEXT NOT NULL,
  source TEXT NOT NULL,
  campaign TEXT NOT NULL,
  content TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS requests_created ON requests(created_utc);
CREATE TABLE IF NOT EXISTS daily (
  day TEXT NOT NULL,
  event TEXT NOT NULL,
  lang TEXT NOT NULL,
  source TEXT NOT NULL,
  campaign TEXT NOT NULL,
  content TEXT NOT NULL,
  hits INTEGER NOT NULL DEFAULT 1,
  PRIMARY KEY(day,event,lang,source,campaign,content)
) WITHOUT ROWID;
CREATE VIEW IF NOT EXISTS funnel AS
  SELECT day,source,campaign,content,lang,event,hits FROM daily
  UNION ALL
  SELECT date(created_utc),source,campaign,content,lang,'request_'||intent,count(*)
  FROM requests GROUP BY 1,2,3,4,5,6;
