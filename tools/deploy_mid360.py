"""Deploy MID360 sources to ~/mid360_driver on the selected SSH host."""
import argparse
import io
import json
from pathlib import Path
import shlex
import subprocess
import tarfile

from mid360_lidar.transport import ssh_args, DEFAULT_HOST, DEFAULT_USER


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--user", default=DEFAULT_USER)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w:gz") as archive:
        for source in sorted((root/"mid360_lidar").rglob("*")):
            if source.is_file() and "__pycache__" not in source.parts and source.suffix != ".pyc":
                archive.add(source, arcname=str(source.relative_to(root)))
        for name in ("verify_mid360_ros.py",):
            source = root/"tools"/name
            if source.exists():
                archive.add(source, arcname="tools/"+name)
        for name in ("tests/test_mid360.py", "tests/fixtures/mid360_packets.json"):
            archive.add(root/name, arcname=name)
    ssh = ssh_args(args.host, args.user)
    command = 'mkdir -p "$HOME/mid360_driver" && tar -xzf - -C "$HOME/mid360_driver"'
    subprocess.run(ssh+[command], input=stream.getvalue(), check=True, timeout=30)
    code = "import pathlib,hashlib,json; p=pathlib.Path.home()/'mid360_driver'; print(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in (p/'mid360_lidar').rglob('*') if f.is_file() and '__pycache__' not in f.parts},indent=2))"
    result = subprocess.check_output(ssh+["python3 -c "+shlex.quote(code)], timeout=10)
    output = root/"diagnostics/mid360/deployed_hashes.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(result)
    for name, expected in json.loads(result).items():
        local = root/name
        if local.exists():
            import hashlib
            if hashlib.sha256(local.read_bytes()).hexdigest() != expected:
                raise RuntimeError("Deployed hash mismatch: "+name)
    print(f"Deployed and SHA256 verified: {args.user}@{args.host}:~/mid360_driver")


if __name__ == "__main__":
    main()
