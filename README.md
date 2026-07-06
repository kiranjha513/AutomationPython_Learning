# AutomationPython_Learning

## Collect Minerva logs on macOS

Use these steps when you need to collect Minerva logs from a Mac for debugging or support.

### 1. Reproduce the issue

1. Quit and reopen Minerva.
2. Reproduce the problem you want to report.
3. Note the approximate time the problem happened. This makes it easier to find the
   relevant log entries.

### 2. Check common log locations

Open Terminal and run:

```bash
/bin/bash <<'EOF'
set -euo pipefail
shopt -s nullglob

mkdir -p "$HOME/Desktop/minerva-logs"

paths=(
  "$HOME/Library/Logs/Minerva"
  "$HOME/Library/Application Support/Minerva/logs"
  "$HOME/Library/Containers"/com.minerva*/Data/Library/Logs
  "/Library/Logs/Minerva"
)

for path in "${paths[@]}"; do
  if [ -e "$path" ]; then
    cp -R "$path" "$HOME/Desktop/minerva-logs/"
  fi
done
EOF
```

If Minerva uses a different app bundle identifier or company name, also check nearby
folders under:

- `~/Library/Logs`
- `~/Library/Application Support`
- `~/Library/Containers`
- `/Library/Logs`

### 3. Export recent system logs

If the app-specific logs do not show the failure, export recent macOS unified logs:

```bash
log show --last 2h --style syslog --predicate 'process CONTAINS[c] "Minerva"' \
  > "$HOME/Desktop/minerva-logs/minerva-system.log"
```

Increase `--last 2h` if the issue happened earlier.

### 4. Include app and Mac details

Add a short text file with context:

```bash
{
  echo "Issue time:"
  echo "Minerva version:"
  echo "macOS version: $(sw_vers -productVersion)"
  echo "Mac model: $(sysctl -n hw.model)"
} > "$HOME/Desktop/minerva-logs/context.txt"
```

### 5. Zip the logs

Create a zip file from the collected logs:

```bash
cd "$HOME/Desktop"
zip -r minerva-logs.zip minerva-logs
```

Share `minerva-logs.zip` with the support or engineering team.
