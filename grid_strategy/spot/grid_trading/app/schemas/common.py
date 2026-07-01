from pydantic import BaseModel
from typing import Generic, TypeVar

T = TypeVar("T")


class ResponseModel(BaseModel, Generic[T]):
    code: int = 0
    message: str = "success"
    data: T