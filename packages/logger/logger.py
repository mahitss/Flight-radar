import json
import logging
from datetime import datetime
from contextvars import ContextVar

# Thread-safe and async-safe request context variables
trace_id_var: ContextVar[str] = ContextVar("trace_id", default="")
request_id_var: ContextVar[str] = ContextVar("request_id", default="")
user_id_var: ContextVar[str] = ContextVar("user_id", default="")
flight_id_var: ContextVar[str] = ContextVar("flight_id", default="")
icao_var: ContextVar[str] = ContextVar("icao", default="")

class JSONFormatter(logging.Formatter):
    """Formats log records as JSON strings with structural context fields."""
    
    def __init__(self, service_name: str):
        super().__init__()
        self.service_name = service_name

    def format(self, record: logging.LogRecord) -> str:
        log_payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "service": self.service_name,
            "logger": record.name,
            "file": record.pathname,
            "line": record.lineno,
        }

        # Inject context variables
        trace_id = trace_id_var.get()
        request_id = request_id_var.get()
        user_id = user_id_var.get()
        flight_id = flight_id_var.get()
        icao = icao_var.get()

        if trace_id:
            log_payload["trace_id"] = trace_id
        if request_id:
            log_payload["request_id"] = request_id
        if user_id:
            log_payload["user_id"] = user_id
        if flight_id:
            log_payload["flight_id"] = flight_id
        if icao:
            log_payload["icao"] = icao

        # Inject exception details if present
        if record.exc_info:
            log_payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_payload)

def setup_logger(service_name: str, level: int = logging.INFO) -> logging.Logger:
    """Configures structured JSON logging for a service."""
    # Setup root logger handling
    root_logger = logging.getLogger()
    
    # Remove existing handlers to avoid double logging
    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)
        
    handler = logging.StreamHandler()
    formatter = JSONFormatter(service_name=service_name)
    handler.setFormatter(formatter)
    
    root_logger.addHandler(handler)
    root_logger.setLevel(level)
    
    # Create specific service logger
    logger = logging.getLogger(service_name)
    logger.setLevel(level)
    return logger
