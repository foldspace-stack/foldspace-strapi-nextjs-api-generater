#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import sys

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from strapi_nextjs_api_generater.generate import generate_from_oas

def main():
    # Define the path to the test OAS file
    test_oas_path = os.path.join(os.path.dirname(__file__), 'test-oas.json')
    
    # Define the output directory
    output_dir = os.path.join(os.path.dirname(__file__), 'test-output')
    
    # Generate the code
    print(f"Generating code from {test_oas_path} to {output_dir}...")
    domains = generate_from_oas(test_oas_path, output_dir)
    
    print(f"Generated code for {len(domains)} domains:")
    for domain in domains:
        print(f"  - {domain.name}: {len(domain.endpoints)} endpoints, {len(domain.models)} models")
    
    print(f"Code generation completed successfully!")
    
if __name__ == "__main__":
    main()