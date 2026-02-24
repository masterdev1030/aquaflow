from setuptools import setup, find_packages

setup(
    name="aquaflow",
    version="0.4.1",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "numpy>=1.21",
    ],
    extras_require={
        "plots": ["matplotlib>=3.5"],
    },
    entry_points={
        "console_scripts": [
            "aquaflow=main:main",
        ],
    },
    author="Cedar Creek Utilities",
    description="Water treatment plant monitoring and optimization toolkit",
)
