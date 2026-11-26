from typing import Literal
from decimal import Decimal
from pydantic import BaseModel, Field, model_validator, ConfigDict

class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')

class FieldPair(StrictModel):
    left: str = Field(min_length=1,max_length=150)
    right: str = Field(min_length=1,max_length=150)
    mode: Literal['text','number'] = 'text'
    tolerance: Decimal = Field(default=Decimal('0'), ge=0, le=1000000)
    @model_validator(mode='after')
    def finite(self):
        if not self.tolerance.is_finite():
            raise ValueError('Tolerance must be finite')
        return self

class Mapping(StrictModel):
    left_key: str = Field(min_length=1,max_length=150)
    right_key: str = Field(min_length=1,max_length=150)
    fields: list[FieldPair] = Field(default_factory=list,max_length=12)
    case_sensitive: bool = True
    @model_validator(mode='after')
    def unique(self):
        pairs=[(f.left,f.right) for f in self.fields]
        if len(set(pairs))!=len(pairs):
            raise ValueError('Duplicate comparison mapping')
        return self

class InvestigateRequest(StrictModel):
    use_ai: bool = False
    consent: bool = False

class Recommendation(StrictModel):
    explanation: str = Field(min_length=1,max_length=2000)
    action: str = Field(min_length=1,max_length=1500)
    evidence_ids: list[str] = Field(min_length=1,max_length=8)
    uncertainty: str = Field(min_length=1,max_length=1000)

class ReviewRequest(StrictModel):
    decision: Literal['approved','rejected']
    note: str = Field(min_length=1,max_length=1000)
