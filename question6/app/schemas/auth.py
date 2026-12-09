from pydantic import BaseModel, Field, field_validator


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    senha: str = Field(min_length=1)

    @field_validator("email")
    @classmethod
    def email_valido(cls, valor: str) -> str:
        email = valor.strip().lower()
        if "@" not in email or email.startswith("@") or email.endswith("@"):
            raise ValueError("email inválido")
        return email


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
