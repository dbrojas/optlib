from setuptools import setup

setup(
    name="optlib",
    version="0.8.0",
    description="A library for financial options pricing written in Python.",
    url="http://github.com/bartolomed/optlib",
    author="Davis Edwards & Daniel Rojas",
    packages=["optlib"],
    python_requires=">=3.8",
    install_requires=["numpy>=1.17", "scipy>=1.5"],
    zip_safe=False
)
