from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AlertaOut(BaseModel):
    id: UUID
    produto_id: UUID
    quantidade: int
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)
