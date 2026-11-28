import os
import subprocess
from policy import validate

def main():
    checks = validate()["profiles"]["local"]["checks"]
    env = os.environ.copy()
    env["RAILS_ENV"] = "test"
    subprocess.run(["bundle", "check"], check=True, env=env)
    subprocess.run(["mkdir", "-p", "tmp/assurance"], check=True)
    for check in checks:
        print(f"Local assurance: {check}", flush=True)
        subprocess.run(["bash", "script/assurance/check.sh", check], check=True, env=env)
    print("Local fast profile passed; this is not CI evidence.")

if __name__ == "__main__":
    main()
