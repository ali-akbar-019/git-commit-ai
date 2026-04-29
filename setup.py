from setuptools import setup

setup(
    name="git-commit-ai",
    version="1.0.0",
    description="AI-powered git commit message generator using Gemini",
    author="Your Name",
    py_modules=["gcm"],
    python_requires=">=3.9",
    entry_points={
        "console_scripts": [
            "gcm=gcm:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "Operating System :: OS Independent",
    ],
)
