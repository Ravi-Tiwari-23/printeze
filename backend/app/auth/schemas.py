from typing import Literal

from pydantic import BaseModel, EmailStr, Field, model_validator


class CustomerRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    mobile: str | None = Field(default=None, max_length=30)
    password: str = Field(min_length=12, max_length=128)
    confirm_password: str = Field(min_length=12, max_length=128)
    accept_terms: Literal[True]

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        self.full_name = self.full_name.strip()
        self.email = self.email.lower()
        self.mobile = self.mobile.strip() if self.mobile else None
        return self


class CustomerLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)
    confirm_password: str = Field(min_length=12, max_length=128)

    @model_validator(mode="after")
    def passwords_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class UserRead(BaseModel):
    id: str
    email: str
    role: str
    email_verified: bool
    full_name: str
    mobile: str | None


class AuthResponse(BaseModel):
    user: UserRead
    csrf_token: str
