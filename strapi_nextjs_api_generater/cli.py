#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @time    : 2025/9/13
# @author  : timger/yishenggudou

import argparse
import sys
from .generate.oas_generate import generate_from_oas


def main():
    """命令行接口主函数"""
    parser = argparse.ArgumentParser(
        description='根据OAS定义生成Next.js API文件'
    )
    
    parser.add_argument(
        'source',
        help='OAS文件的URL或本地路径'
    )
    
    parser.add_argument(
        '-o', '--output',
        default='.',
        help='输出目录，默认为当前目录'
    )
    
    parser.add_argument(
        '-v', '--version',
        action='version',
        version='%(prog)s 1.0.0'
    )
    
    parser.add_argument(
        '-w', '--overwrite',
        action='store_true',
        default=False,
        help='覆盖已存在的文件，默认为False'
    )
    
    parser.add_argument(
        '--filter-pattern',
        default=None,
        help='正则表达式模式，用于过滤要生成的域名'
    )
    
    parser.add_argument(
        '--include',
        action='append',
        default=None,
        help='要包含的域名，可多次使用该参数传入多个域名'
    )
    
    args = parser.parse_args()
    
    try:
        print(f'正在从 {args.source} 加载OAS定义...')
        print(f'include: {args.include}')
        domains = generate_from_oas(args.source, args.output, args.overwrite, args.filter_pattern, args.include)
        
        print('\n生成成功！已生成以下域名的API文件：')
        for domain in domains:
            print(f'  - {domain.name}')
            print(f'    模型数量: {len(domain.models)}')
            print(f'    端点数量: {len(domain.endpoints)}')
        
        print(f'\n所有文件已生成到目录: {args.output}')
        
    except Exception as e:
        print(f'错误: {e}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()