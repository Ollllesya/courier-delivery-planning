from typing import Literal, Self

from pydantic import Field, model_validator

from app.schemas.common import CamelModel

Role = Literal["dispatcher", "courier"]
CourierKindName = Literal["walk", "bike", "car"]


class LoginRequest(CamelModel):
    login: str | None = Field(default=None, min_length=1, max_length=64)
    phone: str | None = Field(default=None, min_length=1, max_length=32)
    password: str = Field(min_length=1, max_length=128)

    @model_validator(mode="after")
    def exactly_one_identifier(self) -> Self:
        if (self.login is None) == (self.phone is None):
            raise ValueError("Вкажіть або login, або phone")
        return self


class ChangePasswordRequest(CamelModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=1, max_length=128)


class UserInfo(CamelModel):
    full_name: str
    role: Role


class CourierInfo(CamelModel):
    id: int
    full_name: str
    phone: str
    type: CourierKindName


class AuthResponse(CamelModel):
    access_token: str
    role: Role
    must_change_password: bool
    user: UserInfo
    courier: CourierInfo | None
