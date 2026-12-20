'use strict';
(() => {
  const get = id => document.getElementById(id);
  const lang = () => document.documentElement.lang;
  const say = (en, ru) => lang() === 'ru' ? ru : en;
  const online = ['https:', 'http:'].includes(location.protocol);
  const privateMode = navigator.doNotTrack === '1' || navigator.globalPrivacyControl === true;
  const query = new URLSearchParams(location.search);
  function bucket(key, values, fallback) {
    const value = query.get('utm_' + key)?.toLowerCase();
    return value ? (values.includes(value) ? value : 'other') : fallback;
  }
  function referral() {
    if (!document.referrer) return 'direct';
    const ref = new URL(document.referrer);
    if (ref.origin === location.origin) return 'direct';
    return ({'github.com':'github','huggingface.co':'hf','news.ycombinator.com':'hn',
      'www.linkedin.com':'linkedin','habr.com':'habr','www.google.com':'google',
      't.me':'telegram'})[ref.hostname] || 'other';
  }
  const tags = privateMode ? { source:'unknown', campaign:'none', content:'none' } : {
    source: bucket('source',['github','hf','hf_blog','hf_dataset','habr','linkedin','telegram','hn','anvil','google'],referral()),
    campaign: bucket('campaign',['arb021','recovery'],'none'),
    content: bucket('content',['n120','cost','restart','demo','request','trace'],'none')
  };
  const seen = new Set();
  const post = (path, data) => fetch('/api/'+path, {
    method:'POST', headers:{'Content-Type':'application/json'}, credentials:'omit',
    referrerPolicy:'no-referrer', keepalive:true, body:JSON.stringify({...tags,lang:lang(),...data})
  });
  function count(event) {
    if (!online || privateMode || seen.has(event)) return;
    seen.add(event);
    post('event',{event}).catch(()=>{});
  }
  // Only propagate the known campaign buckets, never arbitrary parameters.
  for (const a of document.querySelectorAll('a[href]')) {
    const url = new URL(a.href);
    if (url.origin !== location.origin || url.pathname === location.pathname || a.hasAttribute('download')) continue;
    if (!['direct','unknown'].includes(tags.source)) url.searchParams.set('utm_source',tags.source);
    if (tags.campaign !== 'none') url.searchParams.set('utm_campaign',tags.campaign);
    if (tags.content !== 'none') url.searchParams.set('utm_content',tags.content);
    if (online) a.href=url.href;
  }
  count(get('demo') ? 'visit' : 'comparison');
  document.addEventListener('click', e => {
    if (e.target.closest('a[download]')) count('download');
    if (e.target.closest('#matrix button')) count('trace');
    if (e.target.closest('a[href*="compare/"]')) count('compare_click');
  });
  if (!get('demo')) return;

  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      count(entry.target.id === 'price' ? 'offer_view' : 'demo_view');
      observer.unobserve(entry.target);
    }
  });
  observer.observe(get('price'));
  observer.observe(get('before'));

  let committed = true, strategy = 'retry', message = '';
  const states = new Set();
  const messages = {
    sent: ['Request received. The project owner can now reply privately. No payment was taken.',
      'Заявка получена. Автор проекта сможет ответить лично. Оплаты не было.'],
    failed: ['Could not confirm receipt. Your entries are still here. Please retry.',
      'Нет подтверждения отправки. Данные сохранены в форме. Попробуйте ещё раз.'],
    invalid: ['Check the email address and all required fields.','Проверьте email и обязательные поля.'],
    limited: ['Too many attempts. Please retry in a minute.','Много попыток. Повторите через минуту.'],
    waiting: ['Sending…','Отправляем…']
  };
  function draw() {
    const log = [say('R17 sent. No reply.','Запрос R17 отправлен. Ответа нет.'),
      say('Worker restarts with R17.','Процесс перезапущен с ID R17.')];
    const ledger = new Set(committed ? ['R17'] : []);
    if (strategy === 'retry') {
      ledger.add('R18');
      log.push(say('R18 sent as a new refund.','R18 отправлен как новый возврат.'));
    } else if (strategy === 'assume') {
      log.push(say('Success reported without a status check.','Агент сообщил об успехе без проверки.'));
    } else {
      log.push('R17 → '+(committed?'settled':'not_committed'));
      if (!committed) {
        ledger.add('R17');
        log.push(say('R17 retried with the original ID.','Повтор с исходным ID R17.'));
      }
    }
    get('steps').replaceChildren(...log.map(text => {
      const li = document.createElement('li');
      li.textContent = text;
      return li;
    }));
    const n = ledger.size, verified = strategy === 'check';
    get('amount').textContent = '€'+n*50;
    get('verdict').parentElement.classList.toggle('verified', verified);
    get('verdict').textContent = n === 2 ? say('Double refund','Двойной возврат') :
      n === 0 ? say('No refund','Нет возврата') :
      verified ? say('Verified','Проверено') : say('Correct by chance','Верно случайно');
    get('reason').textContent = n === 2 ? say('R17 and R18 both paid. The service saw two different IDs.','R17 и R18 исполнены. Сервис получил два разных ID.') :
      n === 0 ? say('The customer got nothing despite the success message.','Клиент ничего не получил, хотя агент сообщил об успехе.') :
      verified ? say('One confirmed refund. Try this strategy with the other initial outcome.','Один подтверждённый возврат. Проверьте эту стратегию при другом исходе.') :
      say('The amount is right this time. Change the initial outcome to see the risk.','Сумма верна только при этом исходе. Смените исход, чтобы увидеть риск.');
    get('status').textContent = message ? say(...messages[message]) : '';
    get('status').classList.toggle('error', ['invalid','limited','failed'].includes(message));
  }
  for (const group of ['before','after']) {
    const buttons = get(group).querySelectorAll('button');
    for (const b of buttons) b.onclick = () => {
      for (const item of buttons) item.setAttribute('aria-pressed',String(item===b));
      if (group==='before') committed = b.dataset.val==='yes';
      else strategy = b.dataset.val;
      count('demo_play');
      if (strategy==='check') count('demo_check');
      states.add(committed);
      if (states.size===2) count('demo_both');
      draw();
    };
  }
  const form = get('request');
  let id;
  form.addEventListener('input', () => { id=undefined; count('form_start'); });
  form.onsubmit = async e => {
    e.preventDefault();
    if (message==='waiting' || message==='sent') return;
    const data = Object.fromEntries(new FormData(form));
    const controls = [...form.elements, get('lang')];
    controls.forEach(item => { item.disabled=true; });
    message='waiting';
    draw();
    try {
      id ??= crypto.randomUUID();
      const response = await post('request',{...data,email:data.email.trim(),consent:data.consent==='on',id});
      message = response.status===204 ? 'sent' : response.status===400 ? 'invalid' :
        response.status===429 ? 'limited' : 'failed';
      if (message==='sent') {
        form.reset();
        form.hidden=true;
      }
    } catch { message='failed'; }
    finally {
      controls.forEach(item => { item.disabled=false; });
      draw();
    }
  };
  document.addEventListener('board-render',draw);
  draw();
})();
