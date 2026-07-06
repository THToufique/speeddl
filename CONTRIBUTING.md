# Contributing to SpeedDL

Thank you for your interest in contributing to SpeedDL! This document provides guidelines and instructions for contributing.

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/yourusername/speeddl.git`
3. Create a new branch: `git checkout -b feature/your-feature-name`
4. Make your changes
5. Test your changes
6. Commit with a descriptive message
7. Push to your fork
8. Create a Pull Request

## Development Setup

### Prerequisites

- Python 3.8 or higher
- Qt6 development libraries
- Git

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/speeddl.git
cd speeddl

# Create a virtual environment
python3 -m venv venv
source venv/bin/activate  # On Linux/Mac
# or
venv\Scripts\activate  # On Windows

# Install dependencies
pip install -r requirements.txt

# Install in development mode
pip install -e .
```

## Code Style

- Follow PEP 8 guidelines for Python code
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Keep functions focused and small
- Add comments for complex logic

## Project Structure

```
speeddl/
├── src/speeddl/          # Main source code
│   ├── core/             # Download engine
│   ├── gui/              # PyQt6 interface
│   ├── database/         # Database operations
│   ├── scheduler/        # Download scheduling
│   ├── browser/          # Browser integration
│   └── utils/            # Utility functions
├── browser-extension/    # Browser extensions
├── tests/                # Unit tests
└── docs/                 # Documentation
```

## Testing

Before submitting a PR, ensure your code passes all tests:

```bash
pytest tests/
```

## Commit Messages

Write clear and descriptive commit messages:

- Use present tense ("Add feature" not "Added feature")
- Keep the first line under 72 characters
- Provide details in the commit body if needed

Examples:
```
Add pause/resume functionality to downloads

Implement the ability to pause and resume downloads by tracking
chunk progress and allowing restart from last position.
```

## Pull Request Process

1. Update the README.md with details of changes if needed
2. Update documentation if you're adding new features
3. Ensure all tests pass
4. Your PR will be reviewed by maintainers
5. Address any feedback from reviewers
6. Once approved, your PR will be merged

## Feature Requests

Have an idea for a new feature? Open an issue with:

- Clear description of the feature
- Use cases and benefits
- Any implementation ideas (optional)

## Bug Reports

Found a bug? Open an issue with:

- Description of the bug
- Steps to reproduce
- Expected behavior
- Actual behavior
- System information (OS, Python version, etc.)
- Error messages or logs

## Code of Conduct

Be respectful and inclusive. We're all here to build something great together.

## Questions?

Feel free to open an issue for questions or reach out to the maintainers.

Thank you for contributing to SpeedDL!
