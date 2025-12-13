#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @time    : 2025/9/13
# @author  : timger/yishenggudou

from pydantic import BaseModel, Field as PydanticField
from typing import Optional, List


class Field(BaseModel):
    name: str
    type: str
    description: Optional[str] = None
    required: bool = False


class Model(BaseModel):
    name: str
    fields: List[Field]
    description: Optional[str] = None


class Endpoint(BaseModel):
    path: str
    method: str
    description: Optional[str] = None
    request_model: Optional[Model] = None
    response_model: Optional[Model] = None


class Domain(BaseModel):
    name: str
    endpoints: List[Endpoint]
    models: List[Model]
    document_id_field: str = "documentId"


class GenerationContext(BaseModel):
    domains: List[Domain]
    output_dir: str = "."