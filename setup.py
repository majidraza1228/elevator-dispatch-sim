from setuptools import setup, find_packages

setup(
    name="elevator-simulation",
    version="0.1.0",
    packages=find_packages(),
    python_requires=">=3.10",
    entry_points={"console_scripts": ["elevator-sim=elevator.cli:main"]},
)
