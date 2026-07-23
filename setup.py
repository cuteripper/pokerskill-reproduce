from setuptools import setup, find_packages

setup(
    name="pokerskill-reproduce",
    version="1.0.0",
    description="PokerSkill: LLMs Can Play Expert-Level Poker without Training or Solvers",
    long_description="Reproduction of PokerSkill paper (arXiv:2605.30094). A training-free and solver-free framework that enables frontier LLMs to play expert-level heads-up no-limit Texas hold'em (HUNL).",
    author="Reproduction",
    author_email="",
    packages=find_packages(),
    install_requires=[
        "openai>=1.0.0",
        "pypdf>=6.0.0",
    ],
    extras_require={
        "dev": ["pytest"],
    },
    entry_points={
        "console_scripts": [
            "pokerskill=pokerskill.cli:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.9",
)
