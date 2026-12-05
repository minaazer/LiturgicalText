"""Install this clone's credential hooks without overwriting custom hooks configuration."""
import subprocess
existing = subprocess.run(["git", "config", "--get", "core.hooksPath"], capture_output=True, text=True).stdout.strip()
if existing and existing != ".githooks":
    raise SystemExit("Existing core.hooksPath detected. Integrate the credential checks before changing it.")
subprocess.run(["git", "config", "core.hooksPath", ".githooks"], check=True)
print("Credential commit and push hooks enabled for this clone.")
