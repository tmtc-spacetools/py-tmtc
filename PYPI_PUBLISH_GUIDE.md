# Publishing py-tmtc to PyPI

This guide explains how to publish the `tmtc` package to the Python Package Index (PyPI).

## Prerequisites

### 1. Create PyPI Account

1. **Production PyPI**: Create an account at [https://pypi.org/account/register/](https://pypi.org/account/register/)
2. **Test PyPI** (recommended for first-time publishing): Create an account at [https://test.pypi.org/account/register/](https://test.pypi.org/account/register/)

### 2. Install Build Tools

```bash
pip install --upgrade build twine
```

- `build`: Creates the distribution packages (wheel and source distribution)
- `twine`: Securely uploads packages to PyPI

### 3. Configure API Token (Recommended)

Using API tokens is more secure than using passwords.

#### Create API Token:
1. Log in to [https://pypi.org](https://pypi.org) (or [https://test.pypi.org](https://test.pypi.org))
2. Go to Account Settings → API tokens
3. Click "Add API token"
4. Set scope to "Entire account" (or specific project after first upload)
5. Copy the token (starts with `pypi-`)

#### Configure Token:
Create or edit `~/.pypirc`:

```ini
[pypi]
username = __token__
password = pypi-AgEIcHlwaS5vcmc...YOUR_TOKEN_HERE

[testpypi]
username = __token__
password = pypi-AgENdGVzdC5weXBpLm9yZw...YOUR_TEST_TOKEN_HERE
```

Set permissions:
```bash
chmod 600 ~/.pypirc
```

## Pre-Publication Checklist

Before publishing, ensure:

### 1. Version Number
Check and update version in [pyproject.toml:7](pyproject.toml#L7):
```toml
version = "0.1.0"  # Update as needed
```

Follow [Semantic Versioning](https://semver.org/):
- `MAJOR.MINOR.PATCH` (e.g., `1.0.0`)
- Increment MAJOR for breaking changes
- Increment MINOR for new features
- Increment PATCH for bug fixes

### 2. Package Metadata
Verify metadata in [pyproject.toml](pyproject.toml):
- Package name (`name = "tmtc"`)
- Description
- Author information
- License
- Keywords
- Classifiers
- URLs (GitHub, documentation)

### 3. README and Documentation
- Ensure [README.md](README.md) is up to date
- Check all documentation files
- Verify examples work

### 4. License
- Confirm [LICENSE](LICENSE) file exists
- Verify license type in [pyproject.toml:11](pyproject.toml#L11)

### 5. Clean Repository
```bash
# Check git status
git status

# Ensure all changes are committed
git add .
git commit -m "Prepare for PyPI release v0.1.0"

# Tag the release
git tag -a v0.1.0 -m "Release version 0.1.0"
```

### 6. Run Tests
```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run all tests
pytest tests/

# Check code quality
black --check .
ruff check .
mypy src/tmtc/
```

## Building the Package

### 1. Clean Previous Builds
```bash
# Remove old build artifacts
rm -rf dist/ build/ src/*.egg-info
```

### 2. Build Distribution Packages
```bash
python -m build
```

This creates:
- `dist/tmtc-0.1.0.tar.gz` - Source distribution
- `dist/tmtc-0.1.0-py3-none-any.whl` - Wheel distribution

### 3. Verify Build
```bash
# Check the contents
tar -tzf dist/tmtc-0.1.0.tar.gz
unzip -l dist/tmtc-0.1.0-py3-none-any.whl

# Verify package metadata
twine check dist/*
```

Expected output:
```
Checking dist/tmtc-0.1.0.tar.gz: PASSED
Checking dist/tmtc-0.1.0-py3-none-any.whl: PASSED
```

## Publishing to PyPI

### Option 1: Test PyPI First (Recommended)

Upload to Test PyPI to verify everything works:

```bash
twine upload --repository testpypi dist/*
```

Or without `~/.pypirc`:
```bash
twine upload --repository-url https://test.pypi.org/legacy/ dist/*
```

### Test the Upload:
```bash
# Create a test environment
python -m venv test_env
source test_env/bin/activate  # On Windows: test_env\Scripts\activate

# Install from Test PyPI
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ tmtc

# Test the package
python -c "from tmtc.core import TMTCHandler; print('Import successful!')"

# Deactivate and clean up
deactivate
rm -rf test_env
```

### Option 2: Upload to Production PyPI

Once you've tested on Test PyPI:

```bash
twine upload dist/*
```

Or with explicit repository:
```bash
twine upload --repository pypi dist/*
```

You'll see output like:
```
Uploading distributions to https://upload.pypi.org/legacy/
Uploading tmtc-0.1.0-py3-none-any.whl
100% ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 50.0/50.0 kB • 00:00 • ?
Uploading tmtc-0.1.0.tar.gz
100% ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 45.0/45.0 kB • 00:00 • ?

View at:
https://pypi.org/project/tmtc/0.1.0/
```

## Post-Publication

### 1. Verify Package
Visit your package page:
- Production: `https://pypi.org/project/tmtc/`
- Test: `https://test.pypi.org/project/tmtc/`

Check:
- Description renders correctly
- Links work
- Classifiers are correct

### 2. Install from PyPI
```bash
# In a fresh environment
pip install tmtc

# With optional dependencies
pip install tmtc[serial]
pip install tmtc[all]
```

### 3. Push Git Tags
```bash
git push origin main
git push origin v0.1.0
```

### 4. Create GitHub Release
1. Go to GitHub repository
2. Click "Releases" → "Create a new release"
3. Select tag `v0.1.0`
4. Add release notes
5. Attach distribution files (optional)

### 5. Update Documentation
- Update installation instructions in [README.md](README.md)
- Add changelog entry
- Update version references

## Updating the Package

For subsequent releases:

```bash
# 1. Update version in pyproject.toml
# 2. Make changes and commit
git add .
git commit -m "Release v0.2.0"
git tag -a v0.2.0 -m "Release version 0.2.0"

# 3. Clean and rebuild
rm -rf dist/
python -m build

# 4. Check build
twine check dist/*

# 5. Upload
twine upload dist/*

# 6. Push changes
git push origin main
git push origin v0.2.0
```

## Automation with GitHub Actions (Optional)

Create `.github/workflows/publish.yml`:

```yaml
name: Publish to PyPI

on:
  release:
    types: [published]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4

    - name: Set up Python
      uses: actions/setup-python@v5
      with:
        python-version: '3.x'

    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install build twine

    - name: Build package
      run: python -m build

    - name: Check package
      run: twine check dist/*

    - name: Publish to PyPI
      env:
        TWINE_USERNAME: __token__
        TWINE_PASSWORD: ${{ secrets.PYPI_API_TOKEN }}
      run: twine upload dist/*
```

Add `PYPI_API_TOKEN` to GitHub repository secrets.

## Troubleshooting

### Package Name Conflict
If `tmtc` is already taken:
1. Choose a different name (e.g., `py-tmtc`, `tmtc-framework`)
2. Update `name` in [pyproject.toml:6](pyproject.toml#L6)
3. Update import statements if necessary

### Upload Errors
```bash
# Check for existing version
# You cannot re-upload the same version number
# Increment version and rebuild

# Check authentication
twine upload --verbose dist/*
```

### Build Issues
```bash
# Ensure setuptools is updated
pip install --upgrade setuptools wheel build

# Verify pyproject.toml syntax
python -c "import tomli; tomli.load(open('pyproject.toml', 'rb'))"
```

### Missing Files in Package
Check [MANIFEST.in](MANIFEST.in) to include additional files:
```
include LICENSE
include README.md
include requirements.txt
recursive-include src/tmtc *.py
```

## Best Practices

1. **Always test on Test PyPI first**
2. **Use semantic versioning**
3. **Never delete published releases** (PyPI doesn't allow re-uploading)
4. **Keep detailed changelog**
5. **Tag releases in git**
6. **Use API tokens instead of passwords**
7. **Test package installation in clean environment**
8. **Document breaking changes**

## Resources

- [Python Packaging User Guide](https://packaging.python.org/)
- [PyPI Help](https://pypi.org/help/)
- [Setuptools Documentation](https://setuptools.pypa.io/)
- [Twine Documentation](https://twine.readthedocs.io/)
- [Semantic Versioning](https://semver.org/)

## Quick Reference

```bash
# Complete publishing workflow
rm -rf dist/
python -m build
twine check dist/*
twine upload --repository testpypi dist/*  # Test first
twine upload dist/*                         # Production

# Version updates
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin main
git push origin v0.1.0
```
