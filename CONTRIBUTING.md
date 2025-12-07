# Contributing to AMOF Validation Project

Thank you for your interest in contributing to the AMOF Validation project!

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/YOUR_USERNAME/amof-validation-phd.git`
3. Create a branch: `git checkout -b feature/your-feature-name`
4. Make your changes
5. Test your changes
6. Commit: `git commit -m "Add your feature"`
7. Push: `git push origin feature/your-feature-name`
8. Open a Pull Request

## Development Guidelines

### Code Style

- **Python**: Follow PEP 8 style guide
  - Use 4 spaces for indentation
  - Maximum line length: 120 characters
  - Use descriptive variable names
  
- **Shell Scripts**: 
  - Use consistent formatting
  - Add comments for complex logic
  - Use `set -e` for error handling

- **YAML**: Follow Kubernetes best practices

### Testing

Before submitting a PR:

1. Run the quick test suite:
   ```bash
   cd scripts
   ./run_experiments_master.sh
   # Choose option 4 (Quick test)
   ```

2. Verify scripts execute without errors:
   ```bash
   python3 -m py_compile scripts/*.py
   ```

3. Check that analysis produces expected outputs

### Documentation

- Update README.md if you add new features
- Add docstrings to new Python functions/classes
- Update comments in shell scripts

### Commit Messages

Use clear, descriptive commit messages:
- `Add feature: [description]`
- `Fix bug: [description]`
- `Update docs: [description]`
- `Refactor: [description]`

## Reporting Issues

When reporting issues, please include:

1. **Description**: Clear description of the issue
2. **Steps to Reproduce**: Detailed steps to reproduce the problem
3. **Expected Behavior**: What you expected to happen
4. **Actual Behavior**: What actually happened
5. **Environment**: 
   - OS version
   - Python version
   - MicroK8s version
   - Any relevant configuration

## Feature Requests

For feature requests:

1. Check if the feature already exists
2. Open an issue describing:
   - The feature you'd like
   - Why it would be useful
   - How it might work

## Code Review Process

1. All PRs require review
2. Address review comments promptly
3. Ensure CI checks pass
4. Keep PRs focused (one feature/fix per PR)

## Questions?

Feel free to open an issue for questions or discussions!

