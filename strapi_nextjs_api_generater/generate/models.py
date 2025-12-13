#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @time    : 2025/9/13
# @author  : timger/yishenggudou

class Field:
    def __init__(self, name, type, description=None, required=False):
        self.name = name
        self.type = type
        self.description = description
        self.required = required

class Model:
    def __init__(self, name, fields, description=None):
        self.name = name
        self.fields = fields
        self.description = description

class Endpoint:
    def __init__(self, path, method, description=None, request_model=None, response_model=None):
        self.path = path
        self.method = method
        self.description = description
        self.request_model = request_model
        self.response_model = response_model

class Domain:
    def __init__(self, name, endpoints, models, document_id_field="documentId"):
        self.name = name
        self.endpoints = endpoints
        self.models = models
        self.document_id_field = document_id_field

class GenerationContext:
    def __init__(self, domains, output_dir="."):
        self.domains = domains
        self.output_dir = output_dir