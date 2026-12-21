import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { test } from 'node:test';
import worker from './worker.mjs';

const sql = new DatabaseSync(':memory:');
sql.exec(readFileSync(new URL('schema.sql',import.meta.url),'utf8'));
const DB = {
  prepare: query => ({
    bind: (...values) => ({ run:()=>sql.prepare(query).run(...values) }),
    run: () => sql.prepare(query).run()
  }),
  batch: entries => entries.map(q=>q.run())
};
const limit = async () => ({success:true});
const env = {DB,FORM_LIMIT:{limit},STATS_LIMIT:{limit}};
const tags = {source:'hf_blog',campaign:'arb021',content:'demo',lang:'en'};
const form = {...tags,id:crypto.randomUUID(),email:'example@example.org',workflow:'order',
  failure:'duplicate',intent:'sample',timeline:'quarter',website:'',consent:true};
const base = 'https://reliability.kosarevsky.dev';
const send = async (data, path='request', headers={}, ctx=env) =>
  (await worker.fetch(new Request(base+'/api/'+path,{method:'POST',
    headers:{origin:base,'content-type':'application/json',...headers},
    body:JSON.stringify(data)}),ctx)).status;
test('no public read or cross-site form posts',async()=>{
  for(const path of ['request','event','requests','admin','stats']) {
    const res = await worker.fetch(new Request(base+'/api/'+path),env);
    assert.ok([404,405].includes(res.status));
    assert.equal(await res.text(),'');
  }
  assert.equal(await send(form,'request',{origin:'https://example.org'}),403);
  assert.equal(await send(form,'request',{'content-type':'text/plain'}),415);
  assert.equal(await send(form,'request',{}, {...env,FORM_LIMIT:{limit:async()=>({success:false})}}),429);
});
test('invalid input cannot produce a request or pass through arbitrary UTM tags',async()=>{
  for(const patch of [{email:'oops'},{consent:false},{website:'filled'},{intent:'no'},{source:form.email},{website:'x'.repeat(3000)}])
    assert.equal(await send({...form,...patch}),400);
  assert.equal(sql.prepare('select count(*) n from requests').get().n,0);
});
test('repeat delivery counted once, correct offer, no email in aggregate',async()=>{
  assert.equal(await send(form),204);
  assert.equal(await send(form),204);
  assert.equal(await send({...form,lang:'ru',intent:'invoice',id:crypto.randomUUID()}),204);
  assert.deepEqual(sql.prepare('select offer from requests order by offer').all().map(r=>r.offer),['RUB 24900','USD 290']);
  const event={...tags,event:'visit'};
  assert.equal(await send({...event,email:form.email},'event'),400);
  assert.equal(await send(event,'event',{'DNT':'1'}),204);
  assert.equal(await send(event,'event',{'Sec-GPC':'1'}),204);
  for(let i=0;i<2;i++)assert.equal(await send(event,'event'),204);
  assert.equal(sql.prepare('select hits from daily').get().hits,2);
  assert.equal(sql.prepare("select hits from funnel where event='request_sample'").get().hits,1);
  assert.ok(!JSON.stringify(sql.prepare('select * from funnel').all()).includes(form.email));
});
test('cleanup preserves recent requests',async()=>{
  sql.exec("update requests set created_utc=datetime('now','-91 days') where lang='en'; update daily set day='2020-01-01'");
  await worker.scheduled({},env);
  assert.equal(sql.prepare('select count(*) n from requests').get().n,1);
  assert.equal(sql.prepare('select count(*) n from daily').get().n,0);
});

test('Chaos Lab interest is private, distinct and idempotent', async () => {
  const request={...form,id:crypto.randomUUID(),workflow:'other',intent:'updates',
    campaign:'chaos',content:'request',failure:'unsure',timeline:'later'};
  assert.equal(await send({...request,consent:false}),400);
  assert.equal(await send({...request,intent:'invoice'}),400);
  assert.equal(await send(request),204);
  assert.equal(await send(request),204);
  const row=sql.prepare("select count(*) as n,offer from requests where campaign='chaos'").get();
  assert.equal(row.n,1);
  assert.equal(row.offer,'Chaos Lab Pro / USD 79 indicative');
  assert.ok(!JSON.stringify(sql.prepare("select * from funnel where campaign='chaos'").all()).includes(form.email));
});
