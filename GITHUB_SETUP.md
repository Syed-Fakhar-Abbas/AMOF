# GitHub Setup Guide

This guide will help you push the AMOF Validation project to GitHub.

## Prerequisites

- Git installed on your system
- GitHub account
- GitHub repository created (empty repository)

## Step-by-Step Instructions

### 1. Create GitHub Repository

1. Go to [GitHub](https://github.com)
2. Click the "+" icon → "New repository"
3. Name it: `amof-validation-phd` (or your preferred name)
4. Choose visibility (Public/Private)
5. **Do NOT** initialize with README, .gitignore, or license (we already have these)
6. Click "Create repository"

### 2. Initialize Git Repository

Open terminal in the project root directory:

```bash
cd /home/sajjad/Downloads/amof-validation-phd1

# Initialize git repository
git init

# Add all files (respects .gitignore)
git add .

# Create initial commit
git commit -m "Initial commit: AMOF validation framework

- Complete experiment suite for comparing autoscaling approaches
- ML-based adaptive controller (RFC + DQN)
- Statistical analysis and visualization tools
- Comprehensive documentation"

# Rename branch to main (if needed)
git branch -M main
```

### 3. Connect to GitHub

Replace `YOUR_USERNAME` with your GitHub username:

```bash
# Add remote repository
git remote add origin https://github.com/YOUR_USERNAME/amof-validation-phd.git

# Verify remote
git remote -v
```

### 4. Push to GitHub

```bash
# Push to GitHub
git push -u origin main
```

If prompted for credentials:
- **Username**: Your GitHub username
- **Password**: Use a Personal Access Token (not your GitHub password)
  - Generate token: GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
  - Scopes needed: `repo` (full control of private repositories)

### 5. Verify Upload

1. Go to your GitHub repository page
2. Verify files are uploaded:
   - ✅ README.md
   - ✅ LICENSE
   - ✅ .gitignore
   - ✅ scripts/ directory
   - ✅ baselines/ directory
   - ✅ CONTRIBUTING.md
   - ✅ .github/workflows/ci.yml

3. Verify large files are excluded:
   - ❌ data/raw/*.csv (should not appear)
   - ❌ data/models/*.pkl (should not appear)
   - ❌ logs/*.log (should not appear)

## Updating Repository

After making changes:

```bash
# Check status
git status

# Add changes
git add .

# Commit changes
git commit -m "Description of changes"

# Push changes
git push origin main
```

## Troubleshooting

### Authentication Issues

If you get authentication errors:

1. **Use Personal Access Token**:
   ```bash
   git remote set-url origin https://YOUR_TOKEN@github.com/YOUR_USERNAME/amof-validation-phd.git
   ```

2. **Or use SSH** (if you have SSH keys set up):
   ```bash
   git remote set-url origin git@github.com:YOUR_USERNAME/amof-validation-phd.git
   ```

### Large File Issues

If you accidentally try to commit large files:

```bash
# Remove from staging
git reset HEAD <file>

# Remove from git tracking (but keep locally)
git rm --cached <file>

# Commit the removal
git commit -m "Remove large files"
```

### Check What Will Be Pushed

Before pushing, check what files will be included:

```bash
# See what will be committed
git status

# See file sizes
git ls-files | xargs ls -lh | sort -k5 -hr | head -20
```

## Repository Size Guidelines

GitHub has limits:
- **Recommended**: Keep repository under 1GB
- **Hard limit**: 100GB per repository
- **File size limit**: 100MB per file (warning at 50MB)

Our `.gitignore` excludes:
- Large data files (CSV, JSON)
- Trained models (.pkl, .pth)
- Log files
- Python cache files

## Next Steps

After pushing to GitHub:

1. **Update README.md**: Replace `YOUR_USERNAME` with your actual GitHub username
2. **Add repository description**: On GitHub, add a description
3. **Add topics/tags**: Add relevant topics like `kubernetes`, `microservices`, `autoscaling`, `machine-learning`
4. **Enable GitHub Actions**: CI workflow will run automatically on pushes
5. **Create releases**: Tag important versions

## Repository Settings

Recommended GitHub repository settings:

1. **Settings → General**:
   - Enable "Issues"
   - Enable "Discussions" (optional)
   - Enable "Wikis" (optional)

2. **Settings → Actions → General**:
   - Enable "Allow all actions and reusable workflows"

3. **Settings → Branches**:
   - Add branch protection rule for `main` branch (optional)

## License

The project uses MIT License. Make sure the LICENSE file is properly formatted and includes your copyright information.

## Contact

If you encounter issues, check:
- GitHub documentation: https://docs.github.com
- Git documentation: https://git-scm.com/doc

