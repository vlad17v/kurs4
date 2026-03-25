import os
from dotenv import load_dotenv


load_dotenv()

class Config:
    ndpi_log_dir = os.getenv("NDPI_LOG_DIR")
    ndpi_log_pattern = os.getenv("NDPI_LOG_PATTERN")
    marzban_log_path = os.getenv("MARZBAN_LOG_PATH")
    marzban_api_url = os.getenv("MARZBAN_API_URL")
    marzban_admin_username = os.getenv("MARZBAN_ADMIN_USERNAME")
    marzban_admin_password = os.getenv("MARZBAN_ADMIN_PASSWORD")
    check_interval = os.getenv("CHECK_INTERVAL")
    state_file = os.getenv("STATE_FILE")
    blocked_users_file = os.getenv("BLOCKED_USERS_FILE")
    blocker_logs = os.getenv("BLOCKER_LOGS")
    blocked_history = os.getenv("BLOCKED_HISTORY")
    detection_target = os.getenv("DETECTION_TARGET")
    traffic_check_interval = os.getenv("TRAFFIC_CHECK_INTERVAL")
    traffic_limit_bytes = os.getenv("TRAFFIC_LIMIT_BYTES")
