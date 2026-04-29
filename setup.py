from setuptools import setup, find_packages

setup(
    name="socratic-mentor",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "openai>=1.0.0",
        "python-dotenv>=1.0.0"
    ],
    author="SocraticMentor Team",
    description="AI-powered Socratic mentor for goal decomposition and planning",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
)