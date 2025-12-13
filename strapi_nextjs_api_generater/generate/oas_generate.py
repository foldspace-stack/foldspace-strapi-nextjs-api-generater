#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @time    : 2025/9/13
# @author  : timger/yishenggudou

import json
import yaml
import requests
import os
import re
from jinja2 import Environment, FileSystemLoader
from .models import Field, Model, Endpoint, Domain, GenerationContext


def get_oas_content(source):
    """获取OAS文件内容，可以是URL或本地文件路径"""
    if source.startswith(('http://', 'https://')):
        response = requests.get(source)
        response.raise_for_status()
        content = response.text
    else:
        with open(source, 'r', encoding='utf-8') as f:
            content = f.read()
    
    # 根据文件内容判断格式
    if 'swagger' in content.lower() or 'openapi' in content.lower():
        if source.endswith(('.yaml', '.yml')) or 'openapi' in content[:100].lower():
            return yaml.safe_load(content)
        else:
            return json.loads(content)
    else:
        # 默认尝试JSON
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # 尝试YAML
            return yaml.safe_load(content)


def get_python_type(openapi_type, format=None):
    """将OpenAPI类型转换为Python类型"""
    type_mapping = {
        'string': 'str',
        'integer': 'int',
        'number': 'float',
        'boolean': 'bool',
        'array': 'list',
        'object': 'dict'
    }
    return type_mapping.get(openapi_type, 'any')


def get_ts_type(openapi_type, format=None):
    """将OpenAPI类型转换为TypeScript类型"""
    if openapi_type == 'string':
        if format == 'date-time':
            return 'Date'
        return 'string'
    elif openapi_type == 'integer':
        return 'number'
    elif openapi_type == 'number':
        return 'number'
    elif openapi_type == 'boolean':
        return 'boolean'
    elif openapi_type == 'array':
        return 'any[]'
    elif openapi_type == 'object':
        return 'object'
    return 'any'


def parse_schema(schema, model_name):
    """解析OpenAPI Schema为Model对象"""
    fields = []
    description = schema.get('description')
    
    # 处理原始字典格式
    properties = schema.get('properties', {})
    required_fields = schema.get('required', [])
    
    for name, prop in properties.items():
        field_description = prop.get('description')
        required = name in required_fields
        
        if '$ref' in prop:
            # 处理引用类型
            ref_path = prop['$ref'].split('/')[-1]
            field_type = ref_path
        elif 'type' in prop:
            field_type = get_ts_type(prop['type'], prop.get('format'))
        else:
            field_type = 'any'
        
        fields.append(Field(name=name, type=field_type, description=field_description, required=required))
    
    return Model(name=model_name, fields=fields, description=description)


def parse_components(parser):
    """解析OAS components中的schemas为Model对象列表"""
    models = []
    
    # 处理字典格式
    schemas = parser.get('components', {}).get('schemas', {})
    for name, schema in schemas.items():
        model = parse_schema(schema, name)
        models.append(model)
    
    return models


def extract_domain_from_path(path):
    """从路径中提取域名"""
    parts = path.strip('/').split('/')
    if parts:
        return parts[0]
    return 'default'


def parse_paths(parser, components=None):
    """解析OAS paths为Endpoint对象和Domain对象"""
    domain_map = {}
    
    # 处理字典格式
    paths_dict = parser.get('paths', {})
    for path, methods in paths_dict.items():
        domain_name = extract_domain_from_path(path)
        
        if domain_name not in domain_map:
            domain_map[domain_name] = {
                'endpoints': [],
                'models': []
            }
        
        for method, operation in methods.items():
            endpoint = Endpoint(
                path=path,
                method=method.upper(),
                description=operation.get('description')
            )
            domain_map[domain_name]['endpoints'].append(endpoint)
    
    # 合并所有模型到每个域名
    all_models = parse_components(parser)
    for domain in domain_map.values():
        domain['models'] = all_models.copy()
    
    # 转换为Domain对象列表
    domains = []
    for name, data in domain_map.items():
        domains.append(Domain(name=name, endpoints=data['endpoints'], models=data['models']))
    
    return domains


def generate_code(context):
    """根据GenerationContext生成代码"""
    # 设置Jinja2环境
    template_dir = os.path.join(os.path.dirname(__file__), 'templates')
    env = Environment(loader=FileSystemLoader(template_dir))
    
    # 为每个域名生成代码
    for domain in context.domains:
        domain_dir = os.path.join(context.output_dir, domain.name)
        os.makedirs(domain_dir, exist_ok=True)
        os.makedirs(os.path.join(domain_dir, f'[{domain.document_id_field}]'), exist_ok=True)
        
        # 生成client.ts
        client_template = env.get_template('client.ts.jinja2')
        client_content = client_template.render(
            domain_name=domain.name
        )
        with open(os.path.join(domain_dir, 'client.ts'), 'w', encoding='utf-8') as f:
            f.write(client_content)
        
        # 生成models.ts
        models_template = env.get_template('models.ts.jinja2')
        models_content = models_template.render(
            domain_name=domain.name,
            models=domain.models
        )
        with open(os.path.join(domain_dir, 'models.ts'), 'w', encoding='utf-8') as f:
            f.write(models_content)
        
        # 生成route.ts (list)
        route_list_template = env.get_template('route.list.ts.jinja2')
        route_list_content = route_list_template.render(
            domain_name=domain.name
        )
        with open(os.path.join(domain_dir, 'route.ts'), 'w', encoding='utf-8') as f:
            f.write(route_list_content)
        
        # 生成route.ts (detail)
        route_detail_template = env.get_template('route.detail.ts.jinja2')
        route_detail_content = route_detail_template.render(
            domain_name=domain.name,
            document_id_field=domain.document_id_field
        )
        with open(os.path.join(domain_dir, f'[{domain.document_id_field}]', 'route.ts'), 'w', encoding='utf-8') as f:
            f.write(route_detail_content)
        
        # 生成TYPE.md
        type_md_content = f"# {domain.name} 类型定义\n\n"
        for model in domain.models:
            type_md_content += f"## {model.name}\n"
            if model.description:
                type_md_content += f"{model.description}\n\n"
            type_md_content += "| 字段名 | 类型 | 必填 | 描述 |\n"
            type_md_content += "|-------|------|------|------|\n"
            for field in model.fields:
                required = "是" if field.required else "否"
                description = field.description or ""
                type_md_content += f"| {field.name} | {field.type} | {required} | {description} |\n"
            type_md_content += "\n"
        
        with open(os.path.join(domain_dir, 'TYPE.md'), 'w', encoding='utf-8') as f:
            f.write(type_md_content)


def generate_from_oas(source, output_dir='.'):
    """从OAS源生成代码"""
    # 获取OAS内容（返回解析后的字典）
    parser = get_oas_content(source)
    
    # 解析OAS内容
    domains = parse_paths(parser)
    
    # 创建GenerationContext
    context = GenerationContext(domains=domains, output_dir=output_dir)
    
    # 生成代码
    generate_code(context)
    
    return domains