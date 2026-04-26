# Структура репозитория

```
├── marzban_node/               # Конфигурация ноды (VPN-сервер для клиентов)
│   ├── blocker/                # Модуль выявления и блокировки нарушителей
│   ├── ndpi/                   # Модуль глубокой инспекции пакетов (nDPI)
│   ├── .env                    # Переменные окружения ноды
│   ├── cron.txt                # Задачи планировщика (обновление geo-файлов)
│   └── docker-compose.yml      # Описание контейнеров ноды
└── marzban_panel/              # Конфигурация основной панели управления
    ├── haproxy/                # Балансировщик нагрузки и точка входа для клиентов
    ├── html/                   # Кастомные страницы (заглушка, страница подписки)
    ├── marzban/                # Данные панели (БД, сертификаты, конфиги xray)
    ├── nginx/                  # Веб-сервер заглушки на корневом пути
    ├── webhook/                # Обработчик событий панели и email-уведомлений
    ├── .env                    # Переменные окружения панели
    ├── cron.txt                # Задачи планировщика (обновление geo-файлов)
    ├── docker-compose.yml      # Описание контейнеров панели
    └── remarks.txt             # Заметки и пояснения
```

# Настройка панели управления

## Настройка пользователя

Создаётся отдельный непривилегированный пользователь. Root-доступ блокируется для безопасности сервера.

### Создание нового пользователя

```bash
adduser <username>
```

### Добавление в группу sudo

```bash
usermod -aG sudo <username>
```

### Проверка прав sudo

```bash
su - <username>
id <username>
exit
```

### Блокирование root пользователя и его пароля

```bash
passwd -l <username>
usermod -L <username>
usermod -s /sbin/nologin <username>
passwd -S <username>
```

## Настройка SSH

Доступ только по ключу — вход по паролю и root-логин отключены.

### Добавление SSH ключа

```bash
mkdir -p /home/<username>/.ssh
echo "ПУБЛИЧНЫЙ_SSH_КЛЮЧ" > /home/<username>/.ssh/authorized_keys
chmod 700 /home/<username>/.ssh
chmod 600 /home/<username>/.ssh/authorized_keys
chown -R <username>:<username> /home/<username>/.ssh
```

### Настройка SSH демона

```bash
vim /etc/ssh/sshd_config
```

Добавить в конец файла следующие настройки:

```
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
AllowUsers <username>
```

### Проверка конфигурации (опционально)

```bash
sshd -t
```

### Применение изменений

```bash
systemctl restart ssh
systemctl status ssh
```

### Проверка подключения

Перед закрытием текущей сессии убедитесь что подключение по ключу работает:

```bash
ssh <username>@<ip_address>
```

## Первичная настройка межсетевого экрана

Открываются только необходимые порты. HAProxy принимает VPN-трафик на 400/401 и проксирует на ноды.

### Установка утилиты для работы с межсетевым экраном

```bash
sudo apt update
sudo apt install ufw
```

### Разрешение подключения по SSH

```bash
sudo ufw allow OpenSSH
sudo ufw status
```

### Разрешение необходимых портов

```bash
sudo ufw allow 443/tcp
sudo ufw allow 80/tcp
sudo ufw allow 400/tcp
sudo ufw allow 401/tcp
sudo ufw enable
sudo ufw status
```

## Создание SSL сертификатов

Для корректной работы панели управления обязательно получить домен и привязать к поддомену сетевой адрес сервера.

### Установка утилит

```bash
sudo apt update
sudo apt install curl socat
```

```bash
sudo curl https://get.acme.sh | sh -s email=<email>
```

### Создание директории для сертификата

```bash
sudo mkdir -p /home/<username>/vpn/marzban/certs
```

### Создание сертификата

```bash
sudo ~/.acme.sh/acme.sh --register-account -m <email>
sudo ~/.acme.sh/acme.sh --set-default-ca --force --server letsencrypt \
  --issue --standalone -d <subdomain>.<domain> \
  --key-file /home/<username>/vpn/marzban/certs/<subdomain>.<domain>.cer.key \
  --fullchain-file /home/<username>/vpn/marzban/certs/<subdomain>.<domain>.cer
```

## Установка Docker

```bash
sudo apt update
sudo apt install ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/<os>/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/<os>
Suites: <$(lsb_release -cs)>
Components: stable
Signed-By: /etc/apt/keyrings/docker.asc
EOF

sudo apt update
sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl start docker
sudo systemctl enable docker
```

## Настройка панели управления Marzban

Панель работает на `127.0.0.1:8443` — снаружи недоступна напрямую, только через HAProxy.

### Создание директорий

```bash
mkdir vpn
cd vpn
mkdir -p marzban/log marzban/certs
touch marzban/log/access.log marzban/log/error.log
```

### Изменение конфигурационных файлов

В `.env` файле указать поддомен, порт панели, данные webhook и пути к шаблонам. Панель слушает на `127.0.0.1:8443` — SSL терминируется на HAProxy, сертификат к панели не прикрепляется:

```
UVICORN_HOST="127.0.0.1"
UVICORN_PORT=8443
XRAY_JSON="/var/lib/marzban/xray_config.json"
XRAY_SUBSCRIPTION_URL_PREFIX="https://<domain>"
XRAY_ASSETS_PATH="/usr/local/share/xray"
SQLALCHEMY_DATABASE_URL="sqlite:////var/lib/marzban/db.sqlite3"
HOME_PAGE_TEMPLATE="custom/index.html"
WEBHOOK_ADDRESS="http://127.0.0.1:9000/webhook"
WEBHOOK_SECRET=<webhook_secret>
JOB_SEND_NOTIFICATIONS_INTERVAL=30
SUBSCRIPTION_PAGE_TEMPLATE="subscription/index.html"
DASHBOARD_PATH="/<secret_path>/"
```

## Настройка веб-сервера nginx (заглушка)

Nginx отдаёт заглушку на корневом пути `/` — скрывает факт наличия панели от случайных посетителей. Слушает только на localhost, снаружи недоступен напрямую.

### Создание директорий

```bash
cd ~/vpn
mkdir -p nginx/log
```

## Настройка балансировщика HAProxy

HAProxy — единая точка входа для всего трафика. Терминирует SSL, роутит запросы к панели и заглушке, балансирует VPN-трафик по нодам. PROXY Protocol передаёт реальный IP клиента на ноды для корректной работы blocker.

Настраивается при наличии уже полностью настроенной ноды.

### Подготовка сертификата для HAProxy

HAProxy требует объединённый файл из сертификата и ключа:

```bash
cat ./marzban/certs/<domain>.cer \
    ./marzban/certs/<domain>.cer.key \
    > ./haproxy/site.pem
chmod 600 ./haproxy/site.pem
```

## Настройка webhook панели управления Marzban

Предварительно настроить полностью сервис Unisender для работы с отправкой писем на почту (выполняется с полученным доменом и поддоменом).

В `webhook/.env` файле указать поддомен, данные авторизации для админа, данные webhook и данные из сервиса Unisender:

```
MARZBAN_API_URL=https://<domain>/api
MARZBAN_ADMIN_USERNAME=<admin_username>
MARZBAN_ADMIN_PASSWORD=<admin_password>
WEBHOOK_SECRET=<webhook_secret>
UNISENDER_API_KEY=<api_key>
UNISENDER_FROM_EMAIL=<email>
UNISENDER_FROM_NAME=<n>
BLOCKER_LOGS=/data/webhook.log
```

## Конфигурация обновления geo-файлов

Geo-файлы содержат базы данных IP-адресов и доменов по странам — используются xray для маршрутизации трафика. Добавить в crontab автоматическое обновление файлов каждые n часов:

```bash
0 */<n> * * * /usr/bin/curl -o /home/<username>/vpn/marzban/rusgeoip.dat \
  https://raw.githubusercontent.com/runetfreedom/russia-v2ray-rules-dat/release/geoip.dat && \
  /usr/bin/curl -o /home/<username>/vpn/marzban/rusgeosite.dat \
  https://raw.githubusercontent.com/runetfreedom/russia-v2ray-rules-dat/release/geosite.dat
```

# Запуск части программного средства на панели управления

## Запуск

```bash
cd ~/vpn
sudo docker compose up -d
```

## Проверка

```bash
sudo docker compose ps
sudo docker logs marzban_panel --tail 20
sudo docker logs haproxy --tail 20
sudo docker logs webhook --tail 20
```

## Создание пользователя с правами администратора

```bash
sudo docker exec marzban_panel marzban-cli.py admin create
```

## Проверка доступности панели

```bash
# Панель отвечает напрямую
curl http://127.0.0.1:8443

# Через HAProxy по домену
curl -v https://<domain>/<secret_path>/

# Редирект http → https
curl -v http://<domain>/
```

# Настройка ноды

## Настройка пользователя

Создаётся отдельный непривилегированный пользователь. Root-доступ блокируется для безопасности сервера.

### Создание нового пользователя

```bash
adduser <username>
```

### Добавление в группу sudo

```bash
usermod -aG sudo <username>
```

### Проверка прав sudo

```bash
su - <username>
id <username>
exit
```

### Блокирование root пользователя и его пароля

```bash
passwd -l <username>
usermod -L <username>
usermod -s /sbin/nologin <username>
passwd -S <username>
```

## Настройка SSH

Доступ только по ключу — вход по паролю и root-логин отключены.

### Добавление SSH ключа

```bash
mkdir -p /home/<username>/.ssh
echo "ПУБЛИЧНЫЙ_SSH_КЛЮЧ" > /home/<username>/.ssh/authorized_keys
chmod 700 /home/<username>/.ssh
chmod 600 /home/<username>/.ssh/authorized_keys
chown -R <username>:<username> /home/<username>/.ssh
```

### Настройка SSH демона

```bash
vim /etc/ssh/sshd_config
```

Добавить в конец файла следующие настройки:

```
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
AllowUsers <username>
```

### Проверка конфигурации (опционально)

```bash
sshd -t
```

### Применение изменений

```bash
systemctl restart ssh
systemctl status ssh
```

### Проверка подключения

Перед закрытием текущей сессии убедитесь что подключение по ключу работает:

```bash
ssh <username>@<ip_address>
```

## Первичная диагностика

Получение имени сетевого интерфейса. Понадобится при настройке nDPI — он захватывает трафик именно на этом интерфейсе.

```bash
ip a
```

## Настройка межсетевого экрана

### Установка утилиты для работы с межсетевым экраном

```bash
sudo apt update
sudo apt install ufw
```

### Разрешение подключения по SSH

```bash
sudo ufw allow OpenSSH
sudo ufw status
```

### Разрешение необходимых портов

Порты VPN-трафика открываются только для основного сервера — это необходимо для корректной работы PROXY Protocol. Прямые подключения клиентов к ноде не используются.

```bash
sudo ufw allow 62050/tcp
sudo ufw allow 62051/tcp
sudo ufw allow from <ip_panel> to any port 400
sudo ufw allow from <ip_panel> to any port 401

sudo ufw enable
sudo ufw status
```

## Установка Docker

```bash
sudo apt update
sudo apt install ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/<os>/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/<os>
Suites: <$(lsb_release -cs)>
Components: stable
Signed-By: /etc/apt/keyrings/docker.asc
EOF

sudo apt update
sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl start docker
sudo systemctl enable docker
```

## Настройка nDPI

nDPI анализирует трафик на сетевом интерфейсе ноды и определяет используемые протоколы (YouTube, BitTorrent и др.). Результаты сохраняются в JSON-логи и читаются blocker.

### Создание директорий

```bash
mkdir vpn
cd vpn
mkdir ndpi_logs
```

### Изменение сетевого интерфейса

В скрипте запуска nDPI заменить интерфейс на актуальный (из раздела «Первичная диагностика»):

```bash
sed -i 's/-i ens3/-i <интерфейс>/' ~/vpn/ndpi/start.sh
```

## Настройка Marzban ноды

Marzban-node принимает VPN-подключения пользователей и управляется основной панелью через порт 62050.

### Создание директорий

```bash
mkdir -p marzban/log marzban/certs
touch marzban/log/access.log marzban/log/error.log
```

### Получение сертификата панели

В веб-интерфейсе панели перейти в `Settings → Nodes → Add New Marzban Node` и нажать **Show Certificate**. Скопировать текст сертификата и вставить в файл на ноде:

```bash
vim ~/vpn/marzban/certs/ssl_client_cert.pem
```

## Настройка блокировщика

Blocker сопоставляет IP из логов nDPI с пользователями из логов xray и применяет политику блокировки через API панели. На ноде запускается без webhook-обработчика — email-уведомления отправляет основной сервер.

### Создание директорий

```bash
mkdir blocker_data
```

### Изменение файлов

В `.env` файле указать поддомен и данные администратора панели:

```
NDPI_LOG_DIR=/ndpi_logs
MARZBAN_LOG_PATH=/marzban_logs/access.log
MARZBAN_API_URL=https://<domain>/api
MARZBAN_ADMIN_USERNAME=<admin_username>
MARZBAN_ADMIN_PASSWORD=<admin_password>
CHECK_INTERVAL=150
STATE_FILE=state.json
BLOCKED_USERS_FILE=/data/active_blocks.txt
BLOCKER_LOGS=/data/blocker.log
BLOCKED_HISTORY=/data/blocked_history.log
DETECTION_TARGET=detection_target.json
BLOCKER_POLICY=policy_config.yml
```

В скрипте запуска указать поддомен:

```bash
if curl -s -k "https://<domain>" > /dev/null 2>&1; then
```

## Конфигурация обновления geo-файлов

Geo-файлы содержат базы данных IP-адресов и доменов по странам — используются xray для маршрутизации трафика. Добавить в crontab автоматическое обновление файлов каждые n часов:

```bash
0 */<n> * * * /usr/bin/curl -o /home/<username>/vpn/marzban/rusgeoip.dat \
  https://raw.githubusercontent.com/runetfreedom/russia-v2ray-rules-dat/release/geoip.dat && \
  /usr/bin/curl -o /home/<username>/vpn/marzban/rusgeosite.dat \
  https://raw.githubusercontent.com/runetfreedom/russia-v2ray-rules-dat/release/geosite.dat
```

# Запуск части программного средства на ноде

## Запуск

```bash
cd ~/vpn
sudo docker compose up -d
```

## Проверка

```bash
sudo docker compose ps
sudo docker logs marzban-node --tail 20
sudo docker logs ndpi_monitor --tail 20
sudo docker logs blocker --tail 20
```

## Проверка доступности ноды

```bash
# Нода принимает подключения от панели
curl http://127.0.0.1:62050

# Xray слушает VPN-порты
sudo ss -tlnp | grep -E ':400|:401|:62050|:62051'
```

## Добавление ноды в панель управления

В веб-интерфейсе панели перейти в `Settings → Nodes → Add Node` и заполнить:

```
Name:      MarzNode<node_number>
Address:   <ip_node>
Port:      62050
API Port:  62051
```

## Добавление ноды в HAProxy на основном сервере

В файле `~/vpn/haproxy/haproxy.cfg` добавить сервер в backends. Параметр `send-proxy` передаёт реальный IP клиента на ноду. Health check выполняется на порт 62050, а не на 400/401.

# Настройка split tunneling для клиентов

Российские сайты должны открываться напрямую, минуя VPN. Настройка зависит от клиентского приложения.

## Таблица клиентов

| Клиент | Платформы | Способ |
|---|---|---|
| v2rayNG | Android | Импорт набора правил из буфера обмена |
| v2rayN | Windows, macOS, Linux | Автоматически через JSON подписку |
| v2RayTun | Android, iOS, Windows | Deeplink |
| Happ | Android, iOS, macOS, Windows, Linux, tvOS, Android TV | Deeplink |
| Streisand | Android, iOS, macOS, Windows | Deeplink |
| Shadowrocket | iOS | Импорт .conf файла |
| Clash Verge Rev | Windows, macOS, Linux | Импорт .yml файла через Profiles |
| FlClash | Android, Windows, macOS, Linux | Импорт .yml файла через Profiles |
| Karing | Android, iOS, macOS, Windows, Linux, tvOS | Импорт .yml файла через подписку |
| Hiddify | Android, iOS, macOS, Windows, Linux |  Не поддерживается |

## v2rayNG (Android)

`Routing Settings → ⋮ → Import ruleset from clipboard`

Скопировать в буфер обмена и импортировать:

```json
[{"type":"field","ip":["geoip:private"],"outboundTag":"direct","enabled":true,"locked":false,"remarks":"Приватные сети напрямую"},{"type":"field","domain":["domain:tbank.ru","domain:tinkoff.ru","domain:sberbank.ru","domain:raiffeisen.ru","domain:gazprombank.ru","domain:open.ru","domain:psbank.ru","domain:sovcombank.ru","domain:sber.ru","domain:vtb.ru","domain:alfabank.ru","domain:2gis.com","domain:2gis.ru","domain:gosuslugi.ru","domain:yandex.ru","domain:yandex.net","domain:ya.ru","domain:mail.ru","domain:mycdn.me","domain:imgsmail.ru","domain:ozon.ru","domain:ozonbank.ru","domain:wildberries.ru","domain:wb.ru","domain:wbstatic.net","domain:avito.ru","domain:avito.st","vk.com","vk.ru","vk.me","vkgo.app","vklive.app","vkcache.com","geosite:category-ru","regexp:.*\\.ru$","regexp:.*\\.su$"],"outboundTag":"direct","enabled":true,"locked":false,"remarks":"RU домены напрямую"},{"type":"field","ip":["geoip:ru"],"outboundTag":"direct","enabled":true,"locked":false,"remarks":"RU IP напрямую"}]
```

## v2rayN (Windows / macOS / Linux)

Шаблон клиентского конфига с правилами маршрутизации уже настроен на основном сервере в файле `~/vpn/marzban/templates/v2ray/default.json`. При обновлении подписки правила применяются автоматически.

В `.env` основного сервера должны быть указаны:

```
USE_CUSTOM_JSON_DEFAULT=True
USE_CUSTOM_JSON_FOR_V2RAYNG=True
V2RAY_SUBSCRIPTION_TEMPLATE=v2ray/default.json
```

## v2RayTun (Android / iOS / Windows)

```
v2raytun://open-traffic-rules?id=eyJkb21haW5TdHJhdGVneSI6IklQSWZOb25NYXRjaCIsImRvbWFpbk1hdGNoZXIiOiJoeWJyaWQiLCJydWxlcyI6W3sidHlwZSI6ImZpZWxkIiwiaXAiOlsiZ2VvaXA6cHJpdmF0ZSJdLCJvdXRib3VuZFRhZyI6ImRpcmVjdCJ9LHsidHlwZSI6ImZpZWxkIiwiZG9tYWluIjpbImRvbWFpbjp0YmFuay5ydSIsImRvbWFpbjp0aW5rb2ZmLnJ1IiwiZG9tYWluOnNiZXJiYW5rLnJ1IiwiZG9tYWluOnJhaWZmZWlzZW4ucnUiLCJkb21haW46Z2F6cHJvbWJhbmsucnUiLCJkb21haW46b3Blbi5ydSIsImRvbWFpbjpwc2JhbmsucnUiLCJkb21haW46c292Y29tYmFuay5ydSIsImRvbWFpbjpzYmVyLnJ1IiwiZG9tYWluOnZ0Yi5ydSIsImRvbWFpbjphbGZhYmFuay5ydSIsImRvbWFpbjoyZ2lzLmNvbSIsImRvbWFpbjoyZ2lzLnJ1IiwiZG9tYWluOmdvc3VzbHVnaS5ydSIsImRvbWFpbjp5YW5kZXgucnUiLCJkb21haW46eWFuZGV4Lm5ldCIsImRvbWFpbjp5YS5ydSIsImRvbWFpbjptYWlsLnJ1IiwiZG9tYWluOm15Y2RuLm1lIiwiZG9tYWluOmltZ3NtYWlsLnJ1IiwiZG9tYWluOm96b24ucnUiLCJkb21haW46b3pvbmJhbmsucnUiLCJkb21haW46d2lsZGJlcnJpZXMucnUiLCJkb21haW46d2IucnUiLCJkb21haW46d2JzdGF0aWMubmV0IiwiZG9tYWluOmF2aXRvLnJ1IiwiZG9tYWluOmF2aXRvLnN0IiwiZG9tYWluOmVkYS55YW5kZXgucnUiLCJkb21haW46bGF2a2EueWFuZGV4LnJ1IiwidmstYW5hbHl0aWNzLnJ1IiwidmstYXBwcy5jb20iLCJ2ay1hcHBzLnJ1IiwidmstY2RuLm1lIiwidmstY2RuLm5ldCIsInZrY2xvdWQtc3RhdGljLnJ1IiwidmstcG9ydGFsLm5ldCIsInZrLmNjIiwidmsuY29tIiwidmsuY29tcGFueSIsInZrLmRlc2lnbiIsInZrLmxpbmsiLCJ2ay5tZSIsInZrLnJ1IiwidmsudGVhbSIsInZrY2FjaGUuY29tIiwidmtnby5hcHAiLCJ2a2xpdmUuYXBwIiwiZ2Vvc2l0ZTpjYXRlZ29yeS1ydSIsInJlZ2V4cDouKlxcLnJ1JCIsInJlZ2V4cDouKlxcLnN1JCIsInJlZ2V4cDouKlxcLtGA0YQkIiwicmVnZXhwOi4qXFwueG4tLXAxYWkkIl0sIm91dGJvdW5kVGFnIjoiZGlyZWN0In0seyJ0eXBlIjoiZmllbGQiLCJpcCI6WyJnZW9pcDpydSJdLCJvdXRib3VuZFRhZyI6ImRpcmVjdCJ9XX0=
```

## Happ (Android / iOS / macOS / Windows / Linux / tvOS / Android TV)

В `.env` основного сервера добавить:

```
USE_CUSTOM_JSON_FOR_HAPP=True
```

Перезапустить панель:

```bash
sudo docker compose restart marzban_panel
```

Открыть ссылку на устройстве с установленным Happ:

```
happ://routing/onadd/eyJOYW1lIjoiU3BsaXRUdW5uZWxpbmcgUlUgRGlyZWN0IiwiR2xvYmFsUHJveHkiOiJ0cnVlIiwiUmVtb3RlRE5TVHlwZSI6IkRvSCIsIlJlbW90ZUROU0RvbWFpbiI6Imh0dHBzOi8vY2xvdWRmbGFyZS1kbnMuY29tL2Rucy1xdWVyeSIsIlJlbW90ZUROU0lQIjoiMS4xLjEuMSIsIkRvbWVzdGljRE5TVHlwZSI6IkRvSCIsIkRvbWVzdGljRE5TRG9tYWluIjoiaHR0cHM6Ly9kbnMuZ29vZ2xlL2Rucy1xdWVyeSIsIkRvbWVzdGljRE5TSVAiOiI4LjguOC44IiwiR2VvaXB1cmwiOiJodHRwczovL2dpdGh1Yi5jb20vTG95YWxzb2xkaWVyL3YycmF5LXJ1bGVzLWRhdC9yZWxlYXNlcy9sYXRlc3QvZG93bmxvYWQvZ2VvaXAuZGF0IiwiR2Vvc2l0ZXVybCI6Imh0dHBzOi8vZ2l0aHViLmNvbS9Mb3lhbHNvbGRpZXIvdjJyYXktcnVsZXMtZGF0L3JlbGVhc2VzL2xhdGVzdC9kb3dubG9hZC9nZW9zaXRlLmRhdCIsIkRuc0hvc3RzIjp7fSwiRGlyZWN0U2l0ZXMiOlsiZG9tYWluOnRiYW5rLnJ1IiwiZG9tYWluOnRpbmtvZmYucnUiLCJkb21haW46c2JlcmJhbmsucnUiLCJkb21haW46cmFpZmZlaXNlbi5ydSIsImRvbWFpbjpnYXpwcm9tYmFuay5ydSIsImRvbWFpbjpvcGVuLnJ1IiwiZG9tYWluOnBzYmFuay5ydSIsImRvbWFpbjpzb3Zjb21iYW5rLnJ1IiwiZG9tYWluOnNiZXIucnUiLCJkb21haW46dnRiLnJ1IiwiZG9tYWluOmFsZmFiYW5rLnJ1IiwiZG9tYWluOjJnaXMuY29tIiwiZG9tYWluOjJnaXMucnUiLCJkb21haW46Z29zdXNsdWdpLnJ1IiwiZG9tYWluOnlhbmRleC5ydSIsImRvbWFpbjp5YW5kZXgubmV0IiwiZG9tYWluOnlhLnJ1IiwiZG9tYWluOm1haWwucnUiLCJkb21haW46bXljZG4ubWUiLCJkb21haW46aW1nc21haWwucnUiLCJkb21haW46b3pvbi5ydSIsImRvbWFpbjpvem9uYmFuay5ydSIsImRvbWFpbjp3aWxkYmVycmllcy5ydSIsImRvbWFpbjp3Yi5ydSIsImRvbWFpbjp3YnN0YXRpYy5uZXQiLCJkb21haW46YXZpdG8ucnUiLCJkb21haW46YXZpdG8uc3QiLCJkb21haW46ZWRhLnlhbmRleC5ydSIsImRvbWFpbjpsYXZrYS55YW5kZXgucnUiLCJ2ay1hbmFseXRpY3MucnUiLCJ2ay1hcHBzLmNvbSIsInZrLWFwcHMucnUiLCJ2ay1jZG4ubWUiLCJ2ay1jZG4ubmV0IiwidmtjbG91ZC1zdGF0aWMucnUiLCJ2ay1wb3J0YWwubmV0IiwidmsuY2MiLCJ2ay5jb20iLCJ2ay5jb21wYW55IiwidmsuZGVzaWduIiwidmsubGluayIsInZrLm1lIiwidmsucnUiLCJ2ay50ZWFtIiwidmtjYWNoZS5jb20iLCJ2a2dvLmFwcCIsInZrbGl2ZS5hcHAiLCJnZW9zaXRlOmNhdGVnb3J5LXJ1IiwicmVnZXhwOi4qXFwuUnUkIiwicmVnZXhwOi4qXFwuc3UkIiwicmVnZXhwOi4qXFwu0YDQvdCwJCIsInJlZ2V4cDouKlxcLnhuLS1wMWFpJCJdLCJEaXJlY3RJcCI6WyJnZW9pcDpwcml2YXRlIiwiZ2VvaXA6cnUiXSwiUHJveHlTaXRlcyI6W10sIlByb3h5SXAiOltdLCJCbG9ja1NpdGVzIjpbXSwiQmxvY2tJcCI6W10sIkRvbWFpblN0cmF0ZWd5IjoiSVBJZk5vbk1hdGNoIn0=
```

После открытия профиль **«SplitTunneling RU Direct»** автоматически добавится. Перейти в **Настройки → Правила маршрутизации**, найти профиль и активировать его.

Ручная настройка через конструктор: [https://routing.happ.su/](https://routing.happ.su/)

## Streisand (Android / iOS / macOS / Windows)

```
streisand://aW1wb3J0L3JvdXRlOi8vWW5Cc2FYTjBNRERVQVFJREJBVUdCd2hVYm1GdFpWUjFkV2xrWG1SdmJXRnBibE4wY21GMFpXZDVWWEoxYkdWemJRUVNCRUVFVVFBc0FDQUVPZ1JBQkQ0RVBBUTFBQ0FFSUFRa1h4QWtORU01TXpWR01rTXROMFF5TUMwMFFqSTFMVGhET1RFdE5rUTBSVGMzUVROR01VTXpYRWxRU1daT2IyNU5ZWFJqYUtZSkR4UVhHaDNTQ2dzTURsWmtiMjFoYVc1YmIzVjBZbTkxYm1SVVlXZWhEVjhRR0dkbGIzTnBkR1U2WTJGMFpXZHZjbmt0WVdSekxXRnNiRlZpYkc5amE5SVFDeEVUVW1sd29SSmRaMlZ2YVhBNmNISnBkbUYwWlZaa2FYSmxZM1RTQ2dzVkU2RVdYeEFQWjJWdmMybDBaVHB3Y21sMllYUmwwaEFMR0JPaEdWaG5aVzlwY0RweWRkSUtDeHNUb1J4ZkVCTm5aVzl6YVhSbE9tTmhkR1ZuYjNKNUxYSjEwaDRMSHlCVWNHOXlkRmN3TFRZMU5UTTFWWEJ5YjNoNUFBZ0FFUUFXQUJzQUtnQXdBRXNBY2dCL0FJWUFpd0NTQUo0QW9BQzdBTUVBeGdESkFNc0EyUURnQU9VQTV3RDVBUDRCQUFFSkFRNEJFQUVtQVNzQk1BRTRBQUFBQUFBQUFnRUFBQUFBQUFBQUlRQUFBQUFBQUFBQUFBQUFBQUFBQVQ0PQ==
```

## Shadowrocket (iOS)

`Config → Import from URL → вставить прямую ссылку на файл → Use Config`

Файл `ru-direct.conf` разместить на любом публичном хостинге и дать прямую ссылку. Содержимое файла:

```ini
[General]
bypass-system = true
skip-proxy = 127.0.0.1,192.168.0.0/16,10.0.0.0/8,172.16.0.0/12,localhost,*.local
dns-server = 1.1.1.1, 1.0.0.1

[Rule]
GEOIP,RU,DIRECT
DOMAIN-SUFFIX,tbank.ru,DIRECT
DOMAIN-SUFFIX,tinkoff.ru,DIRECT
DOMAIN-SUFFIX,sberbank.ru,DIRECT
DOMAIN-SUFFIX,raiffeisen.ru,DIRECT
DOMAIN-SUFFIX,gazprombank.ru,DIRECT
DOMAIN-SUFFIX,open.ru,DIRECT
DOMAIN-SUFFIX,psbank.ru,DIRECT
DOMAIN-SUFFIX,sovcombank.ru,DIRECT
DOMAIN-SUFFIX,sber.ru,DIRECT
DOMAIN-SUFFIX,vtb.ru,DIRECT
DOMAIN-SUFFIX,alfabank.ru,DIRECT
DOMAIN-SUFFIX,2gis.com,DIRECT
DOMAIN-SUFFIX,2gis.ru,DIRECT
DOMAIN-SUFFIX,gosuslugi.ru,DIRECT
DOMAIN-SUFFIX,yandex.ru,DIRECT
DOMAIN-SUFFIX,yandex.net,DIRECT
DOMAIN-SUFFIX,ya.ru,DIRECT
DOMAIN-SUFFIX,mail.ru,DIRECT
DOMAIN-SUFFIX,mycdn.me,DIRECT
DOMAIN-SUFFIX,imgsmail.ru,DIRECT
DOMAIN-SUFFIX,ozon.ru,DIRECT
DOMAIN-SUFFIX,ozonbank.ru,DIRECT
DOMAIN-SUFFIX,wildberries.ru,DIRECT
DOMAIN-SUFFIX,wb.ru,DIRECT
DOMAIN-SUFFIX,wbstatic.net,DIRECT
DOMAIN-SUFFIX,avito.ru,DIRECT
DOMAIN-SUFFIX,avito.st,DIRECT
DOMAIN-SUFFIX,vk-analytics.ru,DIRECT
DOMAIN-SUFFIX,vk-apps.com,DIRECT
DOMAIN-SUFFIX,vk-apps.ru,DIRECT
DOMAIN-SUFFIX,vk-cdn.me,DIRECT
DOMAIN-SUFFIX,vk-cdn.net,DIRECT
DOMAIN-SUFFIX,vkcloud-static.ru,DIRECT
DOMAIN-SUFFIX,vk-portal.net,DIRECT
DOMAIN-SUFFIX,vk.cc,DIRECT
DOMAIN-SUFFIX,vk.com,DIRECT
DOMAIN-SUFFIX,vk.company,DIRECT
DOMAIN-SUFFIX,vk.design,DIRECT
DOMAIN-SUFFIX,vk.link,DIRECT
DOMAIN-SUFFIX,vk.me,DIRECT
DOMAIN-SUFFIX,vk.ru,DIRECT
DOMAIN-SUFFIX,vk.team,DIRECT
DOMAIN-SUFFIX,vkcache.com,DIRECT
DOMAIN-SUFFIX,vkgo.app,DIRECT
DOMAIN-SUFFIX,vklive.app,DIRECT
DOMAIN-KEYWORD,.ru,DIRECT
DOMAIN-KEYWORD,.su,DIRECT
FINAL,PROXY
```

## Clash Verge Rev / FlClash / Karing

Clash Verge Rev (Windows / macOS / Linux), FlClash (Android / Windows / macOS / Linux) и Karing (Android / iOS / macOS / Windows / Linux / tvOS) используют один формат Clash/Mihomo.

Файл `ru-direct-clash.yml` разместить на публичном хостинге и добавить как подписку через `Profiles → New Profile → URL`. Содержимое файла:

```yaml
rules:
  - GEOIP,RU,DIRECT
  - GEOSITE,category-ru,DIRECT
  - DOMAIN-SUFFIX,tbank.ru,DIRECT
  - DOMAIN-SUFFIX,tinkoff.ru,DIRECT
  - DOMAIN-SUFFIX,sberbank.ru,DIRECT
  - DOMAIN-SUFFIX,raiffeisen.ru,DIRECT
  - DOMAIN-SUFFIX,gazprombank.ru,DIRECT
  - DOMAIN-SUFFIX,open.ru,DIRECT
  - DOMAIN-SUFFIX,psbank.ru,DIRECT
  - DOMAIN-SUFFIX,sovcombank.ru,DIRECT
  - DOMAIN-SUFFIX,sber.ru,DIRECT
  - DOMAIN-SUFFIX,vtb.ru,DIRECT
  - DOMAIN-SUFFIX,alfabank.ru,DIRECT
  - DOMAIN-SUFFIX,2gis.com,DIRECT
  - DOMAIN-SUFFIX,2gis.ru,DIRECT
  - DOMAIN-SUFFIX,gosuslugi.ru,DIRECT
  - DOMAIN-SUFFIX,yandex.ru,DIRECT
  - DOMAIN-SUFFIX,yandex.net,DIRECT
  - DOMAIN-SUFFIX,ya.ru,DIRECT
  - DOMAIN-SUFFIX,mail.ru,DIRECT
  - DOMAIN-SUFFIX,mycdn.me,DIRECT
  - DOMAIN-SUFFIX,imgsmail.ru,DIRECT
  - DOMAIN-SUFFIX,ozon.ru,DIRECT
  - DOMAIN-SUFFIX,ozonbank.ru,DIRECT
  - DOMAIN-SUFFIX,wildberries.ru,DIRECT
  - DOMAIN-SUFFIX,wb.ru,DIRECT
  - DOMAIN-SUFFIX,wbstatic.net,DIRECT
  - DOMAIN-SUFFIX,avito.ru,DIRECT
  - DOMAIN-SUFFIX,avito.st,DIRECT
  - DOMAIN-SUFFIX,vk-analytics.ru,DIRECT
  - DOMAIN-SUFFIX,vk-apps.com,DIRECT
  - DOMAIN-SUFFIX,vk-apps.ru,DIRECT
  - DOMAIN-SUFFIX,vk-cdn.me,DIRECT
  - DOMAIN-SUFFIX,vk-cdn.net,DIRECT
  - DOMAIN-SUFFIX,vkcloud-static.ru,DIRECT
  - DOMAIN-SUFFIX,vk-portal.net,DIRECT
  - DOMAIN-SUFFIX,vk.cc,DIRECT
  - DOMAIN-SUFFIX,vk.com,DIRECT
  - DOMAIN-SUFFIX,vk.company,DIRECT
  - DOMAIN-SUFFIX,vk.design,DIRECT
  - DOMAIN-SUFFIX,vk.link,DIRECT
  - DOMAIN-SUFFIX,vk.me,DIRECT
  - DOMAIN-SUFFIX,vk.ru,DIRECT
  - DOMAIN-SUFFIX,vk.team,DIRECT
  - DOMAIN-SUFFIX,vkcache.com,DIRECT
  - DOMAIN-SUFFIX,vkgo.app,DIRECT
  - DOMAIN-SUFFIX,vklive.app,DIRECT
  - DOMAIN-KEYWORD,.ru,DIRECT
  - DOMAIN-KEYWORD,.su,DIRECT
  - MATCH,PROXY
```

## Проверка работы split tunneling

- Подключиться к серверу.
- Открыть российский сайт (например, `tbank.ru` или `yandex.ru`) — трафик должен идти напрямую.
- Открыть иностранный сайт (например, `google.com`) — трафик должен идти через VPN.
