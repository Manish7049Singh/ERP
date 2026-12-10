from pydantic import BaseModel, ConfigDict


class DepartmentCreate(BaseModel):

    name: str

    code: str


class DepartmentResponse(BaseModel):

    id: int
    name: str
    code: str

    model_config = ConfigDict(from_attributes=True)