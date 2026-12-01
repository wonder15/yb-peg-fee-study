# Source this before any study command:   source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
# Keeps every tool's installs, caches and config inside this folder. Nothing is written to /opt/homebrew,
# /usr/local, /Library/Frameworks/Python.framework, ~/.cache, ~/.local, ~/.config or ~/.gitconfig.
# Verified with tools/machine_snapshot.py (see SNAPSHOTS.md).

export YB_ROOT="${YB_ROOT:?export YB_ROOT=<repo root> first}"
export YB_TOOLS="$YB_ROOT/.tools"

# Scoped toolchain first on PATH. Homebrew stays off PATH so its tools are never picked up by accident.
export PATH="$YB_TOOLS/bin:$YB_TOOLS/venv/bin:/usr/bin:/bin:/usr/sbin:/sbin"

# Temp files (xcrun cache, compiler temps, uv downloads) stay in the project.
export TMPDIR="$YB_TOOLS/tmp/"

# Python: the machine's 3.14.0, used read-only. Never write bytecode next to its stdlib (that directory is user-writable).
export YB_PYTHON="${YB_PYTHON:-/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14}"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPYCACHEPREFIX="$YB_TOOLS/pycache"
export PYTHONNOUSERSITE=1
unset PYTHONPATH PYTHONHOME VIRTUAL_ENV

# uv: use the given interpreter, never download one, ignore user/system config, cache in the project.
export UV_PYTHON="$YB_PYTHON"
export UV_PYTHON_DOWNLOADS=never
export UV_PYTHON_PREFERENCE=only-system
export UV_NO_CONFIG=1
export UV_CACHE_DIR="$YB_TOOLS/uv-cache"
export UV_TOOL_DIR="$YB_TOOLS/uv-tools"
export UV_TOOL_BIN_DIR="$YB_TOOLS/uv-tools/bin"
export UV_PYTHON_INSTALL_DIR="$YB_TOOLS/uv-python"
export UV_NO_MODIFY_PATH=1
export UV_LINK_MODE=copy

# XDG / app caches that would otherwise go to $HOME.
export XDG_CACHE_HOME="$YB_TOOLS/xdg/cache"
export XDG_CONFIG_HOME="$YB_TOOLS/xdg/config"
export XDG_DATA_HOME="$YB_TOOLS/xdg/data"
export XDG_STATE_HOME="$YB_TOOLS/xdg/state"
export MPLCONFIGDIR="$YB_TOOLS/matplotlib"
export MPLBACKEND=Agg

# git / git-lfs: no global or system config is read or written; LFS is configured per repository (.git/config).
export GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL="$YB_TOOLS/gitconfig"
export GIT_LFS_SKIP_SMUDGE=1   # LFS files are pulled explicitly, file by file

# CMake: never read or write the user package registry (~/.cmake/packages) or find Homebrew packages.
export CMAKE_PREFIX_PATH="$YB_TOOLS/boost:$YB_TOOLS/minizip"
export CMAKE_IGNORE_PREFIX_PATH="/opt/homebrew:/usr/local"

# Compiler: Apple clang 15.0.0 from the Command Line Tools, as installed.
export CC=/usr/bin/clang
export CXX=/usr/bin/clang++
export MACOSX_DEPLOYMENT_TARGET="$(/usr/bin/sw_vers -productVersion | /usr/bin/cut -d. -f1).0"

mkdir -p "$YB_TOOLS"/{bin,tmp,pycache,uv-cache,uv-tools/bin,uv-python,xdg/cache,xdg/config,xdg/data,xdg/state,matplotlib,src}
[ -f "$GIT_CONFIG_GLOBAL" ] || : > "$GIT_CONFIG_GLOBAL"
