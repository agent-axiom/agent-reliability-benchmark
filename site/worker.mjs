// Public, write-only endpoints. Read the two tables only through authenticated D1.
const events = new Set(['visit','comparison','demo_view','demo_play','demo_check',
  'demo_both','offer_view','form_start','download','trace','compare_click']);
const fields = {
  workflow: ['refund','order','record','other'],
  failure: ['restart','duplicate','concurrent','unsure'],
  intent: ['sample','invoice','updates'],
  timeline: ['month','quarter','later']
};
const tags = {
  lang: ['en','ru'],
  source: ['direct','github','hf','hf_blog','hf_dataset','habr','linkedin','telegram','hn','anvil','google','other','unknown'],
  campaign: ['none','arb021','recovery','chaos','other'],
  content: ['none','n120','cost','restart','demo','request','trace','other']
};
const valid = (obj, allowed) => Object.entries(allowed).every(([k, values]) => values.includes(obj[k]));
const answer = status => new Response(null, { status, headers: {'Cache-Control':'no-store'} });

async function readSmall(request) {
  if (!request.body || Number(request.headers.get('content-length')) > 2048) return null;
  const reader = request.body.getReader();
  const decoder = new TextDecoder('utf-8', { fatal: true });
  let length = 0, text = '';
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    length += value.length;
    if (length > 2048) { await reader.cancel(); return null; }
    text += decoder.decode(value, { stream: true });
  }
  return JSON.parse(text + decoder.decode());
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!url.pathname.startsWith('/api/')) return env.ASSETS.fetch(request);
    const lead = url.pathname === '/api/request';
    if (!lead && url.pathname !== '/api/event') return answer(404);
    if (request.method !== 'POST') return answer(405);
    if (url.search || request.headers.get('origin') !== url.origin) return answer(403);
    if (request.headers.get('content-type')?.split(';')[0].trim() !== 'application/json') return answer(415);
    try {
      const limiter = lead ? env.FORM_LIMIT : env.STATS_LIMIT;
      const key = request.headers.get('CF-Connecting-IP') || 'local';
      if (!(await limiter.limit({ key })).success) return answer(429);
      const data = await readSmall(request).catch(() => null);
      if (!data || !valid(data,tags)) return answer(400);
      const { lang, source, campaign, content } = data;
      const chaos = campaign === 'chaos';
      if (!lead) {
        if (Object.keys(data).length !== 5 || !events.has(data.event)) return answer(400);
        if (request.headers.get('DNT') !== '1' && request.headers.get('Sec-GPC') !== '1') {
          await env.DB.prepare(`INSERT INTO daily (day,event,lang,source,campaign,content)
            VALUES(date('now'),?,?,?,?,?) ON CONFLICT DO UPDATE SET hits=hits+1`)
            .bind(data.event,lang,source,campaign,content).run();
        }
        return answer(204);
      }
      if (chaos && (data.intent !== 'updates' || data.content !== 'request' || data.workflow !== 'other' || data.failure !== 'unsure')) return answer(400);
      if (!valid(data, fields) || data.consent !== true || data.website !== '' ||
          typeof data.id !== 'string' || !/^[a-f0-9-]{36}$/.test(data.id) ||
          typeof data.email !== 'string' || data.email.length > 254 ||
          !/^[a-z0-9][a-z0-9._+%-]{0,63}@[a-z0-9-]+(?:\.[a-z0-9-]+)+$/i.test(data.email)) return answer(400);
      // The submission ID keeps a retry after an interrupted response idempotent.
      await env.DB.prepare(`INSERT INTO requests
        (id,email,workflow,failure,intent,timeline,offer,lang,source,campaign,content)
        VALUES (?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING`)
        .bind(data.id,data.email,data.workflow,data.failure,data.intent,data.timeline,
          chaos ? 'Chaos Lab Pro / USD 79 indicative' : lang === 'en' ? 'USD 290' : 'RUB 24900',lang,source,campaign,content).run();
      return answer(204);
    } catch {
      return answer(503);
    }
  },
  async scheduled(_event, env) {
    await env.DB.batch([
      env.DB.prepare("DELETE FROM requests WHERE created_utc < datetime('now','-90 days')"),
      env.DB.prepare("DELETE FROM daily WHERE day < date('now','-90 days')")
    ]);
  }
};
