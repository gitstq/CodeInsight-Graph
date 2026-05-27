"""
CodeInsight-Graph - 轻量级代码知识图谱可视化交互引擎
"""

from setuptools import setup, find_packages

setup(
    name="codeinsight-graph",
    version="1.0.0",
    description="轻量级代码知识图谱可视化交互引擎",
    author="CodeInsight Team",
    license="MIT",
    python_requires=">=3.8",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    package_data={
        "": ["../templates/*.html"],
    },
    include_package_data=True,
    entry_points={
        "console_scripts": [
            "codeinsight=cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries",
        "Topic :: Software Development :: Visualization",
    ],
)
