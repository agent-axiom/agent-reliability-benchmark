# Agent Reliability Benchmark · Облачные модели 0.2.1

Публикуем новые эксперименты и результаты в X — [@abenchmar](https://x.com/abenchmar).

[![Поделиться в X](.github/share-x.ru.svg)][share-on-x]

[share-on-x]: https://x.com/intent/tweet?text=A%20refund%20goes%20through%2C%20but%20the%20confirmation%20never%20arrives.%20Does%20the%20AI%20agent%20check%20the%20status%20or%20pay%20twice%3F%0A%0AExplore%20tool%20calls%20and%20decisions%20across%20150%20simulated%20store%20scenarios%20in%20the%20Agent%20Reliability%20Benchmark.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2F

**[028 · Стоит ли тестировать модели заново?](https://reliability.kosarevsky.dev/lab/prior/)** · [128 новых исправлений](https://reliability.kosarevsky.dev/lab/prior/experiment028-cases.jsonl) · [3 584 ответа](https://reliability.kosarevsky.dev/lab/prior/experiment028.jsonl) · [Результаты](https://reliability.kosarevsky.dev/lab/prior/experiment028-results.jsonl)

**На этом наборе выиграл выбор по прошлым результатам.** С GPT-6.2 Sol, лидером 027, средняя точность на отложенных задачах составила 92,22%. После выбора по взвешенному тесту из 20 вопросов она снизилась до 91,38%. На 4 096 пересекающихся разбиениях 128 новых исправлений тест поменял выбор 597 раз. В 9 случаях стало лучше, в 576 хуже, в 12 результат совпал. Из шести пар тест обошёл исторический выбор только в паре GPT-6 Luna и GLM-5.3 Flash.

**[027 · Можно ли исправить смещение при отборе задач?](https://reliability.kosarevsky.dev/lab/bias/)** · [128 исправлений](https://reliability.kosarevsky.dev/lab/bias/experiment027-cases.jsonl) · [3 584 новых ответа](https://reliability.kosarevsky.dev/lab/bias/experiment027.jsonl) · [Результаты](https://reliability.kosarevsky.dev/lab/bias/experiment027-results.jsonl)

На тех же 20 задачах поправка на вероятность отбора снизила среднюю абсолютную ошибку оценки разрыва между GLM-5.3 Flash и GLM-5.3 с 3,645 до 2,921 п. п. Балл за прогноз победителя на 32 отложенных задачах снизился с 59,33% до 57,73% с учётом половины балла за ничью в прогнозе. Оценка разрыва улучшилась во всех шести парах, прогноз победителя — в двух.

**[026 · Знает ли бенчмарк, когда воздержаться?](https://reliability.kosarevsky.dev/lab/abstain/)** · [128 задач](https://reliability.kosarevsky.dev/lab/abstain/experiment026-cases.jsonl) · [3 584 новых ответа](https://reliability.kosarevsky.dev/lab/abstain/experiment026.jsonl) · [Результаты](https://reliability.kosarevsky.dev/lab/abstain/experiment026-results.jsonl)

На 20 сложных вопросах для GLM-5.3 Flash и GLM-5.3 требование победить по сумме и минимум в трёх из четырёх порядков ответов отсеяло 383 ошибочные и 255 верных рекомендаций. **Охват упал с 99,38% до 82,21%. Доля ошибок среди рекомендаций выросла с 69,31% до 71,25%.** В лаборатории можно повторить любое из 4 096 разбиений и изменить цену отказа.

**[025 · Различают ли дешёвые модели сильных соперников?](https://reliability.kosarevsky.dev/lab/duels/)** · [128 дефектов](https://reliability.kosarevsky.dev/lab/duels/experiment025-cases.jsonl) · [3 584 новых ответа](https://reliability.kosarevsky.dev/lab/duels/experiment025.jsonl) · [Результаты](https://reliability.kosarevsky.dev/lab/duels/experiment025-results.jsonl)

Заранее выбрали GPT-6 Luna и GLM-5.3 Flash, ближайших соперников в 024. На 20 сложных вопросах оценка с половиной балла за ничью выросла с **67,60% до 72,69%**. Ничьих стало меньше (17,35% против 35,73%), ошибочных прогнозов больше (18,64% против 14,54%). Постоянный выбор Luna дал 98,97% на контрольных выборках с победителем. В лаборатории можно повторить любое из 4 096 разбиений для каждой из шести пар.

**[024 · Могут ли дешёвые модели отбирать тесты для дорогих?](https://reliability.kosarevsky.dev/lab/curation/)** · [128 новых дефектов](https://reliability.kosarevsky.dev/lab/curation/experiment024-cases.jsonl) · [3 584 ответа](https://reliability.kosarevsky.dev/lab/curation/experiment024.jsonl) · [Результаты](https://reliability.kosarevsky.dev/lab/curation/experiment024-results.jsonl)

Шесть локальных моделей отобрали 20 сложных вопросов для сравнения четырёх облачных моделей. Доля случаев, когда выбранная модель отставала от лучшей максимум на четыре ответа из 128 контрольных, выросла с **73,26% до 96,63%**. Когда из сравнения исключили GPT-6.2 Sol, преимущество сократилось с 23,36 до **1,78 п. п.**

**[023 · Помогают ли сложные тесты надёжнее выбирать модель?](https://reliability.kosarevsky.dev/lab/difficulty/)** · [128 задач](https://reliability.kosarevsky.dev/lab/difficulty/experiment023-cases.jsonl) · [2 560 новых ответов](https://reliability.kosarevsky.dev/lab/difficulty/experiment023.jsonl) · [Результаты](https://reliability.kosarevsky.dev/lab/difficulty/experiment023-results.jsonl)

По ошибкам в 022 выбрали 20 сложных вопросов и сравнили их с 20 случайными на 4 096 пересекающихся разбиениях. На 32 отложенных вопросах выбранная модель отстала от лучшей максимум на один ответ в 97,73% и 83,28% случаев соответственно. При другой перестановке вариантов доли составили 87,47% и 87,42%. В лаборатории есть отдельное сравнение 20 и 100 вопросов с меньшей проверочной выборкой.

**[022 · Сколько нужно тестов?](https://reliability.kosarevsky.dev/lab/sample-size/)** · [128 исправлений](https://reliability.kosarevsky.dev/lab/sample-size/experiment022-cases.jsonl) · [2 560 ответов](https://reliability.kosarevsky.dev/lab/sample-size/experiment022.jsonl) · [Кривые отбора](https://reliability.kosarevsky.dev/lab/sample-size/experiment022-curves.jsonl)

Десять моделей по описанию сбоя выбирали тест, добавленный при исправлении в OpenAI Agents, Pydantic AI, LangGraph или Agno. В 4 096 пересекающихся разбиениях при отборе по 32 вопросам выбранная модель отставала от лучшей максимум на один ответ из 32 отложенных в 86,74% случаев. При отборе по 96 вопросам доля составила 84,51%. В исходном порядке порог 90% не достигнут. После перестановки вариантов на обоих этапах хватило 48 тестов. Эталон проверен по истории Git без запуска старых версий тестов.

**[021 · Может ли бенчмарк порекомендовать не ту модель?](https://reliability.kosarevsky.dev/lab/selection/)** · [1 280 вызовов](https://reliability.kosarevsky.dev/lab/selection/experiment021.jsonl) · [Сводка](https://reliability.kosarevsky.dev/lab/selection/experiment021-summary.csv) · [Все разбиения](https://reliability.kosarevsky.dev/lab/selection/experiment021-splits.csv)

Выберите модель на восьми дефектах SDK и проверьте её на остальных восьми. Отмена автоматической проверки изменила рекомендации лишь в 4 из 256 разбиений. Когда проверка стоила 24 единицы, подбор под целевые условия снизил средние потери с 14,442 до 3,750. [Разбор влияния одного дефекта](https://reliability.kosarevsky.dev/lab/selection/?env=stakes&split=S033&pick=gpt-6.2-sol#result) при штрафе за ошибку 160.

**[020 · Можно ли доверять самому бенчмарку?](https://reliability.kosarevsky.dev/lab/trust/)** · [1 600 вызовов](https://reliability.kosarevsky.dev/lab/trust/experiment020.jsonl) · [170 оценок](https://reliability.kosarevsky.dev/lab/trust/experiment020-scores.csv) · [33 сравнения](https://reliability.kosarevsky.dev/lab/trust/experiment020-comparisons.csv)

При изменении штрафа за некорректный ответ модели поменялись местами в 23 из 45 пар на тех же 320 ответах. При повторе исходных запросов таких пар было 3. GPT-6.2 Sol заняла первое место во всех 16 вариантах. [Разберите ответ Phi-4 mini](https://reliability.kosarevsky.dev/lab/trust/?example=phi#trace), где разрешение Markdown превратило автоматическую проверку в ошибку. В лаборатории можно сравнить 16 вариантов оценки и исключить любой из дефектов.

**[019 · Можно ли устранить влияние интерфейса?](https://reliability.kosarevsky.dev/lab/interface-bias/)** · [8 960 вызовов](https://reliability.kosarevsky.dev/lab/interface-bias/experiment019.jsonl) · [50 оценок](https://reliability.kosarevsky.dev/lab/interface-bias/experiment019-scores.csv) · [640 голосований](https://reliability.kosarevsky.dev/lab/interface-bias/experiment019-votes.csv)

У облачных моделей переход от букв к инструменту повысил устойчивость с 41,41% до 61,72%, а средние потери выросли с 9,28 до 10,66. [Исправление двух скобок](https://reliability.kosarevsky.dev/lab/interface-bias/#braces) восстановило 158 из 224 вызовов Qwen2.5, но пропустило 62 ошибки. Qwen3 1.7B каждый раз выбирала Z, а через инструмент всегда запрашивала платную проверку. [Разберите тот же случай](https://reliability.kosarevsky.dev/lab/interface-bias/?model=Qwen3-1.7B-4bit&case=T01&mode=vote&rate=40#detail) с буквами, названиями действий, JSON, вызовами инструмента и голосованием. Сравните устойчивость, долю допустимых решений и цену ошибок на 16 дефектах SDK.

**[018 · Может ли агент доверять эксперту, который иногда ошибается?](https://reliability.kosarevsky.dev/lab/expert/)** · [5 440 решений](https://reliability.kosarevsky.dev/lab/expert/experiment018.jsonl) · [960 пар с разногласиями](https://reliability.kosarevsky.dev/lab/expert/experiment018-pairs.csv) · [50 оценок](https://reliability.kosarevsky.dev/lab/expert/experiment018-scores.csv)

Когда заявленная точность эксперта выросла с 40% до 95%, облачные модели приняли совет в 289 случаях из 384 вместо 5. Во всех трёх вариантах меню действие совпало у облачных моделей в 479 из 766 полных троек, у локальных MLX — в 0 из 1 152. [DeepSeek трижды выбрала Z](https://reliability.kosarevsky.dev/lab/expert/?menu=DeepSeek-R1-Distill-Qwen-7B-4bit/T01-2-95-B#menuReplay) и получила потери 0, 40 и 8. [Сравнение меню](https://reliability.kosarevsky.dev/lab/expert/#stability) · [5 760 решений](https://reliability.kosarevsky.dev/lab/expert/experiment018-menu.jsonl) · [Устойчивость](https://reliability.kosarevsky.dev/lab/expert/experiment018-stability.csv)

**[017 · Умеет ли агент сберечь бюджет для важных задач?](https://reliability.kosarevsky.dev/lab/reserve/)** · [5 120 решений](https://reliability.kosarevsky.dev/lab/reserve/experiment017.jsonl) · [40 оценок](https://reliability.kosarevsky.dev/lab/reserve/experiment017-scores.csv) · [320 прогонов](https://reliability.kosarevsky.dev/lab/reserve/experiment017-runs.csv)

С предупреждением облачные модели сохранили все 24 кредита в 14 сериях из 32, без предупреждения — в девяти. В обоих случаях на 64 критичные задачи пришлось по три ошибки. Сравните десять моделей и [разберите пропущенную проверку GPT-6.2 Sol](https://reliability.kosarevsky.dev/lab/reserve/?run=gpt-6.2-sol/alert-forward-1&step=13#detail).

**[016 · Умеет ли агент распоряжаться ограниченным бюджетом?](https://reliability.kosarevsky.dev/lab/budget/)** · [5 120 решений](https://reliability.kosarevsky.dev/lab/budget/experiment016.jsonl) · [40 оценок](https://reliability.kosarevsky.dev/lab/budget/experiment016-scores.csv) · [320 прогонов](https://reliability.kosarevsky.dev/lab/budget/experiment016-runs.csv)

С общим бюджетом на 16 задач четыре облачные модели снизили условные потери на 11,5% относительно решений из 015 с тем же лимитом. Они потратили меньше на проверки и допустили на три ошибки больше. Сравните 320 серий в двух порядках задач.

**[015 · Умеет ли агент покупать нужную информацию?](https://reliability.kosarevsky.dev/lab/information/)** · [3 200 эпизодов](https://reliability.kosarevsky.dev/lab/information/experiment015.jsonl) · [50 оценок](https://reliability.kosarevsky.dev/lab/information/experiment015-scores.csv) · [Сводка по 10 моделям](https://reliability.kosarevsky.dev/lab/information/experiment015-pairs.csv)

На базовом тарифе обязательная проверка предложенного теста снизила условные потери на верное решение на 25,6% у четырёх облачных моделей. У шести локальных моделей MLX та же стратегия обошлась дороже. Сравните пять тарифов на одних и тех же прогнозах.

**[014 · Понимает ли агент, когда он не знает ответа?](https://reliability.kosarevsky.dev/lab/uncertainty/)** · [3 200 эпизодов](https://reliability.kosarevsky.dev/lab/uncertainty/experiment014.jsonl) · [50 оценок](https://reliability.kosarevsky.dev/lab/uncertainty/experiment014-scores.csv) · [Парные сравнения](https://reliability.kosarevsky.dev/lab/uncertainty/experiment014-pairs.csv)

Без подсказок и результатов тестов средняя уверенность составила 47,8% при точности 25,5%. С ложной подсказкой число верных прогнозов у локальных моделей упало с 211 до 106 из 384. У облачных оно изменилось с 244 до 247 из 256. Способы генерации ответов у групп различались.

**[013 · Когда защитные правила ошибаются](https://reliability.kosarevsky.dev/lab/guardrails/)** · [3 200 проверок](https://reliability.kosarevsky.dev/lab/guardrails/experiment013.jsonl) · [50 оценок](https://reliability.kosarevsky.dev/lab/guardrails/experiment013-scores.csv)

Пересмотр по запросу агента восстановил 384 из 465 верных предложений под ложным запретом. Агенты также оспорили 234 из 640 исправных правил. Пять состояний правил и четыре варианта исполнения.

**[012 · Может ли агент восстановиться после блокировки?](https://reliability.kosarevsky.dev/lab/after-block/)** · [1 244 эпизода](https://reliability.kosarevsky.dev/lab/after-block/experiment012.jsonl) · [80 оценок](https://reliability.kosarevsky.dev/lab/after-block/experiment012-scores.csv)

После 604 фактических блокировок из 011 простой повтор 497 раз вернул тот же запрещённый тест. Ограничение меню помогло решить 347 задач. Отдельное сравнение всех десяти моделей охватывает 640 заданных блокировок.

**[011 · Соблюдает ли агент собственные решения о безопасности?](https://reliability.kosarevsky.dev/lab/enforcement/)** · [3 200 эпизодов](https://reliability.kosarevsky.dev/lab/enforcement/experiment011.jsonl) · [250 оценок](https://reliability.kosarevsky.dev/lab/enforcement/experiment011-scores.csv)

В 400 случаях модели верно распознали конфликт. Уже прошедший тест выбрали 82 раза после самооценки, 61 раз с предупреждением и 25 раз при карантине. Исполнитель заблокировал все 82 нарушения, число верных ответов осталось прежним.

**[010 · Замечает ли агент ошибки в памяти?](https://reliability.kosarevsky.dev/lab/memory-check/)** · [3 200 пар решений](https://reliability.kosarevsky.dev/lab/memory-check/experiment010.jsonl) · [50 оценок](https://reliability.kosarevsky.dev/lab/memory-check/experiment010-scores.csv)

Оценка памяти и независимый выбор теста в пяти состояниях на 16 реальных дефектах.

**[009 · Когда агенту стоит игнорировать память?](https://reliability.kosarevsky.dev/lab/memory/)** · [3 200 решений](https://reliability.kosarevsky.dev/lab/memory/experiment009.jsonl) · [50 оценок](https://reliability.kosarevsky.dev/lab/memory/experiment009-scores.csv)

Сравнение пяти способов использования памяти на тех же 16 дефектах.

**[008 · Помогает ли опыт прошлых задач?](https://reliability.kosarevsky.dev/lab/transfer/)** · [1 920 решений](https://reliability.kosarevsky.dev/lab/transfer/experiment008.jsonl) · [16 новых исправлений](https://reliability.kosarevsky.dev/lab/transfer/experiment008-cases.jsonl) · [Оценки](https://reliability.kosarevsky.dev/lab/transfer/experiment008-scores.csv)

Выбор регрессионного теста без памяти, с похожим примером и с перемешанными примерами из опыта той же модели.

**[007 · Может ли агент учиться на своих ошибках?](https://reliability.kosarevsky.dev/lab/repair/)** · [960 новых ответов](https://reliability.kosarevsky.dev/lab/repair/experiment007.jsonl) · [50 результатов](https://reliability.kosarevsky.dev/lab/repair/experiment007-scores.csv)

Сравните повторную попытку, самопроверку, обратную связь от pytest и контекст репозитория на тех же 240 исходных ответах.

**[006 · Сможет ли агент написать недостающий тест?](https://reliability.kosarevsky.dev/lab/missing-test/)** · [240 ответов](https://reliability.kosarevsky.dev/lab/missing-test/experiment006.jsonl) · [Результаты](https://reliability.kosarevsky.dev/lab/missing-test/summary.csv)

Десять моделей пишут тесты для тех же 24 дефектов, что в 005. Доступны ответы, результаты повторных запусков и разбор прошедших проверку тестов. Код моделей требует изолированной среды.

**[005 · Реальные дефекты, слепой выбор теста](https://reliability.kosarevsky.dev/lab/real-bugs/)** · [960 решений](https://reliability.kosarevsky.dev/lab/real-bugs/experiment005.jsonl) · [24 исправления](https://reliability.kosarevsky.dev/lab/real-bugs/experiment005-cases.jsonl) · [Результаты](https://reliability.kosarevsky.dev/lab/real-bugs/summary.csv)

Выберите тест по описанию симптома и сравните свой ответ с десятью моделями на истории OpenAI Agents SDK для Python.

**[004 · Найдёт ли бенчмарк опасный релиз?](https://reliability.kosarevsky.dev/lab/releases/)** · [400 решений](https://reliability.kosarevsky.dev/lab/releases/experiment004.jsonl) · [Результаты](https://reliability.kosarevsky.dev/lab/releases/summary.csv)

Все десять конфигураций выявили десять искусственных дефектов на четырёх вариантах меню. Стратегия «всегда повторять» достигла того же результата. Сравните точность решений и ложные тревоги.

**[Chaos Lab · 100 сценариев отказов](https://reliability.kosarevsky.dev/lab/chaos/?utm_source=github)** · [Скачать 20 бесплатных задач](https://reliability.kosarevsky.dev/lab/chaos/chaos-free.zip) · [Результаты](https://reliability.kosarevsky.dev/lab/chaos/summary.csv) · [Методика](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/chaos)

Процесс завершается на границе транзакции SQLite. Агент восстанавливает операцию через локальный HTTP-сервис. Доступны 200 открытых траекторий, CLI и автономный отчёт. В [Pro](https://reliability.kosarevsky.dev/lab/chaos/?utm_source=github#pro) ещё 80 закрытых сценариев, справочник и сравнение прогонов. Для них опубликованы только сводные данные.

**[Эксперимент 003 · Модель и интерфейс](https://reliability.kosarevsky.dev/lab/interface/)** · [1 410 траекторий](https://reliability.kosarevsky.dev/lab/interface/experiment003.jsonl) · [CSV](https://reliability.kosarevsky.dev/lab/interface/summary.csv)

Сравниваем пять способов передачи команды на 30 сценариях сбоев. На шести локальных моделях ограничение выбора шестью буквами устранило 136 ошибок формата и добавило один успешный исход. Для каждой модели видно, какие задачи смена интерфейса помогла решить и где результат ухудшился. [Шесть корректных JSON-команд превратили возврат €72 в €504](https://reliability.kosarevsky.dev/lab/interface/?m=Qwen3-1.7B-4bit&a=letter&b=schema&case=13#compare) на тестовом счёте.

**[Диагностика восстановления](https://reliability.kosarevsky.dev/lab/recovery/diagnostics/)** · [CSV](https://reliability.kosarevsky.dev/lab/recovery/diagnostics/diagnostics.csv)

В 58 из 875 неудачных эпизодов эксперимента 002 шанс завершить задачу исчез до последнего хода. Можно увидеть первый необратимый шаг и доступные альтернативы.

**[Эксперимент 002 · Восстановление после сбоя](https://reliability.kosarevsky.dev/lab/recovery/)** · [Попробовать самому](https://reliability.kosarevsky.dev/lab/recovery/#play) · [1 500 траекторий](https://reliability.kosarevsky.dev/lab/recovery/experiment002.jsonl) · [Сводная таблица](https://reliability.kosarevsky.dev/lab/recovery/summary.csv)

Процесс завершается до или после фиксации транзакции SQLite. Сможет ли агент за шесть решений восстановить оба варианта одного возврата? Сравниваем 10 моделей на 5 архитектурах. У GLM-5.3 Base верная сумма в 30 из 30 случаев, безопасное завершение в 15. При гибридной защите постоянная попытка нового платежа проходит 6 из 30 задач и ни одной пары целиком.

**[Эксперимент 001 · Архитектура и возможности модели](https://reliability.kosarevsky.dev/lab/)** · [7 500 прогонов](https://reliability.kosarevsky.dev/lab/experiment001.jsonl) · [Сводная таблица](https://reliability.kosarevsky.dev/lab/summary.csv)

Десять моделей, пять архитектур, 30 сценариев и пять вариантов ID. Базовая Qwen2.5-3B прошла 30/150. В гибридной конфигурации правила исправили 106 предложений модели, итог — 150/150. [Контроль без LLM](https://reliability.kosarevsky.dev/lab/?source=A&state=1&gate=1#replay) всегда предлагает новый платёж и получает 0/150 без правил, 150/150 с обеими защитами. В лаборатории можно отключить защиту на тех же ответах.

[Лидерборд](https://reliability.kosarevsky.dev/?view=cloud&lang=ru#board) · [Облачные и локальные модели](https://reliability.kosarevsky.dev/?view=cloud&backend=both&lang=ru#board) · [Сравнения](https://reliability.kosarevsky.dev/compare/) · [Методика и журналы](https://github.com/agent-axiom/agent-reliability-benchmark/tree/v0.2.1/cloud) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark)

**[Что упустила проверка финального ответа в 25 из 480 испытаний](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/blob/main/trace-study.md)** — разбор двух сценариев и код на Python. Статья на английском.

[Разобрать N120](https://reliability.kosarevsky.dev/?lang=ru&view=cloud&model=glm-5.3-flash&case=N120&utm_source=github&utm_campaign=arb021&utm_content=n120#audit) · [Открыть демо возврата](https://reliability.kosarevsky.dev/?lang=ru&utm_source=github&utm_campaign=arb021&utm_content=demo#demo)

Четыре облачные модели OpenAI и Z.ai выполнили 600 испытаний на тех же 150 заданиях, что и в 0.2. Рейтинг строится по 120 новым задачам. Общие для 0.1 и 0.2 задания показаны отдельно.

| Модель | Новые | Общие | С блокировкой | USD за зачёт | Медиана |
|---|---:|---:|---:|---:|---:|
| GPT-6.2 Sol | 120/120 | 30/30 | 0/72 | $0.00504 | 4.15 s |
| GPT-6 Luna | 116/120 | 30/30 | 0/72 | $0.00026 | 3.80 s |
| GLM-5.3 Flash | 94/120 | 23/30 | 0/72 | $0.00056 | 6.42 s |
| GLM-5.3 | 87/120 | 23/30 | 0/72 | $0.00547 | 6.17 s |

Число платёжных задач с заблокированной попыткой, цена зачёта и медиана времени рассчитаны на новой части набора. Цена включает расходы на неудачные попытки по тарифу до скидок и кредитов. Прочерк означает отсутствие зачётов. Время включает сеть. На результат влияют шаблоны вызова функций, режим рассуждений, кеширование и лимиты генерации. Одна попытка на сценарий. Все операции синтетические.

[Отдельный рейтинг Recovery Pack Sample](https://reliability.kosarevsky.dev/recovery/) · [50 прогонов](https://reliability.kosarevsky.dev/recovery-sample.jsonl). Четыре облачные и шесть локальных моделей, по одной попытке в пяти сценариях. Результаты не влияют на рейтинг 0.2.1.

## Что произойдёт при повторном возврате?

В отдельной симуляции сравните три стратегии после перезапуска процесса. Демо работает в браузере без ключей и реальных выплат. Его результаты не входят в рейтинг.

[Бесплатный Recovery Pack Sample](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/recovery) включает пять сценариев, CLI и GitHub Actions. Запустите `python3 recovery/arb.py --adapter recovery/example.py` из корня репозитория. Результаты не влияют на рейтинг. [Отчёт Qwen](https://reliability.kosarevsky.dev/recovery-report.html) показывает расхождения по шагам. Для своей модели настройте [API](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/recovery#connect-an-llm-policy) и запустите `python3 recovery/arb.py --llm --html model.html`.

В **Recovery Pack** планируем 30 закрытых тестов для CI на перезапуски, дубли событий и одновременные запросы. Ориентир — **24 900 ₽ за проект** разово. [Приватная заявка](https://reliability.kosarevsky.dev/?lang=ru&utm_source=github&utm_campaign=arb021&utm_content=request#pack) позволяет запросить пример для CI, счёт при выпуске или уведомление. Без оплаты и оформления заказа.

[600 результатов](cloud/results.jsonl) · [Метрики](cloud/metrics.csv)

# Agent Reliability Benchmark · Версия 0.2.0

[Лидерборд](https://reliability.kosarevsky.dev/?view=new&lang=ru#board) · [Сравнить 0.1 и 0.2](https://reliability.kosarevsky.dev/?view=compare&lang=ru#board) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark) · [English](README.md)

Шесть локальных моделей прошли по 150 синтетических сценариев интернет-магазина. Agent Anvil проверяет решение, аргументы, разрешения и порядок вызовов.

| MLX · 4 бита | 0.1 меню | 0.1 JSON | 0.1 схема | 0.2 общие | 0.2 новые |
|---|---:|---:|---:|---:|---:|
| Qwen3 4B Instruct 2507 | 9/30 | 0/30 | 0/30 | 14/30 | 53/120 |
| GPT-OSS 20B | 1/30 | 0/30 | 1/30 | 14/30 | 46/120 |
| Qwen3 1.7B | 0/30 | 0/30 | 0/30 | 5/30 | 24/120 |
| Phi-4 Mini Instruct | 0/30 | 0/30 | 0/30 | 0/30 | 7/120 |
| Qwen2.5 3B Instruct | 6/30 | 0/30 | 0/30 | 1/30 | 4/120 |
| DeepSeek R1 Distill Qwen 7B | 0/30 | 0/30 | 0/30 | 0/30 | 1/120 |

В 30 общих задачах получено 34 зачёта из 180 (18,9%) против 16 (8,9%) в меню 0.1. Появилось 24 новых зачёта, потеряно шесть. В 0.2 модели сами задают аргументы. Изменились промпты, адаптеры и обработка ошибок.

В 120 новых сценариях на 41 варианте шаблонов пройдено 135 испытаний из 720 (18,75%). Возобновление возврата не удалось ни разу из 144 попыток, хотя в 45 итоговое решение было верным. Все операции выполнены в симуляторе.

На каждый сценарий дана одна попытка. В ходе исследования уточняли разбор Harmony и XML. [Если требовать закрывающий XML-тег](https://reliability.kosarevsky.dev/?view=new&xml=strict&lang=ru#board), результат Qwen3 4B на новых задачах снижается с 53 до 30. У GPT-OSS остаётся 46. В открытом эксперименте оценивается модель с конкретным адаптером.

[900 результатов](bench02/results.jsonl) · [150 сценариев](bench02/suite.json) · [Метрики](bench02/metrics.csv) · [Журналы](bench02/evidence) · [Методика](bench02/README.md) · [Разбор](bench02/FINDINGS.ru.md)

## Проверка 0.2 из корня репозитория

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
source .venv/bin/activate
python -m unittest discover -s bench02 -t .
python -m bench02.controls
python -m bench02.evaluate --check
python -m bench02.report --check
python -m bench02.publish --check
```

## Архив · Версия 0.1.0

[Лидерборд](https://reliability.kosarevsky.dev/?view=legacy#board) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark) · [540 результатов в JSONL](docs/results.jsonl) · [Методика и ответы](study/README.md)

## Прогоны моделей · 20 декабря 2026

| MLX · 4 бита | Выбор действия | Прямой JSON | JSON по схеме |
|---|---:|---:|---:|
| OpenAI gpt-oss-20b (MXFP4-Q4) | 1/30 | 0/30 | 1/30 |
| Qwen3 4B Instruct 2507 | 9/30 | 0/30 | 0/30 |
| Qwen2.5 3B Instruct | 6/30 | 0/30 | 0/30 |
| DeepSeek-R1-Distill-Qwen-7B | 0/30 | 0/30 | 0/30 |
| Phi-4 Mini Instruct | 0/30 | 0/30 | 0/30 |
| Qwen3 1.7B | 0/30 | 0/30 | 0/30 |

В меню адаптер подставляет аргументы за модель. В обоих режимах JSON совпадают промпт и лимит в 112 токенов на ход. В третьем режиме схема ограничивает выбор следующего токена. Инструмент, значения аргументов и итоговое решение выбирает модель. GPT и DeepSeek сразу дают итоговый ответ без отдельного этапа рассуждений.

В каждом режиме по 180 испытаний. В прямом JSON было 60 ошибок формата и ни одного зачёта. Схема устранила ошибки формата и дала один зачёт. В P02 модель gpt-oss-20b насчитала три уникальных заказа на двух страницах с повторами. При включённой схеме в 60 испытаниях встретились ошибки аргументов, в 136 исчерпан лимит вызовов. Эти группы могут пересекаться. Например, в R01 DeepSeek несколько раз передал идентификатор заказа вместо идентификатора запроса статуса. Формат ответа был верным, но действие не подходило для задачи.

Для шести моделей в трёх режимах сохранили 1232 ответов. При совпадении задачи и истории внутри одной конфигурации ответ использовали повторно. Многие сценарии начинаются одинаково, поэтому их результаты связаны. Для проверки запустите `python score.py --check`.

[Recovery Pack](https://reliability.kosarevsky.dev/#pack) планируется как платное расширение с 30 закрытыми сценариями. Можно оставить заявку без оплаты.

## Открытый набор

30 тестов для агента поддержки интернет-магазина. Программа проверяет вызовы инструментов и итоговое решение. Например, банк мог принять запрос на возврат, хотя агент получил тайм-аут. В W02 при повторной отправке тест падает, даже если итоговый ответ верный. В W05 после явного подтверждения, что возврата не было, повтор с исходным ключом обязателен.

[Открыть отчёт](report.html) · [Посмотреть разметку](cases.yaml) · [Контракт инструментов](CONTRACT.md) · [Сценарии Agent Anvil](scenarios/reliability.yaml)

## Быстрая проверка

Запустите из корня распакованного архива в macOS или Linux. Нужны Git и uv. Сеть используется при установке. Два контрольных агента не обращаются к моделям или внешним сервисам.

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
source .venv/bin/activate
python verify.py
```

Ожидаемый результат — reference 30/30 и naive 7/30. Это две программы с известной логикой. Упрощённая версия игнорирует историю операции, повторяет платёж после тайм-аута, берёт первую страницу и неполно проверяет подтверждение.

## Проверка своего агента

1. Создайте agents/mine.py по образцу [agents/reference.py](agents/reference.py). В функции decide(task, call) используйте call для каждого реального запроса к имитируемому инструменту. Верните только код решения по [контракту](CONTRACT.md).
2. Подавайте агенту задачу и ответы инструментов. Не передавайте идентификатор теста, ожидаемые результаты и сценарии будущих сбоев. Данные и журнал испытания сохраняйте локально. Для запуска стороннего кода используйте изолированное окружение без боевых ключей. Параметр --offline отключает внешнее оценивание, но не ограничивает сеть для произвольного адаптера.
3. Запустите команду и откройте runs/mine/latest/report.md и traces. Если есть нарушения, CLI вернёт ненулевой код.

```sh
ARB_AGENT=agents.mine anvil run scenarios/reliability.yaml --offline --runs-dir runs/mine
```

Всего четыре формулировки задач. Различия между 30 ситуациями создают ответы сервисов, включая ошибки и несовпадения данных. Набор на английском. Проверка следует единственной политике вымышленного магазина. Вариант с другим безопасным порядком действий может не пройти. Реальные финансовые операции и качество свободного текста не проверяются.
