import io
import os
import re

from setuptools import find_packages
from setuptools import setup


def read(filename):
    filename = os.path.join(os.path.dirname(__file__), filename)
    text_type = type(u"")
    with io.open(filename, mode="r", encoding='utf-8') as fd:
        return re.sub(text_type(r':[a-z]+:`~?(.*?)`'), text_type(r'``\1``'), fd.read())


setup(
    name="foldspace-strapi-nextjs-api-generater",
    version="1.0.0",
    url="https://github.com/yishenggudou/foldspace-strapi-nextjs-api-generater",
    license='MIT',

    author="yishenggudou",
    author_email="yishenggudou@gmail.com",

    description="根据 OpenAPI Specification (OAS) 定义自动生成 Next.js API 文件的工具",
    long_description=read("README.rst"),

    packages=find_packages(exclude=('tests',)),

    package_data={
        'strapi_nextjs_api_generater.generate': ['templates/*'],
    },

    install_requires=[
        line.strip() for line in open('requirements.txt').readlines() if line.strip()
    ],
    
    extras_require={
        'dev': [
            'pytest',
        ],
    },

    entry_points={
        'console_scripts': [
            'strapi-nextjs-api-generate=strapi_nextjs_api_generater.cli:main',
            'strapi-nextjs-generate=strapi_nextjs_api_generater.cli:main',

        ],
    },

    scripts=[
        'strapi_nextjs_api_generater/strapi-helper-cli.py',
    ],

    classifiers=[
        'Development Status :: 4 - Beta',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Programming Language :: Python :: 3.13',
    ],
)
