# Contributing to Nagios TUI

First off, thank you for considering contributing to Nagios TUI! It's people like you that make Nagios TUI such a great tool.

## Code of Conduct

By participating in this project, you are expected to uphold our Code of Conduct. Please report unacceptable behavior to the project maintainers.

## How Can I Contribute?

### Reporting Bugs

- Check the [issue tracker](https://github.com/edulog87/nagios-tui/issues) to see if the bug has already been reported.
- If you can't find an open issue addressing the problem, open a new one.
- Include a clear title and description, as much relevant information as possible, and a code sample or an executable test case demonstrating the expected behavior that is not occurring.

### Suggesting Enhancements

- Check the [issue tracker](https://github.com/edulog87/nagios-tui/issues) to see if the enhancement has already been suggested.
- Open a new issue and describe the feature you would like to see, why it would be useful, and how it should work.

### Pull Requests

- Fill in the required template (if any).
- Do not include more than one feature or bug fix per pull request.
- Include screenshots or GIFs for UI changes.
- Ensure that your code follows the project's style and passes all tests.

## Local Development Setup

To start developing Nagios TUI locally, follow these steps:

### Prerequisites

- **Python 3.10** or higher.
- `pip` and `venv` (usually included with Python).
- `make` (standard on most Linux/macOS systems).

### Setting Up Your Environment

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/edulog87/nagios-tui.git
    cd nagios-tui
    ```

2.  **Create and activate a virtual environment**:
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install development dependencies**:
    We use a `Makefile` to simplify common tasks.
    ```bash
    make dev
    ```
    *This will install the package in editable mode with all development dependencies (pytest, ruff, mypy, etc.).*

### Development Workflow

- **Run the application** (directly from source):
  ```bash
  make run
  ```

- **Run tests**:
  ```bash
  make test
  ```

- **Run linting and type checking**:
  ```bash
  make lint
  ```
  *We use `ruff` for linting and `mypy` for static type checking.*

- **Clean temporary files**:
  ```bash
  make clean
  ```

## Project Structure

- `src/nagios_tui/`: Main source code.
  - `models/`: Data models and Nagios objects.
  - `screens/`: Textual screen definitions.
  - `widgets/`: Reusable UI components.
  - `client.py`: Nagios API client logic.
- `tests/`: Unit and integration tests.

## Coding Standards

- Follow [PEP 8](https://www.python.org/dev/peps/pep-0008/).
- Use type hints for all function signatures.
- Write docstrings for classes and public methods.
- Keep functions small and focused on a single task.

## Licensing

By contributing, you agree that your contributions will be licensed under its MIT License.
