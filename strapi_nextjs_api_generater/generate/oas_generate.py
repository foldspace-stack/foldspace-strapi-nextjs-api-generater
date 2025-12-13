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


def to_pascal_case(name):
    """将字符串转换为大驼峰（PascalCase）格式"""
    # 处理下划线、连字符等分隔符
    name = ''.join([i.strip().title() for i in name.split('-')])
    
    # 确保每个单词的首字母大写，包括数字后面的字母
    # 处理已经是驼峰式的命名（如 ConfigRecordResponse）
    if re.search(r'[a-z][A-Z]', name):
        # 插入空格在小写字母和大写字母之间
        name = re.sub(r'([a-z])([A-Z])', r'\1 \2', name)
    
    # 首字母大写，其他字母保持原大小写
    name = name.title()
    # 移除空格
    name = name.replace(' ', '')
    return name


def resolve_ref(ref, components):
    """递归解析OAS中的$ref引用"""
    if isinstance(ref, dict) and '$ref' in ref:
        ref_path = ref['$ref'].split('/')
        # 从components/schemas中获取引用的模型
        if ref_path[0] == '#':
            current = components
            for part in ref_path[1:]:
                if isinstance(current, dict) and part in current:
                    current = current[part]
                else:
                    return ref  # 如果引用路径不存在，返回原始引用
            return resolve_ref(current, components)  # 递归解析可能的嵌套引用
    return ref


def parse_schema(schema, model_name, components=None):
    """解析OpenAPI Schema为Model对象"""
    # 解析引用
    if components:
        schema = resolve_ref(schema, components)
    
    fields = []
    description = schema.get('description')
    
    # 处理原始字典格式
    properties = schema.get('properties', {})
    required_fields = schema.get('required', [])
    
    for name, prop in properties.items():
        field_description = prop.get('description')
        required = name in required_fields
        
        if components:
            prop = resolve_ref(prop, components)
            
        if 'type' in prop:
            field_type = get_ts_type(prop['type'], prop.get('format'))
        elif '$ref' in prop:
            # 处理引用类型，使用大驼峰格式的模型名
            ref_path = prop['$ref'].split('/')[-1]
            field_type = to_pascal_case(ref_path)
        else:
            field_type = 'any'
        
        fields.append(Field(name=name, type=field_type, description=field_description, required=required))
    
    # 使用大驼峰格式的模型名
    model_name = to_pascal_case(model_name)
    
    return Model(name=model_name, fields=fields, description=description)


def parse_components(parser):
    """解析OAS components中的schemas为Model对象列表"""
    models = []
    components = parser.get('components', {})
    
    # 处理字典格式
    schemas = components.get('schemas', {})
    for name, schema in schemas.items():
        model = parse_schema(schema, name, components)
        models.append(model)
    
    return models, components


def extract_domain_from_path(path):
    """从路径中提取域名"""
    parts = path.strip('/').split('/')
    if parts:
        return parts[0]
    return 'default'


def parse_paths(parser):
    """解析OAS paths为Endpoint对象和Domain对象"""
    domain_map = {}
    
    # 获取所有组件和模型
    all_models, components = parse_components(parser)
    
    # 创建模型名称到模型对象的映射（同时包含原始名称和大驼峰格式名称）
    model_map = {}
    for model in all_models:
        model_map[model.name] = model
        # 也添加原始模型名作为键，以便在引用时能找到
        original_name = model.name  # 模型名已经是大驼峰格式了
        model_map[original_name] = model
    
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
            
            # 仅提取GET详情接口的响应模型（路径中包含{id}）
            if method.lower() == 'get' and '{' in path:
                responses = operation.get('responses', {})
                for status, response in responses.items():
                    if isinstance(status, str) and status.startswith('2'):  # 只处理成功响应
                        content = response.get('content', {})
                        if 'application/json' in content:
                            schema = content['application/json'].get('schema', {})
                            if '$ref' in schema:
                                # 解析引用的模型名
                                ref_path = schema['$ref'].split('/')
                                if ref_path[0] == '#':
                                    model_name = ref_path[-1]  # 获取模型名
                                    
                                    # 查找对应的模型（同时尝试原始名称和大驼峰格式名称）
                                    model = None
                                    if model_name in model_map:
                                        model = model_map[model_name]
                                    else:
                                        model_name_pascal = to_pascal_case(model_name)
                                        if model_name_pascal in model_map:
                                            model = model_map[model_name_pascal]
                                    
                                    if model:
                                        # 检查模型是否已经添加到该域名下
                                        if model not in domain_map[domain_name]['models']:
                                            domain_map[domain_name]['models'].append(model)
                                        
                                        # 解析模型内部的引用（如ConfigRecordResponse中的data字段引用ConfigRecord）
                                        for field in model.fields:
                                            # 如果字段类型是另一个模型的名称，也添加到该域名下
                                            if field.type in model_map:
                                                referenced_model = model_map[field.type]
                                                if referenced_model not in domain_map[domain_name]['models']:
                                                    domain_map[domain_name]['models'].append(referenced_model)
    
    # 如果某个域名没有找到任何模型，创建一个默认模型
    for name, domain in domain_map.items():
        if not domain['models']:
            default_model = Model(
                name=name.capitalize(),
                fields=[
                    Field(name="id", type="string", required=True),
                    Field(name="documentId", type="string", required=True),

                    Field(name="createdAt", type="Date", required=True),
                    Field(name="updatedAt", type="Date", required=True),
                ],
                description=f"{name} 模型"
            )
            domain['models'] = [default_model]
    
    # 转换为Domain对象列表
    domains = []
    for name, data in domain_map.items():
        domains.append(Domain(name=name, endpoints=data['endpoints'], models=data['models']))
    
    return domains


def generate_code(context, overwrite=False, filter_pattern=None, include=None):
    """根据GenerationContext生成代码"""
    # 设置Jinja2环境
    template_dir = os.path.join(os.path.dirname(__file__), 'templates')
    env = Environment(loader=FileSystemLoader(template_dir))
    print(f'include: {include}')
    print(f'filter_pattern: {filter_pattern}')
    # 为每个域名生成代码
    for domain in context.domains:
        # 根据include参数过滤域名，如果存在则只生成包含的域名
        if include:
            if domain.name not in include:
                continue
        # 根据filter_pattern过滤域名
        elif filter_pattern:
            if not re.search(filter_pattern, domain.name):
                continue
        domain_dir = os.path.join(context.output_dir, domain.name)
        os.makedirs(domain_dir, exist_ok=True)
        os.makedirs(os.path.join(domain_dir, f'[{domain.document_id_field}]'), exist_ok=True)
        
        # 生成client.ts
        client_template = env.get_template('client.ts.jinja2')
        client_content = client_template.render(
            domain_name=domain.name
        )
        client_file_path = os.path.join(domain_dir, 'client.ts')
        if not os.path.exists(client_file_path) or overwrite:
            print(f"[存在]正在生成 {client_file_path}...")
            with open(client_file_path, 'w', encoding='utf-8') as f:
                f.write(client_content)
        else:
            print(f"文件 {client_file_path} 已存在，跳过生成")

      
        
        # 生成models.ts
        models_template = env.get_template('models.ts.jinja2')
        models_content = models_template.render(
            domain_name=domain.name,
            models=[i for i in domain.models if not 'responseRecord ' in i.name]
        )
        models_file_path = os.path.join(domain_dir, 'models.ts')
        if not os.path.exists(models_file_path) or overwrite:
            with open(models_file_path, 'w', encoding='utf-8') as f:
                f.write(models_content)
        else:
            print(f"文件 {models_file_path} 已存在，跳过生成")
        
        # 生成route.ts (list)
        route_list_template = env.get_template('route.list.ts.jinja2')
        route_list_content = route_list_template.render(
            domain_name=domain.name
        )
        route_file_path = os.path.join(domain_dir, 'route.ts')
        if not os.path.exists(route_file_path) or overwrite:
            with open(route_file_path, 'w', encoding='utf-8') as f:
                f.write(route_list_content)
        else:
            print(f"文件 {route_file_path} 已存在，跳过生成")
        
        # 生成route.ts (detail)
        route_detail_template = env.get_template('route.detail.ts.jinja2')
        route_detail_content = route_detail_template.render(
            domain_name=domain.name,
            document_id_field=domain.document_id_field
        )
        route_detail_file_path = os.path.join(domain_dir, f'[{domain.document_id_field}]', 'route.ts')
        if not os.path.exists(route_detail_file_path) or overwrite:
            with open(route_detail_file_path, 'w', encoding='utf-8') as f:
                f.write(route_detail_content)
        else:
            print(f"文件 {route_detail_file_path} 已存在，跳过生成")
        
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
        
        type_md_file_path = os.path.join(domain_dir, 'TYPE.md')
        if not os.path.exists(type_md_file_path) or overwrite:
            with open(type_md_file_path, 'w', encoding='utf-8') as f:
                f.write(type_md_content)
        else:
            print(f"文件 {type_md_file_path} 已存在，跳过生成")


def generate_from_oas(source, output_dir='.', overwrite=False, filter_pattern=None, include=None):
    """从OAS源生成代码"""
    # 获取OAS内容（返回解析后的字典）
    parser = get_oas_content(source)
    
    # 解析OAS内容
    domains = parse_paths(parser)
    
    # 创建GenerationContext
    context = GenerationContext(domains=domains, output_dir=output_dir)
    
    # 生成代码
    generate_code(context, overwrite, filter_pattern, include)
    
    return domains