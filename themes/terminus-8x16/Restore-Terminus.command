#!/bin/zsh
set -eu
cd "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v python3 >/dev/null || ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'; then
    echo 'Установи Python 3.9 или новее с python.org и запусти файл повторно.'
    exit 1
fi
exec python3 -u deploy.py restore
