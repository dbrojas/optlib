from setuptools import setup

setup(
    name="optlib",
    version="0.5.1",
    description="A library for financial options pricing written in Python.",
    url="http://github.com/bartolomed/optlib",
    author="Davis Edwards & Daniel Rojas",
    packages=["optlib"],
    python_requires=">=3.8",
    install_requires=["scipy>=1.5", "pandas", "requests"],
    zip_safe=False
)
