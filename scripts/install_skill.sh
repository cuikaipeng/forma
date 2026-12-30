#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILL_SRC="${REPO_ROOT}/skill/forma"

# 1. Install global skill symlinks for Antigravity & cross-agent .agents/skills
for TARGET_DIR in "${HOME}/.gemini/config/skills" "${HOME}/.agents/skills"; do
  mkdir -p "${TARGET_DIR}"
  DEST="${TARGET_DIR}/forma"
  if [ -L "${DEST}" ] || [ -e "${DEST}" ]; then
    rm -rf "${DEST}"
  fi
  ln -s "${SKILL_SRC}" "${DEST}"
  echo "Installed skill -> ${DEST} -> ${SKILL_SRC}"
done

# 2. Install lightweight CLI shim at ~/.local/bin/forma (zero pip required)
BIN_DIR="${HOME}/.local/bin"
mkdir -p "${BIN_DIR}"
SHIM="${BIN_DIR}/forma"
cat > "${SHIM}" <<EOF
#!/usr/bin/env bash
exec python3 "${SKILL_SRC}/scripts/run_forma.py" "\$@"
EOF
chmod +x "${SHIM}" "${SKILL_SRC}/scripts/run_forma.py"
echo "Installed CLI   -> ${SHIM}"

if [[ ":${PATH}:" != *":${BIN_DIR}:"* ]]; then
  echo ""
  echo "Note: Add ${BIN_DIR} to your PATH if 'forma' is not found:"
  echo "  export PATH=\"\$HOME/.local/bin:\$PATH\""
fi
