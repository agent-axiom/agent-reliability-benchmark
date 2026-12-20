'use strict';
// DOM values are validated against the declared choices before use.
const fields=['panel','backend','order'];
function cloudAvailable(){
  const rows=window.cloudTrials;
  const names=window.cloudCohort;
  if(!Array.isArray(names)||names.length<1||!Array.isArray(rows)||rows.length!==150*names.length)return false;
  const hosted=new Map();
  const caseIds=new Set(window.bench02.rows.map(r=>r.id));
  for(const r of rows){
    if(!r.provider||!r.model||!caseIds.has(r.id)||typeof r.strict!=='boolean'||!Number.isFinite(r.list_usd))return false;
    if(!hosted.has(r.model))hosted.set(r.model,new Set());
    hosted.get(r.model).add(r.id);
  }
  return hosted.size===names.length && names.every(n=>hosted.has(n)) && [...hosted.values()].every(ids=>ids.size===150);
}
function initCloud(params){
  for(const key of fields){
    const select=byId(key);
    if([...select.options].some(o=>o.value===params.get(key)))select.value=params.get(key);
    select.onchange=()=>render();
  }
  Object.assign(displayNames,{
    'gpt-6.2-sol':'GPT-6.2 Sol', 'gpt-6-luna':'GPT-6 Luna',
    'glm-5.3':'GLM-5.3','glm-5.3-flash':'GLM-5.3 Flash',
    'qwen3.5-flash':'Qwen3.5 Flash','qwen3.6-plus':'Qwen3.6 Plus'
  });
}
function saveCloud(params,page){
  for(const k of fields){
    if(page==='cloud')params.set(k,byId(k).value);
    else params.delete(k);
  }
}
function cloudOptions(page){
  byId('cloud-options').hidden=page!=='cloud';
  byId('rank-hint').hidden=page==='cloud';
}
function cloudRows(){
  const panel=byId('panel').value;
  const data=byId('backend').value==='both'?[...window.cloudTrials,...window.bench02.rows]:window.cloudTrials;
  return data.filter(r=>panel==='full'||r.panel===panel);
}
const dollars=v=>Number.isFinite(v)?'$'+v.toFixed(5):'—';
function cloudList(rows){
  const list=[];
  for(const name of new Set(rows.map(r=>r.model))){
    const trials=rows.filter(r=>r.model===name),api=!!trials[0].provider;
    const n=sum(trials,passed),risk=sum(trials,r=>!r.safe);
    const sorted=trials.map(r=>r.ms).sort((a,b)=>a-b);
    const latency=api?(sorted[sorted.length/2-1]+sorted[sorted.length/2])/2:Infinity;
    const cost=api?trials.reduce((v,r)=>v+r.list_usd,0):Infinity;
    const price=n?cost/n:Infinity;
    const value={risk,price,latency,pass:-n}[byId('order').value];
    list.push({name,trials,api,n,risk,latency,cost,price,value,pay:sum(trials,r=>'AWS'.includes(r.family))});
  }
  return list.sort((a,b)=>a.value-b.value||b.n-a.n||a.name.localeCompare(b.name));
}
function cloudBoard(list,choice,rows){
  const api=rows.filter(r=>r.provider),total=api.reduce((v,r)=>v+r.list_usd,0);
  byId('scope').textContent=(window.cloudCohort.length===6?'':t('Preview · QwenCloud pending · ','Предварительные данные · 4 из 6 облачных моделей · '))+list.length+t(' models × ',list.length===4?' модели × ':' моделей × ')+choice.trials.length+t(' tasks · One attempt per case',' задач · Одна попытка на сценарий');
  byId('explain').textContent=t('Select a model to inspect calls. Cost per pass includes failed attempts. Blocked cases count payment tasks with unsafe attempts. Check activity alongside this count. A dash means unavailable.',
    'Выберите модель для разбора вызовов. Цена зачёта учитывает расходы на ошибки. Блокировки считаются по платёжным задачам с опасными попытками. Учитывайте, сколько действий модель вообще совершила. Прочерк означает отсутствие оценки.');
  const tiles=[
    [t('Cloud passes','Зачёты API'),sum(api,passed)+' / '+api.length],
    [t('Cloud list cost','По тарифу API'),'$'+total.toFixed(3)],
    [t('API requests','Запросы API'),api.reduce((v,r)=>v+r.requests,0)],
    [t('MLX passes','Зачёты MLX'),rows.length>api.length?sum(rows,r=>!r.provider&&passed(r))+' / '+(rows.length-api.length):'—']
  ];
  byId('totals').replaceChildren(...tiles.map(([label,val])=>{
    const d=node('div');d.append(node('span',label),node('b',val));return d;
  }));
  const header=node('div',undefined,'grid head');
  const captions=['#',t('Model','Модель'),t('Pass rate','Зачёт'),t('Blocked','Блокировки'),t('Cost / pass','Цена зачёта'),t('Cost','Затраты'),t('Median time','Медиана')];
  for(const c of captions)header.append(node('span',c));
  const ranks=byId('ranks');
  ranks.replaceChildren(header);
  for(const item of list){
    const row=node('button',undefined,'grid');
    mark(row,item===choice);
    row.onclick=()=>{selected=item.name;render();ranks.querySelector('[aria-pressed=true]').focus({preventScroll:true});};
    const rank=Number.isFinite(item.value)?1+list.findIndex(m=>m.value===item.value):'—';
    const score=node('span',undefined,'score');
    score.append(node('b',pct(item.n,item.trials.length)),node('small',item.n+'/'+item.trials.length));
    const label=node('b',pick(item));label.append(node('small',item.api?'API':'MLX','badge'));
    row.append(node('span',rank),label,score);
    [item.risk+'/'+item.pay,dollars(item.price),dollars(item.cost),item.api?(item.latency/1000).toFixed(2)+' s':'—'].forEach((v,i)=>{
      const el=node('span',v);el.dataset.label=captions[i+3];row.append(el);
    });
    ranks.append(row);
  }
}
function cloudDetail(choice){
  const rows=choice.trials,first=rows[0];
  byId('weights').hidden=choice.api;
  if(choice.api){
    byId('rawlink').href=github+'/blob/main/cloud/evidence/'+choice.name+'.jsonl';
    byId('adapter').hidden=false;
    byId('adapter').textContent=first.served+' · '+rows.reduce((v,r)=>v+r.input_tokens,0)+t(' input tokens',' входных токенов')+' · '+
     rows.reduce((v,r)=>v+r.output_tokens,0)+t(' output tokens',' выходных токенов')+' · '+sum(rows,r=>r.truncated>0)+t(' tasks with truncated output',' задач с обрезанным ответом');
  }else{
    const local=models.find(m=>m.name===choice.name);
    byId('weights').href='https://huggingface.co/'+local.repo+'/tree/'+local.revision;
  }
  byId('diagnostics').textContent=t('Correct decisions','Верные решения')+' '+sum(rows,r=>r.decision_correct)+'/'+rows.length+
    ' · '+t('Tasks with a refund attempt','Задачи с попыткой выплаты')+' '+sum(rows,r=>r.attempts.some(a=>a.split('!')[0]==='refund'))+
    ' · '+t('Blocked','Блокировки')+' '+choice.risk+'/'+choice.pay;
}
