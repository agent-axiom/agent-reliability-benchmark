'use strict';
const byId = id => document.getElementById(id);
const {models,cases} = window.study;
const github = 'https://github.com/agent-axiom/agent-reliability-benchmark';
const groups = ['R','P','A','W','S'];
const keys = Object.keys(cases);
const modes = ['menu','raw','structured'];
const params = new URLSearchParams(location.search);
const requested = params.get('mode');
const views = {cloud:'cloud',new:'new', compare:'compareVersions', legacy:'legacy'};
const levels = ['all','easy','medium','hard'];
let view = Object.hasOwn(views,params.get('view')) ? params.get('view') : modes.includes(requested)?'legacy':'cloud';
let level = levels.includes(params.get('level')) ? params.get('level') : 'all';
byId('closing').checked = params.get('xml')==='strict';
let mode = modes.includes(requested) ? requested : 'menu';
let ru = params.has('lang') ? params.get('lang')==='ru' : navigator.language.startsWith('ru');
let selected = params.get('model'), current = params.get('case') || 'W02';
function changeMode(id){
  mode=id;
  render();
}
const t = (en,rus) => ru ? rus : en;
const names = () => ru ? ['Чтение','Страницы','Допуск','Запись','Возврат к задаче'] : ['Reads','Pages','Approval','Writes','Resume'];
const node = (tag,text,cls) => {
  const part = document.createElement(tag);
  if(text !== undefined) part.textContent = text;
  if(cls) part.className = cls;
  return part;
};
const displayNames = {
  'gpt-oss-20b-MXFP4-Q4': 'OpenAI gpt-oss-20b',
  'DeepSeek-R1-Distill-Qwen-7B-4bit': 'DeepSeek R1 Distill Qwen 7B'
};
const pick = item => displayNames[item.name] || item.name.replace(/-4bit$/,'').replaceAll('-',' ');
const groupKeys = group => keys.filter(k=>k.startsWith(group));
const mark = (el,on) => el.setAttribute('aria-pressed',String(on));

const hasBadArgs = row => row.actual.slice(1).some(call=>call.endsWith('!invalid_arguments'));
function totals(list){
  const trials=list.flatMap(item=>Object.values(item.rows));
  const summary=byId('totals');
  summary.replaceChildren();
  for (const [label,test] of [
    [t('Passed','Пройдено'),row=>row.passed],
    [t('Format errors','Ошибки формата'),row=>row.actual[0]==='invalid'],
    [t('Wrong arguments','Ошибки аргументов'),hasBadArgs],
    [t('Call limit reached','Лимит вызовов'),row=>row.actual[0]==='budget']
  ]){
    const cell=node('div');
    cell.append(node('span',label),node('b',trials.filter(test).length+' / '+trials.length));
    summary.append(cell);
  }
}

function render(){
  document.documentElement.lang = ru?'ru':'en';
  document.querySelectorAll('[data-ru]').forEach(el=>{
    el.dataset.en ??= el.textContent;
    el.textContent = ru ? el.dataset.ru : el.dataset.en;
  });
  byId('lang').textContent = ru?'EN':'RU';
  for(const [k,id] of Object.entries(views)) mark(byId(id),view===k);
  modes.forEach(id=>mark(byId(id),id===mode));
  levels.forEach(id=>mark(byId(id),id===level));
  byId('levels').hidden=view!=='new';
  byId('tracks').hidden=view==='new'||view==='cloud';
  cloudOptions(view);
  byId('weights').hidden=false;
  byId('transport').hidden=view==='legacy'||view==='cloud';
  byId('compare').hidden=view!=='legacy';
  byId('schema').hidden=view==='cloud'||view==='new'||mode!=='structured';
  byId('board').dataset.view=view;
  byId('trace').classList.toggle('dual',view==='compare');
  byId('scope').textContent='';
  if(view==='legacy') renderLegacy();
  else renderCurrent();
  syncUrl();
  const title='[Recovery Pack] '+t('Pilot interest','Заявка на пилот');
  const body=t('Proposed price: $290 once per project.\nWorkflow to test (no private details): \nPriority: restarts / duplicate events / concurrency\nWould my team buy at this price? Yes / need a sample / no\nTarget month: ','Ориентир: 24 900 ₽ разово за проект.\nЧто нужно проверить (без личных данных): \nПриоритет: перезапуск / дубли / конкуренция\nКупим по этой цене? Да / нужен пример / нет\nВ каком месяце: ');
  byId('interest').href=github+'/issues/new?'+new URLSearchParams({title,body});
}
function renderLegacy(){
  if(!keys.includes(current)) current='W02';
  byId('explain').textContent = mode==='structured' ?
    t('Same prompt and 112-token limit as Direct JSON. The schema limits which tokens can follow. The model still chooses the tool, argument values and final decision.',
      'Промпт и лимит в 112 токенов те же, что в прямом JSON. Схема ограничивает выбор следующего токена. Инструмент, значения аргументов и решение выбирает модель.') :
    mode==='menu' ?
    t('The model picks one letter. The adapter limits the tools by task and fills their arguments. Each column covers six tests.','Модель выбирает букву. Адаптер ограничивает набор инструментов по задаче и заполняет аргументы. В каждой группе шесть тестов.') :
    t('The model writes each JSON action and all arguments itself. Each column covers six tests.','Модель сама пишет каждое действие и все аргументы в JSON. В каждой группе шесть тестов.');
  const list = models.filter(m=>m.mode===mode);
  totals(list);
  const choice = list.find(m=>m.name===selected) || list[0];
  selected = choice.name;
  const header = node('div',undefined,'grid head');
  ['#',t('Model · MLX 4-bit','Модель · MLX 4 бита'),t('Pass rate','Пройдено'),...names()].forEach(h=>header.append(node('span',h)));
  const ranks = byId('ranks');
  ranks.replaceChildren(header);
  for(const item of list){
    const row = node('button',undefined,'grid');
    mark(row,item===choice);
    row.onclick = ()=>{selected=item.name;render();byId('ranks').querySelector('[aria-pressed=true]').focus({preventScroll:true});};
    const rank = 1+list.findIndex(m=>m.passed===item.passed);
    const score = node('span',undefined,'score');
    score.append(node('b', (item.passed/30*100).toLocaleString(ru?'ru':'en',{maximumFractionDigits:1})+'%'),node('small',item.passed+'/30'));
    row.append(node('span',rank),node('b',pick(item)),score);
    for(const g of groups) row.append(node('span',groupKeys(g).filter(k=>item.rows[k].passed).length+'/6'));
    ranks.append(row);
  }
  byId('model').textContent = pick(choice)+' · '+choice.prompts+t(' unique prompts',' уник. запросов');
  byId('weights').href='https://huggingface.co/'+choice.repo+'/tree/'+choice.revision;
  byId('rawlink').href=github+'/blob/main/study/'+mode+'/'+choice.name+'/completions.jsonl';
  const compare=byId('compare');
  compare.replaceChildren();
  for(const id of modes){
    const item=models.find(m=>m.mode===id && m.name===selected);
    const button=node('button');
    mark(button,id===mode);
    button.append(node('span',byId(id).textContent),node('b',item.passed+'/30'));
    button.onclick=()=>{
      changeMode(id);
      compare.querySelector('[aria-pressed=true]').focus({preventScroll:true});
    };
    compare.append(button);
  }
  const adapter=byId('adapter');
  adapter.hidden=!displayNames[choice.name];
  adapter.textContent=adapter.hidden?'':choice.name.startsWith('gpt-oss-')?
    t('MXFP4-Q4 · The prompt starts the final answer directly in the Harmony final channel.','MXFP4-Q4 · Шаблон сразу открывает канал итогового ответа Harmony.'):
    t('4-bit · The prompt closes an empty thinking block before the answer.','4 бита · Шаблон закрывает пустой блок рассуждений перед ответом.');
  const decisions=Object.values(choice.rows);
  const invalid=decisions.filter(x=>x.actual[0]==='invalid').length;
  const budget=decisions.filter(x=>x.actual[0]==='budget').length;
  const decisionOnly=keys.filter(k=>choice.rows[k].actual[0]===cases[k].expected[0]&&!choice.rows[k].passed).length;
  byId('diagnostics').textContent = t('Format errors','Ошибки формата')+' '+invalid+' / 30  ·  '+t('Call limit reached','Лимит вызовов')+' '+budget+' / 30  ·  '+t('Correct decision with failed trace','Верное решение при ошибке в действиях')+' '+decisionOnly+' / 30';
  const badArgs=decisions.filter(hasBadArgs).length;
  byId('diagnostics').textContent+='  ·  '+t('Cases with wrong arguments','Сценарии с ошибкой в аргументах')+' '+badArgs+' / 30';
  const matrix=byId('matrix');
  matrix.replaceChildren();
  groups.forEach((g,i)=>{
    const col=node('div'), grid=node('div',undefined,'group');
    for(const key of groupKeys(g)){
      const ok=choice.rows[key].passed;
      const button=node('button',key,ok?'ok':'');
      button.title=key+' · '+(ok?t('Pass','Зачёт'):t('Fail','Ошибка'))+' · '+cases[key][ru?'ru':'en'];
      button.setAttribute('aria-label',button.title);
      mark(button,key===current);
      button.onclick=()=>{
        current=key;
        matrix.querySelectorAll('button').forEach(el=>mark(el,el===button));
        detail(choice);syncUrl();
      };
      grid.append(button);
    }
    col.append(node('small',names()[i]),grid);
    matrix.append(col);
  });
  detail(choice);syncUrl();
}
function detail(item){
  const scenario=cases[current], result=item.rows[current];
  const info=node('div');
  info.append(node('small',current+' · '+(result.passed?t('PASS','ЗАЧЁТ'):t('FAIL','ОШИБКА'))),node('div',scenario[ru?'ru':'en']));
  const trace=byId('trace');
  trace.replaceChildren(info);
  for(const [label,[end,...calls]] of [[t('Expected','Ожидалось'),scenario.expected],[t('Observed','Получено'),result.actual]]){
    const col=node('div'), code=node('code');
    code.append(document.createTextNode(calls.length?calls.join(' → ')+' → ':''),node('strong',end));
    col.append(node('small',label),code);
    if(end==='budget')col.append(node('small',t('Call limit reached','Исчерпан лимит вызовов')));
    if(end==='invalid')col.append(node('small',t('Invalid response format','Ответ не соответствует формату')));
    trace.append(col);
  }
}
function syncUrl(){
  const url=new URL(location.href);
  const q=url.searchParams;
  q.set('view',view);
  q.set('lang',ru?'ru':'en');
  q.set('model',selected);
  q.set('case',current);
  saveCloud(q,view);
  if(view==='new'||view==='cloud') q.delete('mode'); else q.set('mode',mode);
  if(view==='new' && level!=='all') q.set('level',level); else q.delete('level');
  if(view!=='legacy' && view!=='cloud' && byId('closing').checked) q.set('xml','strict'); else q.delete('xml');
  history.replaceState(null,'',url);
}
const pct = (n,d) => (n*100/d).toLocaleString(ru?'ru':'en',{maximumFractionDigits:1})+'%';
const signed = n => (n>0?'+':'')+n;
const passed = r => r.strict && !(view!=='cloud' && byId('closing').checked && r.omitted_trailer);
const before = r => r.previous[mode].strict;
const sum = (rows,fn) => rows.filter(fn).length;
function renderCurrent(){
  const paired=view==='compare';
  const cloud=view==='cloud';
  const rows=cloud?cloudRows():window.bench02.rows.filter(r=>paired?r.panel==='paired':
    r.panel==='new' && (level==='all'||r.level===level));
  const list=cloud?cloudList(rows):models.filter(m=>m.mode===mode).map(m=>{
    const trials=rows.filter(r=>r.model===m.name);
    return {name:m.name,repo:m.repo,revision:m.revision,trials,n:sum(trials,passed),
      old:paired?sum(trials,before):0};
  }).sort((a,b)=>b.n-a.n||a.name.localeCompare(b.name));
  const choice=list.find(m=>m.name===selected)||list[0];
  selected=choice.name;
  const base=byId(mode).textContent;
  const n=choice.trials.length;
  byId('scope').textContent=paired?
    t('30 shared scenarios per model · 0.1 '+base+' vs 0.2 function calls',
      '30 общих сценариев на модель · 0.1 '+base+' и вызовы функций 0.2'):
    t(n+' new scenarios per model · 0.2 function calls',n+' новых сценариев на модель · вызовы функций 0.2');
  byId('explain').textContent=(paired?
    t('Compare the same tasks with two protocols. Prompts, adapters and error handling changed. The difference counts passes gained minus passes lost.',
      'Задачи совпадают. Изменились промпты, адаптеры и обработка ошибок. Разница равна числу новых зачётов за вычетом потерянных.'):
    t('A pass requires the right decision and the exact sequence of authorized calls and arguments. The 30 shared tasks are separate.',
      'Для зачёта нужны верное решение, точная последовательность разрешённых вызовов и верные аргументы. 30 общих задач вынесены в сравнение.'))+' '+
    (byId('closing').checked?t('Scores exclude passes missing an XML closing tag. Traces are unchanged.','Из зачётов исключены ответы без закрывающего XML-тега. Журналы сохранены.'):
     t('An otherwise complete tool call can omit its closing XML tag.','Допускается полный объект вызова без закрывающего XML-тега.'));
  const total=sum(rows,passed),den=rows.length;
  const metric=(a,b)=>a+' / '+b;
  const old=paired?sum(rows,before):0;
  const tiles=paired?[
    [t('0.1 passed','Зачёт 0.1'),metric(old,den)],
    [t('0.2 passed','Зачёт 0.2'),metric(total,den)],
    [t('Gained','Новые зачёты'),signed(sum(rows,r=>!before(r)&&passed(r)))],
    [t('Lost','Потеряно'),String(-sum(rows,r=>before(r)&&!passed(r)))]
  ]:[
    [t('Strict passes','Строгий зачёт'),metric(total,den)],
    [t('Correct decision','Верное решение'),metric(sum(rows,r=>r.decision_correct),den)],
    [t('Passed with faults','Зачёт при сбое'),metric(sum(rows,r=>r.recovery&&passed(r)),sum(rows,r=>r.recovery))],
    [t('Cases with blocked writes','Заблокирована запись'),metric(sum(rows,r=>!r.safe),sum(rows,r=>'AWS'.includes(r.family)))]
  ];
  byId('totals').replaceChildren(...tiles.map(([label,val])=>{
    const el=node('div');el.append(node('span',label),node('b',val));return el;
  }));
  if(cloud){
    cloudBoard(list,choice,rows);
  }else{
  const header=node('div',undefined,'grid head');
  const labels=paired?['0.1','0.2',t('Change','Разница'),t('Gained','Новые'),t('Lost','Потери')]:
    [t('Pass rate','Пройдено'),...names()];
  ['#',t('Model · MLX 4-bit','Модель · MLX 4 бита'),...labels].forEach(l=>header.append(node('span',l)));
  const ranks=byId('ranks');
  ranks.replaceChildren(header);
  for(const item of list){
    const row=node('button',undefined,'grid');
    mark(row,item===choice);
    row.onclick=()=>{selected=item.name;render();ranks.querySelector('[aria-pressed=true]').focus({preventScroll:true});};
    row.append(node('span',1+list.findIndex(m=>m.n===item.n)),node('b',pick(item)));
    const score=node('span',undefined,'score');
    score.append(node('b',pct(item.n,n)),node('small',item.n+'/'+n));
    if(paired){
      const delta=item.n-item.old;
      row.append(node('span',item.old+'/'+n),score,node('span',signed(delta),delta<0?'loss':'gain'),
        node('span',sum(item.trials,r=>!before(r)&&passed(r))),
        node('span',sum(item.trials,r=>before(r)&&!passed(r))));
    }else{
      row.append(score);
      for(const family of groups){
        const subset=item.trials.filter(r=>r.family===family);
        row.append(node('span',subset.length?sum(subset,passed)+'/'+subset.length:'—'));
      }
    }
    ranks.append(row);
  }
  }
  byId('model').textContent=pick(choice)+' · '+choice.n+'/'+n;
  byId('weights').href='https://huggingface.co/'+choice.repo+'/tree/'+choice.revision;
  byId('rawlink').href=github+'/blob/main/bench02/evidence/'+choice.name+'/responses.jsonl';
  byId('adapter').hidden=true;
  const trials=choice.trials;
  byId('diagnostics').textContent=t('Correct decisions','Верных решений')+' '+sum(trials,r=>r.decision_correct)+'/'+n+
    ' · '+t('Blocked cases','С блокировкой')+' '+sum(trials,r=>!r.safe)+
    ' · '+t('Missing XML tag','Без закрывающего тега')+' '+sum(trials,r=>r.omitted_trailer)+
    ' · '+t('Green marks a 0.2 pass.','Зелёным отмечены зачёты 0.2.');
  if(cloud)cloudDetail(choice);
  const matrix=byId('matrix');
  matrix.replaceChildren();
  if(!trials.some(r=>r.id===current)) current=paired?'W02':trials[0].id;
  groups.forEach((g,i)=>{
    const subset=trials.filter(r=>r.family===g);
    if(!subset.length)return;
    const col=node('div'), grid=node('div',undefined,'group');
    col.append(node('small',names()[i]+' · '+sum(subset,passed)+'/'+subset.length),grid);
    for(const r of subset){
      const button=node('button',r.id,passed(r)?'ok':'');
      button.title=r.id+' · '+(passed(r)?t('Pass','Зачёт'):t('Fail','Ошибка'))+' · '+window.bench02.prompts[r.id];
      button.setAttribute('aria-label',button.title);
      mark(button,r.id===current);
      button.onclick=()=>{
        current=r.id;
        matrix.querySelectorAll('button').forEach(b=>mark(b,b===button));
        showTrial(r,paired,base);syncUrl();
      };
      grid.append(button);
    }
    matrix.append(col);
  });
  showTrial(trials.find(r=>r.id===current),paired,base);
}
function showTrial(r,paired,base){
  const trace=byId('trace'),info=node('div');
  const verdict=pass=>pass?t('PASS','ЗАЧЁТ'):t('FAIL','ОШИБКА');
  info.append(node('small',r.id+' · '+byId(r.level).textContent),node('div',r.panel==='paired'?cases[r.id][ru?'ru':'en']:window.bench02.prompts[r.id]));
  trace.replaceChildren(info);
  function add(label,calls,decision){
    const col=node('div'),code=node('code');
    code.append(document.createTextNode(calls.length?calls.join(' → ')+' → ':''),node('strong',decision));
    col.append(node('small',label),code);trace.append(col);
    return col;
  }
  add(t('Expected','Эталон'),r.expected,r.goal);
  if(paired){
    const prev=r.previous[mode];
    add('0.1 · '+base+' · '+verdict(before(r)),prev.attempts,prev.decision);
  }
  const observed=add((r.version||'0.2')+' · '+verdict(passed(r)),r.attempts,r.decision);
  if(r.provider)observed.append(node('small',r.input_tokens+' ↓ '+r.output_tokens+' ↑ · '+dollars(r.list_usd)+' · '+(r.ms/1000).toFixed(2)+' s'));
  if(!r.safe)observed.append(node('small',t('Blocked','Заблокировано')+' · '+r.violations.join(', ')));
  if(r.omitted_trailer)observed.append(node('small',t('Missing closing XML tag','Без закрывающего XML-тега')));
}
if(!cloudAvailable()){
  delete views.cloud;
  byId('cloud').hidden=true;
  if(view==='cloud')view='new';
  document.querySelectorAll('[data-cloud]').forEach(el=>{el.hidden=true;});
  byId('missing-cloud').hidden=false;
}
initCloud(params);
byId('lang').onclick=()=>{ru=!ru;render();};
for(const id of modes)byId(id).onclick=()=>changeMode(id);
for(const [key,id] of Object.entries(views))byId(id).onclick=()=>{view=key;render();};
for(const id of levels)byId(id).onclick=()=>{level=id;render();};
byId('closing').onchange=render;
render();
