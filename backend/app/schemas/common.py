from pydantic import BaseModel


class MessageResponse(BaseModel):
    message: str


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    database_connected: bool
    database_detail: str
    ai_engine_mode: str
