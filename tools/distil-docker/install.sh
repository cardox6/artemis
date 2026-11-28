#!/bin/bash

set -e

BUCKET="https://cli-assets.distillabs.ai"

# Respect XDG Base Directory specification
XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
DOWNLOAD_DIR="$XDG_CONFIG_HOME/distillabs/downloads"

# Check for required dependencies
DOWNLOADER=""
if command -v curl >/dev/null 2>&1; then
    DOWNLOADER="curl"
elif command -v wget >/dev/null 2>&1; then
    DOWNLOADER="wget"
else
    echo "Either curl or wget is required but neither is installed" >&2
    exit 1
fi

# Download function that works with both curl and wget
download_file() {
    local url="$1"
    local output="$2"

    if [ "$DOWNLOADER" = "curl" ]; then
        if [ -n "$output" ]; then
            curl -fsSL -o "$output" "$url"
        else
            curl -fsSL "$url"
        fi
    elif [ "$DOWNLOADER" = "wget" ]; then
        if [ -n "$output" ]; then
            wget -q -O "$output" "$url"
        else
            wget -q -O - "$url"
        fi
    else
        return 1
    fi
}

# Detect platform
case "$(uname -s)" in
    Darwin) os="darwin" ;;
    Linux) os="linux" ;;
    *) echo "Windows is not supported" >&2; exit 1 ;;
esac

case "$(uname -m)" in
    x86_64|amd64) arch="x64" ;;
    arm64|aarch64) arch="arm64" ;;
    *) echo "Unsupported architecture: $(uname -m)" >&2; exit 1 ;;
esac

platform="${os}-${arch}"
mkdir -p "$DOWNLOAD_DIR"

# Always download stable version (which has the most up-to-date installer)
version=$(download_file "$BUCKET/stable")

# Download and verify
binary_path="$DOWNLOAD_DIR/distil-$version-$platform"
if ! download_file "$BUCKET/$version/distil-$platform" "$binary_path"; then
    echo "Download failed" >&2
    rm -f "$binary_path"
    exit 1
fi

# Install to user bin directory (respect XDG_BIN_HOME if set)
if [ -n "$XDG_BIN_HOME" ]; then
    INSTALL_DIR="$XDG_BIN_HOME"
else
    INSTALL_DIR="$HOME/.local/bin"
fi
mkdir -p "$INSTALL_DIR"

# Check if it's in PATH
NEED_PATH_UPDATE=false
case ":$PATH:" in
    *":$INSTALL_DIR:"*) ;;
    *) NEED_PATH_UPDATE=true ;;
esac

# Copy binary to install directory
cp "$binary_path" "$INSTALL_DIR/distil"
chmod +x "$INSTALL_DIR/distil"

echo "Installed distil to $INSTALL_DIR/distil"

# Where the PATH line goes, and what it says. Both depend on the shell, so a
# fish user never gets told to write bash syntax.
case "$(basename "${SHELL:-}")" in
    zsh)
        PROFILE="$HOME/.zshrc"
        ;;
    bash)
        if [ "$os" = "darwin" ] && [ -f "$HOME/.bash_profile" ]; then
            PROFILE="$HOME/.bash_profile"
        else
            PROFILE="$HOME/.bashrc"
        fi
        ;;
    fish)
        PROFILE="$HOME/.config/fish/config.fish"
        ;;
    *)
        PROFILE=""
        ;;
esac

if [ "$(basename "${SHELL:-}")" = "fish" ]; then
    PATH_LINE="fish_add_path \"$INSTALL_DIR\""
elif [ "$INSTALL_DIR" = "$HOME/.local/bin" ]; then
    # Keep $HOME unexpanded, so the line survives a dotfile copied to another
    # machine or another account
    PATH_LINE='export PATH="$HOME/.local/bin:$PATH"'
else
    PATH_LINE="export PATH=\"$INSTALL_DIR:\$PATH\""
fi

print_path_instructions() {
    echo ""
    echo "Add $INSTALL_DIR to your PATH by adding this to your shell config:"
    echo "  $PATH_LINE"
    echo ""
    echo "Then restart your shell"
}

# Write the line rather than only advise it. An unwritten PATH is the most
# common reason `distil` is missing in the next shell.
if [ "$NEED_PATH_UPDATE" = true ]; then
    if [ -n "${DISTIL_NO_MODIFY_PATH:-}" ] || [ -z "$PROFILE" ]; then
        print_path_instructions
    elif [ -f "$PROFILE" ] && grep -qF "$PATH_LINE" "$PROFILE"; then
        echo ""
        echo "$PROFILE already adds $INSTALL_DIR to PATH."
        echo "Run 'source $PROFILE' or open a new terminal."
    else
        mkdir -p "$(dirname "$PROFILE")"
        printf '\n# added by the distil installer\n%s\n' "$PATH_LINE" >> "$PROFILE"
        echo ""
        echo "Added $INSTALL_DIR to PATH in $PROFILE"
        echo "Run 'source $PROFILE' or open a new terminal."
        echo "To skip this next time, set DISTIL_NO_MODIFY_PATH=1"
    fi
fi

# Clean up downloaded file
rm -f "$binary_path"

echo ""
cat <<'EOF'
      _ _     _   _ _   _       _
   __| (_)___| |_(_) | | | __ _| |__  ___
  / _` | / __| __| | | | |/ _` | '_ \/ __|
 | (_| | \__ \ |_| | | | | (_| | |_) \__ \
  \__,_|_|___/\__|_|_| |_|\__,_|_.__/|___/
EOF
echo ""
echo "Run 'distil signup' to create your account and sign in"
