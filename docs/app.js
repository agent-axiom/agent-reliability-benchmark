'use strict';
const byId = id => document.getElementById(id);
const {models,cases} = window.study;
const github = 'https://github.com/agent-axiom/agent-reliability-benchmark';
const groups = ['R','P','A','W','S'];
const keys = Object.keys(cases);
const modes = ['menu','raw','structured'];
const requested = new URLSearchParams(location.search).get('mode');
let mode = modes.includes(requested) ? requested : 'menu';
let ru = navigator.language.startsWith('ru'), selected, current = 'W02';
function changeMode(id){
  mode=id;
  const url = new URL(location.href);
  url.searchParams.set('mode',id);
  history.replaceState(null,'',url);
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
  modes.forEach(id=>mark(byId(id),id===mode));
  byId('schema').hidden=mode!=='structured';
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
        detail(choice);
      };
      grid.append(button);
    }
    col.append(node('small',names()[i]),grid);
    matrix.append(col);
  });
  detail(choice);
  const title='[Recovery Pack] '+t('Pilot interest','Заявка на пилот');
  const body=t('Proposed price: $290 once per project.\nWorkflow to test (no private details): \nPriority: restarts / duplicate events / concurrency\nWould my team buy at this price? Yes / need a sample / no\nTarget month: ','Ориентир: 24 900 ₽ разово за проект.\nЧто нужно проверить (без личных данных): \nПриоритет: перезапуск / дубли / конкуренция\nКупим по этой цене? Да / нужен пример / нет\nВ каком месяце: ');
  byId('interest').href=github+'/issues/new?'+new URLSearchParams({title,body});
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
byId('lang').onclick=()=>{ru=!ru;render();};
for(const id of modes)byId(id).onclick=()=>changeMode(id);
render();
