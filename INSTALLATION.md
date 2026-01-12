# Installation Guide (Python + Django)

This project is a Django REST API. The `README.md` shows the project setup steps (venv, install requirements, migrate, run).

This guide is **WSL2 (Ubuntu/Linux) first**, since that’s the expected dev environment here. Other OS notes are at the bottom.

## Supported Versions

- **Python**: 3.10+ (project README lists it as tested on **3.13.6**)
- **Django**: installed via `requirements.txt` (currently **5.1.4**)

## WSL2 notes (recommended setup)

- **Work from the Linux filesystem** (example: `/home/<you>/...`) for best performance, not from `/mnt/c/...`.
- These commands assume an **Ubuntu/Debian**-based WSL2 distro (uses `apt`).
- Quick check you’re in WSL: `uname -a` typically includes `microsoft` / `WSL2`.
- When you run `python manage.py runserver`, open the API in your Windows browser at `http://localhost:8000/` (WSL2 forwards localhost by default).

## 1) Install Python + pip

### Option A (recommended on WSL2/Ubuntu): system Python

```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv
python3 --version
pip3 --version
```

If you need a newer Python than your distro provides, consider Option B (pyenv).

### Option B: pyenv (good for Python 3.13.x)

Install build dependencies:

```bash
sudo apt update
sudo apt install -y \
  build-essential curl git \
  libssl-dev zlib1g-dev libbz2-dev libreadline-dev libsqlite3-dev \
  libncursesw5-dev xz-utils tk-dev libxml2-dev libxmlsec1-dev libffi-dev liblzma-dev
```

Install pyenv:

```bash
curl https://pyenv.run | bash
```

Then add pyenv to your shell startup (example for bash):

```bash
echo 'export PYENV_ROOT="$HOME/.pyenv"' >> ~/.bashrc
echo 'command -v pyenv >/dev/null || export PATH="$PYENV_ROOT/bin:$PATH"' >> ~/.bashrc
echo 'eval "$(pyenv init -)"' >> ~/.bashrc
source ~/.bashrc
```

Install and select Python:

```bash
pyenv install 3.13.6
pyenv local 3.13.6
python --version
```

## 2) Create + activate a virtual environment

From the repo root (where `manage.py` is):

```bash
python3 -m venv venv
```

Activate:

```bash
source venv/bin/activate
```

Upgrade packaging tools:

```bash
python -m pip install --upgrade pip setuptools wheel
```

## 3) Install Django + project dependencies

```bash
pip install -r requirements.txt
```

Quick sanity checks:

```bash
python -m django --version
python manage.py check
```

## 4) Database + run server

```bash
python manage.py migrate
python manage.py runserver
```

Optional sample data:

```bash
python manage.py seed_data
```

### Create a starter admin (recommended)

If you want a guaranteed admin login + API token without seeding sample rides/events:

```bash
python manage.py create_starter_admin
```

Default credentials:
- **Email**: `admin@example.com`
- **Password**: `adminpass123`

Admin UI:
- `http://localhost:8000/admin/`

## 5) (Optional) Environment variables

This project uses `python-dotenv` and will load a `.env` file automatically.

Create `.env` in the repo root if you want to override defaults:

```env
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

## Troubleshooting

### “Couldn’t import Django… Did you forget to activate a virtual environment?”

- Ensure your venv is activated: `source venv/bin/activate`
- Ensure dependencies are installed: `pip install -r requirements.txt`

### “ModuleNotFoundError: No module named 'drf_spectacular'”

- Run `pip install -r requirements.txt` again
- If it still fails, your `requirements.txt` is missing `drf-spectacular` (the project uses `drf_spectacular` for Swagger/ReDoc).

### “pip: command not found”

- Ubuntu/WSL: `sudo apt install -y python3-pip`
- Or use `python -m pip ...` instead of `pip ...`

### Port already in use

Run on a different port:

```bash
python manage.py runserver 8001
```

## Other OS (appendix)

### macOS (Homebrew)

```bash
brew install python@3.13
python3 --version
pip3 --version
```

### Windows (without WSL)

- Install Python from the Microsoft Store or `python.org`
- Ensure “Add python.exe to PATH” is enabled

PowerShell:

```powershell
python --version
pip --version
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
