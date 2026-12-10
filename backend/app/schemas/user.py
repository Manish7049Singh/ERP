from pydantic import BaseModel, ConfigDict, EmailStr, Field, AfterValidator
from typing import Annotated, Literal


def bcrypt_length(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Password exceeds the 72-byte limit")
    return value


Password = Annotated[str, AfterValidator(bcrypt_length)]


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: Password = Field(min_length=8, max_length=128)
    role: Literal["admin", "faculty", "student", "accountant"]


class UserLogin(BaseModel):
    email: EmailStr
    password: Password = Field(min_length=1, max_length=128)


class TokenRefreshRequest(BaseModel):
    refreshToken: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    name: str
    role: Literal["admin", "faculty", "student", "accountant"]


class AuthResponse(BaseModel):
    accessToken: str
    refreshToken: str
    user: UserOut

class PasswordChange(BaseModel):
    current_password: Password = Field(min_length=1)
    new_password: Password = Field(min_length=8)
