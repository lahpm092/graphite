#!/bin/bash
# Windows OpenSSH over Tailscale. Stay attached for all GPU work.
set -eu
cd "$(dirname "$0")"
peer="${GRAPHITE_HOST:?set GRAPHITE_HOST to the Windows Tailscale SSH target}"
work="${GRAPHITE_DIR:-C:/Graphite}"
py="${GRAPHITE_PYTHON:-$work/.venv/Scripts/python.exe}"
sshflags=(-o ConnectTimeout=8 -o BatchMode=yes -o ServerAliveInterval=10)
case "${1:-smoke}" in
    smoke) task=cuda_run.py;;
    search) task=search.py;;
    record) task=record.py;;
    fetch)
        dest="${2:-build/rtx}"
        mkdir -p "$dest"
        scp -q "${sshflags[@]}" "$peer:$work/"{health.jsonl,speed.jsonl,search.json,heldout.npz,pages.npz} "$dest/"
        exit 0;;
    *) echo 'Expected smoke, search, record, or fetch' >&2; exit 2;;
esac
ssh "${sshflags[@]}" "$peer" "if not exist \"$work\" mkdir \"$work\""
scp -q "${sshflags[@]}" anatomy.h constants.h solver.h kernel.cu motion.py cuda_run.py search.py record.py pages.py styles.py manga.py lesson.py "$peer:$work/"
ssh "${sshflags[@]}" "$peer" "cd /d \"$work\" && \"$py\" -u $task"
