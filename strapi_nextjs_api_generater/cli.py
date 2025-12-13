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
    
    args = parser.parse_args()
    
    try:
        print(f'正在从 {args.source} 加载OAS定义...')
        domains = generate_from_oas(args.source, args.output)
        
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