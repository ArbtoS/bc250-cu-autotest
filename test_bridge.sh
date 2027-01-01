#!/usr/bin/env bash
# Integrationstest der festgelegten Originalversion mit simuliertem PCI und UMR.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -f "$tmp/manager" "$tmp/lspci" "$tmp/umr" "$tmp/writes" "$tmp/python3"; rmdir "$tmp"' EXIT
tr -d '\r' < "$1" > "$tmp/manager"
echo "304d0b51838ec4ffc80c56894c4867a04523bf1ba27e51f662cbfc79616e442d  $tmp/manager" | sha256sum -c -
export PATH="$tmp:$PATH" UMR="$tmp/umr" UMR_INSTANCE=0 WRITES="$tmp/writes"
echo 'echo 1002:13fe' > "$tmp/lspci"
echo 'printf "%s\n" "0 7" "1 7" "2 7" "3 7"' > "$tmp/python3"
function python3 { printf "%s\\n" "0 7" "1 7" "2 7" "3 7"; }
export -f python3
cat > "$tmp/umr" <<'EOF'
#!/bin/bash
case "$3" in
  -r) echo "GPU 0x07" ;;
  -w) echo "$@" >> "$WRITES" ;;
  *) exit 1 ;;
esac
EOF
chmod +x "$tmp/"{umr,lspci,python3}
registers=$(bash bridge.sh "$tmp/manager" read)
test "$(echo "$registers" | wc -l)" -eq 10
echo "$registers"
bash bridge.sh "$tmp/manager" set 15 7 7 7
test "$(wc -l < "$WRITES")" -eq 10
grep -q 'SPI_PG_ENABLE_STATIC_WGP_MASK 0x0f -b 0 0' "$WRITES"
bash bridge.sh "$tmp/manager" restore 7 7 7 7 0 0 0 0 7
test "$(wc -l < "$WRITES")" -eq 19
echo "OK bridge"
