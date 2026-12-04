"""Auth request/response schemas."""

from pydantic import BaseModel, EmailStr, Field, field_validator

from typing import Annotated

from app.core.security import PASSWORD_POLICY_MESSAGE, is_strong_password
from app.domain.courses import CourseKey
from app.domain.students import Branch, PassoutYear
from app.modules.users.schemas import MeOut


def _check_password(value: str) -> str:
    if not is_strong_password(value):
        raise ValueError(PASSWORD_POLICY_MESSAGE)
    return value


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(max_length=128)
    # Registration is for students: the courses they ask for (each needs approval),
    # their pass-out year and branch.
    courses: Annotated[list[CourseKey], Field(min_length=1, max_length=10)]
    passout_year: PassoutYear
    # A branch from the list; or, with `branch_other`, the name the student typed.
    branch: Branch
    branch_other: bool = False

    _validate_password = field_validator("password")(_check_password)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(max_length=128)

    _validate_password = field_validator("new_password")(_check_password)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: MeOut
