from setuptools import find_packages, setup

setup(
    name="codepilot",
    version="0.1.0",
    description="CLI tool that uses a local Ollama model to explain code, generate tests, and find bugs.",
    packages=find_packages(include=["ollama_cli", "ollama_cli.*"]),
    install_requires=["requests>=2.31.0"],
    python_requires=">=3.9",
    entry_points={
        "console_scripts": [
            "codepilot=ollama_cli.cli:main",
        ],
    },
)
