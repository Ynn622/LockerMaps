#!/bin/bash
set -e

# Give each server its own process group so shutdown also stops its workers.
set -m
cd -- "$(dirname "$0")"
backend_python=python3

usage() {
    printf '用法：./start.command [--venv]\n'
    printf '預設使用目前的 python3。加上 --venv 可使用 backend/.venv。\n'
}

case "$#" in
    0) ;;
    1)
        case "$1" in
            --venv) backend_python="$PWD/backend/.venv/bin/python" ;;
            -h|--help) usage; exit 0 ;;
            *) usage >&2; exit 2 ;;
        esac
        ;;
    *) usage >&2; exit 2 ;;
esac

for tool in python3 node npm; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        printf '找不到 %s，請安裝後再執行。\n' "$tool" >&2
        exit 1
    fi
done

if [[ "$backend_python" != python3 ]]; then
    if [[ ! -x "$backend_python" ]]; then
        printf '建立後端 Python 虛擬環境…\n'
        python3 -m venv backend/.venv
    fi

    backend_stamp="backend/.venv/.requirements-installed"
    if ! cmp -s backend/requirements.txt "$backend_stamp"; then
        printf '安裝後端套件…\n'
        "$backend_python" -m pip install -r backend/requirements.txt
        cp backend/requirements.txt "$backend_stamp"
    fi
elif ! "$backend_python" -c 'import bs4, dotenv, fastapi, firebase_admin, geopy, pandas, python_multipart, requests, uvicorn' 2>/dev/null; then
    printf '安裝後端套件…\n'
    "$backend_python" -m pip install -r backend/requirements.txt
fi

if [[ ! -x frontend/node_modules/.bin/vite ||
      frontend/package-lock.json -nt frontend/node_modules/.package-lock.json ||
      frontend/package.json -nt frontend/node_modules/.package-lock.json ]]; then
    printf '安裝前端套件…\n'
    (cd frontend && npm ci --include=dev)
fi

cleanup() {
    kill -TERM -- "${backend_pid:+-$backend_pid}" "${frontend_pid:+-$frontend_pid}" 2>/dev/null || true
    wait 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP

printf '啟動後端 http://127.0.0.1:7860 與前端 http://localhost:5173\n'
printf '按 Ctrl+C 可停止兩個服務。\n'

(
    cd backend
    exec "$backend_python" -m uvicorn app:app --host 127.0.0.1 --port 7860 --reload
) &
backend_pid=$!
(
    cd frontend
    VITE_API_BASE_URL=http://127.0.0.1:7860 exec npm run dev -- --host localhost --port 5173 --strictPort
) &
frontend_pid=$!

# macOS ships Bash 3.2, which does not have wait -n.
while kill -0 "$backend_pid" 2>/dev/null && kill -0 "$frontend_pid" 2>/dev/null; do
    sleep 1
done

printf '有服務已結束，正在停止其餘服務。請查看上方日誌。\n' >&2
exit 1
