#!/usr/bin/env bash
set -euo pipefail

# Ensure build artifacts start from a clean slate.
rm -rf dist build src/*.egg-info

python -m build

# Create a temporary virtual environment for installation and testing.
tmp_dir=$(mktemp -d)
trap 'rm -rf "${tmp_dir}"' EXIT

python -m venv "${tmp_dir}/venv"
venv_python="${tmp_dir}/venv/bin/python"
venv_pip="${tmp_dir}/venv/bin/pip"

# Install the freshly built wheel with its test dependencies and run the suite.
wheel_path=$(ls dist/dateexpr-*.whl | head -n1)
"${venv_pip}" install "${wheel_path}"
"${venv_pip}" install "${wheel_path}[test]"
PYTHONPATH='' "${venv_python}" -m pytest -q
