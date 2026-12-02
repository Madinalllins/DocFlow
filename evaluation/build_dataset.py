# Each row is a manually authored topic family: two candidate headings and four distinct queries.
# Families 0..24 are development; 25..49 are held out. All candidate headings are a fixed retrieval collection.
TOPICS = r'''
backup|Резервное копирование архивов|Archive backup policy|Создание запасной копии документов|Сохранение архива на случай утраты|How to back up document archives|Maintaining a recoverable archive copy
restore|Восстановление архива из копии|Restoring archived data|Возврат документов после потери|Развёртывание ранее сохранённого архива|Recover lost archive documents|Restoring files from backup media
retention|Сроки хранения журналов|Log retention periods|Когда удалять старые записи событий|Длительность сохранения логов|How long are event records kept|Expiry policy for historical logs
encryption|Шифрование данных на диске|Encryption of data at rest|Защита файлов криптографией в хранилище|Зашифрованное хранение документов|Protecting stored files with encryption|Cryptographic protection for disk data
rotation|Ротация ключей шифрования|Encryption key rotation|Плановая смена криптографических ключей|Обновление ключевого материала|Replacing encryption keys periodically|Cryptographic key renewal schedule
authentication|Проверка подлинности пользователя|User authentication|Подтверждение личности при входе|Проверка учётных данных пользователя|Verifying who is signing in|Identity verification at login
authorization|Разграничение прав доступа|Access authorization|Какие действия разрешены пользователю|Разрешения на чтение и изменение файлов|Checking permission to edit documents|Controlling allowed user operations
revocation|Отзыв прав при увольнении|Access revocation on departure|Закрытие доступа ушедшему сотруднику|Блокировка полномочий после увольнения|Removing access when staff leave|Deprovisioning a departed employee
sessions|Завершение неактивных сеансов|Idle session expiry|Выход из системы после простоя|Таймаут сессии без действий|Signing out inactive sessions|Session timeout after inactivity
password|Политика паролей|Password requirements|Требования к секретной фразе входа|Правила сложности пользовательского пароля|Rules for login password strength|Required properties of account passwords
firewall|Фильтрация трафика межсетевым экраном|Firewall traffic filtering|Блокировка сетевых соединений по правилам|Правила разрешения пакетов на фаерволе|Allowing network traffic through a firewall|Packet filtering rules at the network boundary
dns|Разрешение доменных имён|Domain name resolution|Преобразование имени узла в сетевой адрес|Поиск адреса сервера по домену|Looking up an IP address by hostname|Resolving server names to addresses
routing|Маршрутизация сетевых пакетов|Network packet routing|Выбор пути передачи IP-пакетов|Определение следующего сетевого узла|Selecting the next hop for packets|How network packets choose a route
vpn|Защищённый удалённый туннель|VPN remote access tunnel|Подключение к сети через шифрованный туннель|Виртуальная частная сеть для удалённой работы|Encrypted tunnel for remote network access|Connecting remotely through a private tunnel
tls|Проверка сертификата сервера|Server TLS certificate validation|Контроль подлинности HTTPS-сертификата|Проверка цепочки доверия сервера|Validating a server certificate chain|Checking trust before an encrypted web connection
loadbalance|Распределение входящих запросов|Incoming request load balancing|Направление обращений между серверами|Балансировка клиентской нагрузки|Distributing client requests across servers|Routing incoming traffic among service instances
ratelimit|Ограничение частоты запросов|Request rate limiting|Лимит обращений клиента за минуту|Защита API от слишком частых вызовов|Limiting requests per client per minute|Throttling excessive API traffic
retry|Повтор сетевого запроса при сбое|Retrying failed network requests|Повторная попытка после временной сетевой ошибки|Возобновление запроса после таймаута|Retrying a timed out HTTP request|Repeating a request after a temporary failure
idempotency|Идемпотентность повторных операций|Idempotent operation handling|Предотвращение повторного эффекта запроса|Безопасное повторение одной операции|Avoiding duplicate effects when a request repeats|Making repeated operations safe
queue|Очередь фоновых заданий|Background job queue|Ожидающие выполнения задачи сервера|Постановка работы в очередь обработчика|Scheduling pending background work|Queueing jobs before worker execution
cache|Кеширование ответов сервиса|Service response caching|Повторное использование сохранённых ответов|Хранение результата для следующего запроса|Reusing a previously computed response|Caching service output for later requests
replication|Репликация базы данных|Database replication|Синхронизация копий базы на узлах|Передача изменений между репликами|Synchronizing database copies on servers|Propagating database updates to replicas
transaction|Атомарные транзакции базы данных|Atomic database transactions|Фиксация группы изменений целиком|Откат незавершённых операций в БД|Committing a group of changes atomically|Rolling back incomplete database work
index|Индексы для ускорения SQL-поиска|SQL query indexing|Ускорение выборки строк по ключу|Поисковый индекс реляционной таблицы|Speeding up row lookups with a database index|Indexing a table for faster SQL filters
storage|Контроль свободного места на диске|Disk space monitoring|Проверка остатка ёмкости хранилища|Предупреждение о заполнении диска|Monitoring remaining disk capacity|Alerting when storage space runs low
calibration|Калибровка датчика температуры|Temperature sensor calibration|Настройка точности термодатчика по эталону|Сверка измерителя температуры с образцом|Calibrating a thermal probe against a reference|Adjusting temperature sensor accuracy
pressure|Поверка манометра|Pressure gauge verification|Проверка точности прибора давления|Сравнение показаний манометра с эталоном|Verifying a pressure meter reading|Checking pressure gauge measurement accuracy
vibration|Диагностика вибрации подшипника|Bearing vibration diagnostics|Поиск износа подшипника по колебаниям|Вибрационный контроль опорного узла|Detecting bearing wear from vibration|Analyzing oscillations in a bearing assembly
lubrication|Смазка подвижных механизмов|Lubricating moving mechanisms|Нанесение смазочного материала на узлы|Обслуживание трущихся деталей|Applying lubricant to moving parts|Lubrication maintenance for friction surfaces
lockout|Блокировка питания перед ремонтом|Energy isolation before maintenance|Отключение и запирание источника энергии|Защита от пуска во время ремонта|Isolating power before equipment repair|Preventing accidental startup during maintenance
ppe|Средства индивидуальной защиты оператора|Operator personal protective equipment|Обязательная защитная экипировка работника|Выбор каски и защитных очков|Required protective gear for operators|Selecting personal safety equipment for work
fire|Порядок действий при пожаре|Fire emergency procedure|Действия сотрудника при возгорании|Пожарная тревога и первичные меры|What to do when a fire starts|Initial response to a fire alarm
evacuation|Эвакуация персонала из здания|Building evacuation procedure|Выход сотрудников к месту сбора|Организованное покидание здания|Moving personnel to the assembly point|Leaving the building during an emergency
firstaid|Первая помощь пострадавшему|First aid for an injured person|Начальная помощь человеку до приезда врача|Доврачебные действия при травме|Immediate care before medical staff arrive|Providing initial aid after an injury
waste|Утилизация электронных компонентов|Electronic component disposal|Передача неисправных плат на переработку|Сбор отходов электронной аппаратуры|Recycling discarded circuit boards|Disposing of electronic equipment waste
acceptance|Приёмочные испытания оборудования|Equipment acceptance testing|Проверка устройства перед вводом в эксплуатацию|Испытания поставленного оборудования при приёмке|Testing delivered equipment before acceptance|Commissioning acceptance checks for a new device
inventory|Инвентаризация оборудования|Equipment inventory reconciliation|Сверка фактических устройств с учётным перечнем|Пересчёт и учёт технических активов|Reconciling physical devices with the asset register|Counting equipment during an inventory audit
procurement|Закупка запасных частей|Spare parts procurement|Заказ комплектующих для ремонта|Приобретение сменных деталей|Ordering replacement components for repairs|Purchasing maintenance spare parts
warranty|Гарантийное обращение поставщику|Supplier warranty claim|Возврат неисправного изделия по гарантии|Подача претензии о гарантийном ремонте|Requesting repair under the supplier warranty|Submitting a warranty claim for faulty equipment
version|Версионирование технических документов|Technical document version control|Учёт редакций эксплуатационной инструкции|Отслеживание изменений версий руководства|Tracking revisions of an operating manual|Version management for technical instructions
approval|Согласование изменений документа|Document change approval|Утверждение новой редакции инструкции|Проверка правок согласующим лицом|Approving a revised technical instruction|Reviewing document changes before authorization
trace|Прослеживаемость требований|Requirements traceability|Связь требования с проверяющим тестом|Отслеживание происхождения технического требования|Linking a requirement to its verification test|Tracing a specification item to its source
unit|Модульное тестирование программы|Software unit testing|Проверка отдельной функции изолированно|Тестирование небольшого модуля без зависимостей|Testing an individual function in isolation|Verifying one software component with unit tests
integration|Интеграционное тестирование компонентов|Component integration testing|Проверка взаимодействия модулей приложения|Совместный тест подсистем через интерфейсы|Testing communication between software modules|Verifying subsystem interfaces together
regression|Регрессионная проверка после обновления|Regression testing after changes|Поиск поломок прежних функций после правок|Повтор прежних тестов новой версии|Checking existing features after a software update|Rerunning checks to detect regressions
release|Выпуск новой версии приложения|Application release procedure|Публикация подготовленной сборки программы|Развёртывание очередного релиза|Publishing a prepared software build|Deploying a new application release
rollback|Откат неудачного обновления|Rolling back a failed deployment|Возврат предыдущей версии после сбоя релиза|Отмена неисправного развёртывания|Returning to the previous application version|Undoing a faulty software deployment
incident|Регистрация и разбор инцидентов|Incident reporting and analysis|Оформление записи о техническом происшествии|Исследование причин отказа после инцидента|Recording and investigating a technical incident|Post-incident analysis of a service failure
sla|Контроль времени восстановления сервиса|Service restoration time objectives|Проверка соблюдения срока устранения отказа|Целевое время возврата услуги в работу|Measuring compliance with restoration deadlines|Target time for restoring a failed service
training|Обучение оператора работе с системой|Operator system training|Подготовка сотрудника к использованию приложения|Практическое освоение рабочего интерфейса|Teaching staff to operate the application|Hands-on training for system operators
'''

UNKNOWN = [
 ('dev', 'Расписание футбольного чемпионата', 'out_of_domain'),
 ('dev', 'Рецепт яблочного пирога', 'out_of_domain'),
 ('dev', 'Booking concert tickets online', 'out_of_domain'),
 ('dev', 'Migratory bird population survey', 'out_of_domain'),
 ('dev', 'Параметры', 'ambiguous'),
 ('dev', 'Общие положения', 'ambiguous'),
 ('dev', 'Settings overview', 'ambiguous'),
 ('dev', 'Резервирование места в зрительном зале', 'hard_negative'),
 ('dev', 'Ключ к разгадке литературной загадки', 'hard_negative'),
 ('dev', 'Маршрут экскурсии по музею', 'hard_negative'),
 ('test', 'Фотосинтез у водорослей', 'out_of_domain'),
 ('test', 'Составление музыкальной партитуры', 'out_of_domain'),
 ('test', 'Bread dough fermentation recipe', 'out_of_domain'),
 ('test', 'Telescope survey of distant galaxies', 'out_of_domain'),
 ('test', 'Дополнительные сведения', 'ambiguous'),
 ('test', 'Описание процесса', 'ambiguous'),
 ('test', 'Other information', 'ambiguous'),
 ('test', 'Выпуск пара из чайника', 'hard_negative'),
 ('test', 'Приёмка художественного произведения зрителем', 'hard_negative'),
 ('test', 'Обучение нейронной сети распознаванию картинок', 'hard_negative'),
]


def main():
    import json
    from pathlib import Path
    documents, queries = [], []
    for index, row in enumerate(TOPICS.strip().splitlines()):
        family, ru, en, *texts = row.split('|')
        split = 'dev' if index < 25 else 'test'
        relevant = [family + '_ru', family + '_en']
        documents.extend([{'id': relevant[0], 'family': family, 'text': ru}, {'id': relevant[1], 'family': family, 'text': en}])
        for i, text in enumerate(texts):
            queries.append({'id': f'{family}_{i}', 'family': family, 'split': split, 'text': text,
                            'relevant': relevant, 'category': ['paraphrase_ru', 'terminology_ru', 'english', 'english'][i]})
    for i, (split, text, category) in enumerate(UNKNOWN):
        queries.append({'id': f'unknown_{i}', 'family': f'unknown_{i}', 'split': split, 'text': text, 'relevant': [], 'category': category})
    out = Path(__file__).parent / 'data' / 'retrieval.json'
    out.write_text(json.dumps({'version': 1, 'seed': 17, 'documents': documents, 'queries': queries}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(len(documents), 'documents;', len(queries), 'queries')


if __name__ == '__main__':
    main()
