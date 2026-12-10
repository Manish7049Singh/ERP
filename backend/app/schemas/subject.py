from pydantic import BaseModel, ConfigDict


class SubjectCreate(BaseModel):

    name: str

    code: str

    semester: int

    department_id: int


class SubjectResponse(BaseModel):

    id: int

    name: str

    code: str

    semester: int

    department_id: int

    model_config = ConfigDict(from_attributes=True)