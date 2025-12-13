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
from openapi_parser.parser.loader import OpenApiParser
from openapi_parser.model import PathItem, ModelSchema


def get_oas_content(source):
    """获取OAS文件内容并使用OpenApiParser解析，可以是URL或本地文件路径"""
    parser = OpenApiParser()
    
    if source.startswith(('http://', 'https://')):
        # 对于URL，先下载内容到临时文件
        response = requests.get(source)
        response.raise_for_status()
        
        # 确定文件类型
        if source.endswith('.yaml') or source.endswith('.yml'):
            file_type = 'yaml'
        else:
            file_type = 'json'
        
        # 写入临时文件
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix=f'.{file_type}') as tmp:
            tmp.write(response.text)
            tmp_path = tmp.name
        
        # 使用解析器加载临时文件
        parser.open(tmp_path)
        os.unlink(tmp_path)  # 删除临时文件
    else:
        # 对于本地文件，直接打开
        parser.open(source)
    
    parser.load_all()
    return parser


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
    """解析OpenAPI Schema为Model对象，支持ModelSchema对象和原始字典"""
    fields = []
    
    # 检查是否为ModelSchema对象
    if hasattr(schema, 'cls') and hasattr(schema.cls, 'properties'):
        # 使用ModelSchema对象的属性
        properties = schema.cls.properties
        required_fields = schema.cls.required_properties if hasattr(schema.cls, 'required_properties') else []
        description = schema.description
        
        for prop_name, prop in properties.items():
            field_description = prop.description if hasattr(prop, 'description') else None
            required = prop_name in required_fields
            
            if hasattr(prop, 'type') and prop.type:
                field_type = get_ts_type(prop.type, prop.format if hasattr(prop, 'format') else None)
            elif hasattr(prop, 'schema_ref') and prop.schema_ref:
                # 处理引用类型
                ref_path = prop.schema_ref.split('/')[-1]
                field_type = ref_path
            else:
                field_type = 'any'
            
            fields.append(Field(prop_name, field_type, field_description, required))
    else:
        # 兼容原始字典格式
        properties = schema.get('properties', {})
        required_fields = schema.get('required', [])
        
        for name, prop in properties.items():
            description = prop.get('description')
            required = name in required_fields
            
            if '$ref' in prop:
                # 处理引用类型
                ref_path = prop['$ref'].split('/')[-1]
                field_type = ref_path
            elif 'type' in prop:
                field_type = get_ts_type(prop['type'], prop.get('format'))
            else:
                field_type = 'any'
            
            fields.append(Field(name, field_type, description, required))
        
        description = schema.get('description')
    
    return Model(model_name, fields, description)


def parse_components(components):
    """解析OAS components中的schemas为Model对象列表，支持components对象和原始字典"""
    models = []
    
    # 检查是否为openapi-parser提供的components对象
    if hasattr(components, 'schema_objects'):
        # 使用解析器提供的schema_objects
        for schema_name, schema in components.schema_objects.items():
            model = parse_schema(schema, schema_name)
            models.append(model)
    elif hasattr(components, 'get'):
        # 兼容原始字典格式
        schemas = components.get('schemas', {})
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


def parse_paths(paths, components):
    """解析OAS paths为Endpoint对象和Domain对象，支持路径对象和原始字典"""
    domain_map = {}
    
    # 检查是否为openapi-parser提供的路径对象集合
    if hasattr(paths, 'items'):
        # 使用解析器提供的路径对象
        for path, path_item in paths.items():
            domain_name = extract_domain_from_path(path)
            
            if domain_name not in domain_map:
                domain_map[domain_name] = {
                    'endpoints': [],
                    'models': []
                }
            
            # 获取所有HTTP方法
            http_methods = ['get', 'post', 'put', 'delete', 'patch', 'head', 'options', 'trace']
            for method in http_methods:
                if hasattr(path_item, method):
                    operation = getattr(path_item, method)
                    if operation:
                        description = operation.description if hasattr(operation, 'description') else None
                        endpoint = Endpoint(
                            path=path,
                            method=method.upper(),
                            description=description
                        )
                        domain_map[domain_name]['endpoints'].append(endpoint)
    elif hasattr(paths, 'path_items'):
        # 另一种可能的路径对象结构
        for path, path_item in paths.path_items.items():
            domain_name = extract_domain_from_path(path)
            
            if domain_name not in domain_map:
                domain_map[domain_name] = {
                    'endpoints': [],
                    'models': []
                }
            
            # 获取所有HTTP方法
            http_methods = ['get', 'post', 'put', 'delete', 'patch', 'head', 'options', 'trace']
            for method in http_methods:
                if hasattr(path_item, method):
                    operation = getattr(path_item, method)
                    if operation:
                        description = operation.description if hasattr(operation, 'description') else None
                        endpoint = Endpoint(
                            path=path,
                            method=method.upper(),
                            description=description
                        )
                        domain_map[domain_name]['endpoints'].append(endpoint)
    elif hasattr(paths, 'get'):
        # 兼容原始字典格式
        for path, methods in paths.items():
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
    all_models = parse_components(components)
    for domain in domain_map.values():
        domain['models'] = all_models.copy()
    
    # 转换为Domain对象列表
    domains = []
    for name, data in domain_map.items():
        domains.append(Domain(name, data['endpoints'], data['models']))
    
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
    """从OAS源生成代码，支持使用OpenApiParser解析"""
    # 获取OAS内容并解析
    result = get_oas_content(source)
    
    # 解析OAS内容，区分OpenApiParser实例和原始字典
    if hasattr(result, 'path_items') and hasattr(result, 'components'):
        # 使用OpenApiParser实例
        paths = result.path_items
        components = result.components
    elif hasattr(result, 'get'):
        # 兼容原始字典格式
        paths = result.get('paths', {})
        components = result.get('components', {})
    else:
        raise ValueError("Invalid OAS content format")
    
    # 生成Domain对象
    domains = parse_paths(paths, components)
    
    # 创建GenerationContext
    context = GenerationContext(domains, output_dir)
    
    # 生成代码
    generate_code(context)
    
    return domains