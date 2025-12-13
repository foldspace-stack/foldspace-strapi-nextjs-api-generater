#!/usr/bin/env python
# -*- coding: utf-8 -*-

from openapi_parser import parse_from_path, parse_from_file
import json

def test_parser():
    # 测试一个简单的 OAS 文件
    test_oas = {
        "openapi": "3.0.0",
        "info": {
            "title": "Test API",
            "version": "1.0.0"
        },
        "paths": {
            "/api/users": {
                "get": {
                    "summary": "Get all users",
                    "responses": {
                        "200": {
                            "description": "A list of users",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "$ref": "#/components/schemas/User"
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },
        "components": {
            "schemas": {
                "User": {
                    "type": "object",
                    "properties": {
                        "id": {
                            "type": "string",
                            "description": "User ID"
                        },
                        "name": {
                            "type": "string",
                            "description": "User name"
                        }
                    },
                    "required": ["id", "name"]
                }
            }
        }
    }
    
    # 将测试 OAS 写入临时文件
    with open("test_oas.json", "w") as f:
        json.dump(test_oas, f)
    
    # 使用 openapi-parser 解析
    openapi = parse_from_path("test_oas.json")
    
    # 查看解析结果的结构
    print("OpenAPI Info:")
    print(f"Title: {openapi.info.title}")
    print(f"Version: {openapi.info.version}")
    
    print("\nPaths:")
    for path in openapi.paths:
        print(f"Path: {path.url}")
        for operation in path.operations:
            print(f"  Operation: {operation.method}")
            print(f"  Summary: {operation.summary}")
    
    print("\nComponents:")
    for schema in openapi.components.schemas:
        print(f"Schema: {schema.name}")
        print(f"  Type: {schema.type}")
        print(f"  Properties: {[prop.name for prop in schema.properties]}")

if __name__ == "__main__":
    test_parser()
