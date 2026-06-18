#!/usr/bin/env python3
from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="speeddl",
    version="1.1.0",
    author="Taslimul Hasan Toufique",
    description="A powerful download manager for Linux with multi-threaded downloads",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/THToufique/speeddl",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: POSIX :: Linux",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Internet",
        "Topic :: Utilities",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "speeddl=speeddl.main:main",
            "speeddl-native-host=speeddl.browser.native_host:main",
        ],
    },
    package_data={
        "speeddl": ["resources/icons/*.png"],
    },
    include_package_data=True,
)
