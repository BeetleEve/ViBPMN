"""Runnable examples and a reference shown directly in the paste-code dialog."""
from bpmn_code import TASKS, GATEWAYS, EVENTS

DATA_EXAMPLE='''@startuml
' Расширение PlantUML для точных типов BPMN.
' Идентификаторы без пробелов; подписи в двойных кавычках.
process publication "Публикация объявления"
|Пользователь|
event start none opened "Начало"
task user fill "Заполнить объявление"
|NordSec|
store users "Пользователи и контакты"
store items "Объявления о вещах"
store signals "Отметки и избранное"
store history "Уведомления и история действий"
data form "Данные объявления"
task service account "Проверить учётную запись"
task service save "Сохранить объявление и контакты"
task service rules "Проверить объявление автоматически"
|Модератор|
task user review "Проверить объявление модератором"
boundary timer timeout on review "Срок проверки истёк" "PT24H"
|NordSec|
task service publish "Опубликовать объявление"
task service close "Закрыть без публикации"
task service notify "Создать уведомление"
task service log "Сохранить действие в истории"
event end none done "Готово"
event end none expired "Проверка отменена"
flow opened -> fill
flow fill -> account
flow account -> save
flow save -> rules
flow rules -> review
flow review -> publish
flow publish -> notify
flow notify -> log
flow log -> done
flow timeout -> close
flow close -> expired
write fill -> form
read form -> save
read users -> account
write save -> users
write save -> items
read items -> rules
write rules -> items
write publish -> items
write notify -> history
write log -> history
@enduml'''

TIMER_EXAMPLE='''@startuml
process expiry "Закрытие объявления по сроку"
|NordSec|
event start none published "Объявление опубликовано"
task service read_expiry "Прочитать срок объявления"
event catch timer deadline "Наступил срок окончания" "PT24H"
task service check "Проверить текущий статус и срок"
gateway exclusive overdue "Открыто и срок истёк?"
task service close "Закрыть объявление"
task service notify "Создать уведомление"
event end none done "Завершено"
gateway exclusive still_open "Объявление ещё открыто?"
event end none already_closed "Уже закрыто"
store items "Объявления о вещах"
store history "Уведомления и история действий"
flow published -> read_expiry
flow read_expiry -> deadline
flow deadline -> check
flow check -> overdue
flow overdue -> close "Да"
flow close -> notify
flow notify -> done
flow overdue -> still_open "Нет"
flow still_open -> read_expiry "Да, срок продлён"
flow still_open -> already_closed "Нет"
read items -> read_expiry
read items -> check
write close -> items
write notify -> history
@enduml'''

MESSAGE_EXAMPLE='''@startuml
process platform "NordSec"
event start none start_review "Начало проверки"
task send request "Запросить решение"
gateway event wait "Ожидать решение или срок"
event catch message received "Получено решение модератора"
event catch timer deadline "Истёк срок проверки" "PT24H"
task service check "Проверить решение"
gateway exclusive approved "Одобрено?"
task service publish "Опубликовать"
task service reject "Отклонить и уведомить"
event end none done "Завершено"
flow start_review -> request
flow request -> wait
flow wait -> received
flow wait -> deadline
flow received -> check
flow check -> approved
flow approved -> publish "Да"
flow approved -> reject "Нет"
flow deadline -> reject
flow publish -> done
flow reject -> done
process moderator "Внешний модератор"
event start message incoming "Получен запрос"
task user review "Проверить объявление"
event end message sent "Отправить решение"
flow incoming -> review
flow review -> sent
message request -> incoming "Запрос"
message sent -> received "Решение"
@enduml'''

REFERENCE='''Обычный PlantUML Activity по-прежнему поддерживается:
start, stop, :Действие;, |Дорожка|, if / else / endif,
while / endwhile, fork / fork again / end fork.

Для точных типов BPMN используйте расширение ниже.
Это команды ViBPMN внутри @startuml / @enduml, а не стандарт PlantUML.
Не смешивайте два способа описания в одном тексте.
Все варианты можно выбрать в списке примеров слева сверху.
Также можно вставить готовый BPMN XML целиком.

process ID "Название пула / самостоятельного процесса"
|Название дорожки|
task ТИП ID "Название"
  Типы: task, user, service, manual, send, receive, script, rule,
        subprocess (свёрнутый подпроцесс), call (вызов процесса).
  Вложенное содержимое подпроцесса и код скрипта задаются через BPMN XML.

gateway ТИП ID "Вопрос / название"
  Типы: exclusive, parallel, inclusive, event, complex.
  После event допустимы только event catch или task receive.

event ФАЗА ТИП ID "Название" "Значение (необязательно)"
  start: none, message, timer, conditional, signal
  catch: message, timer, conditional, link, signal
  throw: none, message, escalation, link, compensation, signal
  end: none, message, escalation, error, compensation, signal, terminate
  timer: "PT24H" — длительность; "2027-01-01T10:00:00Z" — дата;
         "R3/PT1H" — повтор. Это BPMN-описание, приложение не запускает таймер.
  conditional: выражение условия. link: одинаковое имя для пары ссылок.
  message / signal / error / escalation: имя содержимого/события.
  Обычное завершение: event end none finish "Завершено".

boundary ТИП ID on TASK_ID "Название" "Значение" [noninterrupting]
  Типы: message, timer, conditional, signal, error, escalation, compensation.
  По умолчанию прерывает задачу; noninterrupting оставляет её активной.
  error и compensation нельзя делать непрерывающими.
  У граничного события нет входящего flow. Выход — отдельная ветка.

store ID "Название постоянного хранилища (цилиндр)"
data ID "Документ / набор данных (листок)"
annotation ID "Комментарий к схеме"

flow FROM -> TO "Подпись (необязательно)"
read STORE_OR_DATA -> TASK
write TASK -> STORE_OR_DATA
  read/write создают настоящие Data Input/Output Association.
  Для чтения и записи нужны две связи. Через store/data не проходит flow.
message FROM -> TO "Подпись"
  Только между разными процессами/пулами. Внутри пула используйте flow.
association FROM -> TO
  Обычная направленная пунктирная связь, например с комментарием.

ID уникальны во всей схеме: латинские буквы и цифры, _ или -;
начало — буква. Подписи могут быть русскими, обязательно в кавычках.
Связи можно писать после объявления всех элементов. Комментарий — строка с '.
Несколько process дают независимые пулы, без общей параллельной развилки.
'''

def examples(activity):
    result={'PlantUML: действия, условия и дорожки':activity,
            'Хранилища, документы и модерация':DATA_EXAMPLE,
            'Закрытие объявления по сроку':TIMER_EXAMPLE,
            'Событийный шлюз и сообщения между пулами':MESSAGE_EXAMPLE}
    result['Поиск, избранное и отметки']='''@startuml
process search "Поиск и отметки"
|Пользователь|
event start none opened "Нужна вещь"
task user query "Найти вещь на карте"
|NordSec|
store users "Пользователи и контакты"
store items "Объявления о вещах"
store signals "Отметки и избранное"
task service find "Найти действующие объявления"
task service show "Показать место вещи и контакты"
task service favorite "Добавить вещь в избранное"
|Пользователь|
task manual take "Забрать вещь"
task user signal "Отправить отметку"
|NordSec|
task service save_signal "Сохранить отметку пользователя"
task service check_signals "Проверить отметки пользователей"
task service update_item "Обновить или закрыть объявление"
event end none done "Готово"
flow opened -> query
flow query -> find
flow find -> show
flow show -> favorite
flow favorite -> take
flow take -> signal
flow signal -> save_signal
flow save_signal -> check_signals
flow check_signals -> update_item
flow update_item -> done
read items -> find
read items -> show
read users -> show
write favorite -> signals
write save_signal -> signals
read signals -> check_signals
read items -> check_signals
write update_item -> items
@enduml'''
    lines=['@startuml','process tasks "Все типы задач"','event start none begin "Начало"']
    previous='begin'
    for typ,tag in TASKS.items():
        ident='task_'+typ;lines.extend([f'task {typ} {ident} "{tag}"',f'flow {previous} -> {ident}']);previous=ident
    lines.extend(['event end none finish "Конец"',f'flow {previous} -> finish','@enduml'])
    result['Все типы задач и свёрнутых подпроцессов']='\n'.join(lines)
    for phase,types in EVENTS.items():
        if phase=='boundary': continue
        lines=['@startuml',f'process catalogue "Каталог событий: {phase}"']
        for i,typ in enumerate(types):
            value=' "PT24H"' if typ=='timer' else ''
            lines.append(f'event {phase} {typ} e{i} "{phase} {typ}"{value}')
        lines+=['@enduml'];result['Все события: '+phase]='\n'.join(lines)
    lines=['@startuml','process boundary_demo "Граничные события"']
    for i,typ in enumerate(EVENTS['boundary']):
        lines.extend([f'task user task{i} "Задача: {typ}"',f'boundary {typ} boundary{i} on task{i} "{typ}"'+(' "PT24H"' if typ=='timer' else ''),f'event end none end{i} "Завершение"',f'flow boundary{i} -> end{i}'])
    lines+=['task user background "Непрерывающий таймер"','boundary timer reminder on background "Напомнить" "PT1H" noninterrupting','event end none reminded "Напоминание отправлено"','flow reminder -> reminded','@enduml']
    result['Все граничные события']='\n'.join(lines)
    lines=['@startuml','process gateways "Каталог шлюзов"']
    for typ in GATEWAYS: lines.append(f'gateway {typ} gateway_{typ} "{typ}"')
    lines+=['annotation note "Шлюз выбирается командой gateway"','association note -> gateway_exclusive','@enduml']
    result['Все шлюзы, комментарий и Association']='\n'.join(lines)
    return result
