# Настройка VPN-сервера

## Настройка пользователя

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
```bash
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

### Проверка подключения:

```bash
ssh <username>@<ip_address>
```

## Первичная настройка межсетевого экрана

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

## Создание SSL сертификатов

Для корректной работы панели управления VPN-сертификатами обязательно получить домен (domain) и в нем привязать к поддомену (subdomain) сетевой адрес сервера.

Далее настройка при наличии домена и поддомена.

### Разрешение создания HTTP-сервера

```bash
sudo ufw allow http
sudo ufw status
```

### Установка утилит

```bash
sudo apt update
sudo apt install curl socat
```

```bash
sudo curl https://get.acme.sh | sh -s email=<email>
```

### Создание директории для сертификата панели управления VPN-сертификатами

```bash
sudo mkdir -p /home/<username>/vpn/marzban/certs
```

### Создание сертификата

```bash
sudo ~/.acme.sh/acme.sh --register-account -m <email>
sudo ~/.acme.sh/acme.sh --set-default-ca --force --server letsencrypt --issue --standalone -d <subdomain1>.<domain> --key-file /home/<username>/vpn/marzban/certs/<subdomain1>.<domain>.cer.key --fullchain-file /home/<username>/vpn/marzban/certs/<subdomain1>.<domain>.cer
```

## Настройка панели управления VPN-сертификатами

### Создание файлов и директории

```bash
cd
cd vpn
mkdir marzban/log
touch marzban/log/access.log marzban/log/error.log
```

### Копирование конфигурационных файлов

```bash
/home/<username>/vpn/.env
/home/<username>/vpn/marzban/xray_config.json
/home/<username>/vpn/marzban/rusgeoip.dat
/home/<username>/vpn/marzban/rusgeosite.dat
```

### Изменение конфигурационных файлов

В .env файле указать хост, порт, расположение сертификата и ключа, поддомен.

```
UVICORN_HOST="0.0.0.0"
UVICORN_PORT=443
UVICORN_SSL_CERTFILE="/var/lib/marzban/certs/<domain>.cer"
UVICORN_SSL_KEYFILE="/var/lib/marzban/certs/<domain>.cer.key"
XRAY_JSON="/var/lib/marzban/xray_config.json"
XRAY_SUBSCRIPTION_URL_PREFIX="https://<domain>"
XRAY_ASSETS_PATH="/usr/local/share/xray"
SQLALCHEMY_DATABASE_URL="sqlite:////var/lib/marzban/db.sqlite3"
HOME_PAGE_TEMPLATE="custom/index.html"
```

В xray_config.json файле указать везде расположение сертификата и ключа.

```
...
"certificateFile": "/var/lib/marzban/certs/<subdomain1>.<domain>.cer",
"keyFile": "/var/lib/marzban/certs/<subdomain1>.<domain>.cer.key"
...
```

### Изменение правил межсетевого экрана

```bash
sudo ufw allow 443/tcp
sudo ufw allow 400/tcp
sudo ufw allow 401/tcp
sudo ufw allow 402/tcp
sudo ufw allow 8001/tcp
sudo ufw allow 8002/tcp
sudo ufw status
```

## Конфигурация выявления заданного протокола внутри VPN с доступом к сертификату

### Создание директории

```bash
cd
cd vpn
mkdir ndpi_logs
```

## Конфигурация программных модулей

### Изменение файлов

В .env файле указать поддомен, данные о пользователе с правами администратора панели управления (имя пользователя и пароль).

```bash
NDPI_LOG_DIR=/ndpi_logs
NDPI_LOG_PATTERN=ndpi_{date}.json
MARZBAN_LOG_PATH=/marzban_logs/access.log
MARZBAN_API_URL=https://<domain>/api
MARZBAN_ADMIN_USERNAME=<admin_username>
MARZBAN_ADMIN_PASSWORD=<admin_password>
CHECK_INTERVAL=10
STATE_FILE=state.json
BLOCKED_USERS_FILE=/data/blocked_users.txt
```

В скрипте запуска (start.sh) программных модулей указать поддомен.

```bash
MARZBAN_API_URL="https://<domain>"
```

### Создание директории

```bash
cd
cd vpn
mkdir blocker_data
```

## Конфигурация веб-сервера

```bash
cd
cd vpn
mkdir nginx/log
```

## Установка Docker

Программное средство полностью работает в Docker, поэтому вначале его нужно установить:

```bash
sudo apt update
sudo apt install ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Signed-By: /etc/apt/keyrings/docker.asc
EOF

sudo apt update
sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl status docker
sudo systemctl start docker
```

# Запуск программного средства

## Копирование конфигурационных файлов

```bash
/home/<username>/vpn/docker-compose.yml
```

## Запуск

```bash
sudo docker-compose up -d
```

## Создание пользователя с правами администратора

```bash
sudo docker exec marzban_panel marzban-cli.py admin create
```