"""اسکیماهای احراز هویت."""

from datetime import datetime

from pydantic import BaseModel, Field

from .users import UserOut


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'
    expires_in: int
    expires_at: datetime
    user: UserOut


class PasswordChangeIn(BaseModel):
    old_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)
