import os
import logging
import requests
from typing import Optional
from datetime import datetime
from fastapi import Request
from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import Header
from pydantic import BaseModel
from jinja2 import Environment
from jinja2 import FileSystemLoader
from config import Config
from marzban_api import MarzbanAPI
from fastapi.responses import JSONResponse


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Config.webhook_logs),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = FastAPI()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
template_env = Environment(loader=FileSystemLoader(os.path.join(BASE_DIR, 'templates')))

marzban_api = MarzbanAPI(
    Config.marzban_api_url,
    Config.marzban_admin_username,
    Config.marzban_admin_password
)


class MarzbanEvent(BaseModel):
    username: str
    action: str
    enqueued_at: float
    tries: int


def verify_signature(signature: str) -> bool:
    return signature == Config.webhook_secret


async def send_email_with_template(
        recipient_email: str,
        subject: str,
        template_name: str,
        context: dict
):
    try:
        template = template_env.get_template(template_name)
        html_body = template.render(context)
        logger.debug(f"HTML тело письма: {html_body[:200]}...")

        url = "https://goapi.unisender.ru/ru/transactional/api/v1/email/send.json"
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-API-KEY": Config.unisender_api_key
        }
        payload = {
            "message": {
                "recipients": [
                    {"email": recipient_email}
                ],
                "body": {
                    "html": html_body
                },
                "subject": subject,
                "from_email": Config.unisender_from_email,
                "from_name": Config.unisender_from_name,
                "track_links": 0,
                "track_read": 0
            }
        }
        response = requests.post(url, json=payload, headers=headers, timeout=15)
        result = response.json()
        if response.status_code == 200 and result.get("status") == "success":
            logger.info(f"Письмо успешно отправлено на {recipient_email} через Unisender")
        else:
            logger.error(f"Ошибка Unisender API: {response.status_code} - {result}")
    except Exception as e:
        logger.error(f"Ошибка отправки письма для {recipient_email}: {e}", exc_info=True)


def get_user_email(username: str) -> Optional[str]:
    user = marzban_api.get_user(username)
    if user:
        return user.get("note")
    return None


@app.post("/webhook")
async def webhook_endpoint(
        request: Request,
        x_webhook_secret: Optional[str] = Header(None)
):
    if not x_webhook_secret or not verify_signature(x_webhook_secret):
        raise HTTPException(status_code=403, detail="Invalid signature")

    try:
        events = await request.json()
        if not isinstance(events, list):
            events = [events]
    except:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    for event in events:
        username = event.get('username')
        action = event.get('action')
        if not username or not action:
            continue

        user_email = get_user_email(username)
        if not user_email:
            logger.info(f"Email для {username} не найден, пропускаем уведомление")
            return JSONResponse(status_code=200, content={"status": "ok", "message": "email not found"})

        template_map = {
            "subscription_revoked": "action_revoke.html",
            "user_deleted": "action_remove.html",
            "user_updated": "action_update.html"
        }
        template_name = template_map.get(action)
        if not template_name:
            logger.info(f"Событие '{action}' для {username} не требует отправки письма")
            return JSONResponse(status_code=200, content={"status": "ok", "message": "unknown event"})

        context = {
            "username": username,
            "event_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        await send_email_with_template(
            recipient_email=user_email,
            subject=f"VPN уведомление для {username}",
            template_name=template_name,
            context=context
        )

    return JSONResponse(status_code=200, content={"status": "ok"})
