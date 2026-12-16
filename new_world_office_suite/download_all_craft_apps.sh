#!/usr/bin/env bash
# ==============================================================================
# NEW WORLD OFFICE SUITE — Automated Craft Apps Installer
# Downloads, configures, and integrates the open-source ArtCraft suite:
# WordCraft, DeckCraft, GridCraft, PDFCraft, PhotoCraft, and ArtCraft Launcher.
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${SCRIPT_DIR}/bin"
DESKTOP_DIR="${HOME}/.local/share/applications"

mkdir -p "${BIN_DIR}"
mkdir -p "${DESKTOP_DIR}"

echo "========================================================"
echo "    NEW WORLD OFFICE SUITE — Craft Apps Setup Tool     "
echo "========================================================"
echo "Target directory: ${BIN_DIR}"
echo ""

# Declare apps, repo tags, and file URLs
declare -A APPS=(
    ["wordcraft"]="https://github.com/storytold/wordcraft/releases/download/v0.6.1/wordcraft-0.6.1-linux-x86_64.AppImage"
    ["deckcraft"]="https://github.com/storytold/deckcraft/releases/download/v0.6.1/deckcraft-0.6.1-linux-x86_64.AppImage"
    ["gridcraft"]="https://github.com/storytold/gridcraft/releases/download/v0.6.1/gridcraft-0.6.1-linux-x86_64.AppImage"
    ["pdfcraft"]="https://github.com/storytold/pdfcraft/releases/download/v0.7.1/pdfcraft-0.7.1-linux-x86_64.AppImage"
    ["photocraft"]="https://github.com/storytold/photocraft/releases/download/v0.8.2/photocraft-0.8.2-linux-x86_64.AppImage"
    ["craft-launcher"]="https://github.com/storytold/craft-launcher/releases/download/v0.3.2/artcraft-launcher-0.3.2-linux-x86_64.AppImage"
)

# Function to download an app
download_app() {
    local name="$1"
    local url="${APPS[$name]}"
    local target="${BIN_DIR}/${name}.AppImage"

    echo "==> Downloading ${name}..."
    if command -v wget >/dev/null 2>&1; then
        wget -c -q --show-progress -O "${target}" "${url}"
    else
        curl -C - -L -o "${target}" "${url}"
    fi

    chmod +x "${target}"
    echo "✓ ${name} ready at: ${target}"
    integrate_desktop "${name}"
}

# Function to integrate desktop launchers and icons
integrate_desktop() {
    local name="$1"
    local appimage="${BIN_DIR}/${name}.AppImage"
    local icon_dir="${HOME}/.local/share/icons/hicolor/256x256/apps"
    local pixmaps_dir="${HOME}/.local/share/pixmaps"

    mkdir -p "${DESKTOP_DIR}" "${icon_dir}" "${pixmaps_dir}" "${HOME}/.local/bin"
    ln -sf "${appimage}" "${HOME}/.local/bin/${name}"
    if [[ -f "${BIN_DIR}/${name}-cli" ]]; then
        ln -sf "${BIN_DIR}/${name}-cli" "${HOME}/.local/bin/${name}-cli"
    fi

    local tmp_extract
    tmp_extract="$(mktemp -d)"
    (
        cd "${tmp_extract}"
        "${appimage}" --appimage-extract "*.png" >/dev/null 2>&1 || true
        if [[ -d squashfs-root ]]; then
            find squashfs-root -name "*.png" -exec cp {} "${icon_dir}/${name}.png" \;
            find squashfs-root -name "*.png" -exec cp {} "${pixmaps_dir}/${name}.png" \;
            find squashfs-root -name "*.png" -exec cp {} "${icon_dir}/ai.storyteller.${name}.png" \;
        fi
    )
    rm -rf "${tmp_extract}"

    case "${name}" in
        "wordcraft")
            cat << EOF > "${DESKTOP_DIR}/wordcraft.desktop"
[Desktop Entry]
Version=1.0
Type=Application
Name=WordCraft
GenericName=Word Processor (Word)
Comment=Microsoft Word alternative — write and design documents (.docx, .pdf, .odt)
Exec=${appimage} %F
TryExec=${appimage}
Icon=wordcraft
Terminal=false
StartupNotify=true
StartupWMClass=ai.storyteller.wordcraft
Categories=Office;WordProcessor;
Keywords=word;microsoft word;office;processor;document;docx;writer;text;letter;report;craft;wordcraft;
MimeType=application/vnd.openxmlformats-officedocument.wordprocessingml.document;application/vnd.ms-word.document.macroEnabled.12;application/vnd.openxmlformats-officedocument.wordprocessingml.template;application/vnd.ms-word.template.macroEnabled.12;application/msword;application/msword-template;application/vnd.oasis.opendocument.text;application/rtf;text/rtf;text/markdown;text/x-tex;text/html;text/plain;
Actions=NewDocument;

[Desktop Action NewDocument]
Name=New Document
Exec=${appimage}
EOF
            chmod +x "${DESKTOP_DIR}/wordcraft.desktop"
            ;;
        "deckcraft")
            cat << EOF > "${DESKTOP_DIR}/deckcraft.desktop"
[Desktop Entry]
Version=1.0
Type=Application
Name=DeckCraft
GenericName=Presentation (PowerPoint)
Comment=Microsoft PowerPoint alternative — create and present slide decks (.pptx, .pdf)
Exec=${appimage} %F
TryExec=${appimage}
Icon=deckcraft
Terminal=false
StartupNotify=true
StartupWMClass=ai.storyteller.deckcraft
Categories=Office;Presentation;
Keywords=powerpoint;microsoft powerpoint;office;presentation;slides;slide show;deck;pptx;keynote;craft;deckcraft;
MimeType=application/x-deckcraft;application/vnd.openxmlformats-officedocument.presentationml.presentation;application/vnd.openxmlformats-officedocument.presentationml.template;application/vnd.openxmlformats-officedocument.presentationml.slideshow;
Actions=NewPresentation;

[Desktop Action NewPresentation]
Name=New Presentation
Exec=${appimage}
EOF
            chmod +x "${DESKTOP_DIR}/deckcraft.desktop"
            ;;
        "gridcraft")
            cat << EOF > "${DESKTOP_DIR}/gridcraft.desktop"
[Desktop Entry]
Version=1.0
Type=Application
Name=GridCraft
GenericName=Spreadsheet (Excel)
Comment=Microsoft Excel alternative — calculate, analyse, and chart data (.xlsx, .csv)
Exec=${appimage} %F
TryExec=${appimage}
Icon=gridcraft
Terminal=false
StartupNotify=true
StartupWMClass=ai.storyteller.gridcraft
Categories=Office;Spreadsheet;
Keywords=excel;microsoft excel;office;spreadsheet;workbook;sheet;table;formula;chart;pivot;xlsx;xlsb;ods;csv;tsv;craft;gridcraft;
MimeType=application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;application/vnd.ms-excel.sheet.macroEnabled.12;application/vnd.ms-excel.sheet.binary.macroEnabled.12;application/vnd.oasis.opendocument.spreadsheet;text/csv;text/tab-separated-values;
Actions=NewSpreadsheet;

[Desktop Action NewSpreadsheet]
Name=New Spreadsheet
Exec=${appimage}
EOF
            chmod +x "${DESKTOP_DIR}/gridcraft.desktop"
            ;;
        *)
            cat << EOF > "${DESKTOP_DIR}/${name}.desktop"
[Desktop Entry]
Version=1.0
Type=Application
Name=${name^}
Comment=${name^} Office Application
Exec=${appimage} %F
TryExec=${appimage}
Icon=${name}
Terminal=false
StartupNotify=true
Categories=Office;
EOF
            chmod +x "${DESKTOP_DIR}/${name}.desktop"
            ;;
    esac
}

# Download core apps
echo "Downloading core office productivity apps..."
download_app "wordcraft"
download_app "deckcraft"
download_app "gridcraft"

# Optional / creative apps
if [[ "${1:-}" == "--all" ]]; then
    echo "Downloading extended creative suite apps..."
    download_app "pdfcraft"
    download_app "photocraft"
    download_app "craft-launcher"
fi

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "${DESKTOP_DIR}" >/dev/null 2>&1 || true
fi

echo ""
echo "========================================================"
echo "✓ Installation & Desktop Integration complete!"
echo "All binaries located in: ${BIN_DIR}"
echo "Desktop launchers added to: ${DESKTOP_DIR}"
echo ""
echo "Quick Launch Options:"
echo "  • WordCraft (Word alternative):       ${BIN_DIR}/wordcraft.AppImage"
echo "  • DeckCraft (PowerPoint alternative): ${BIN_DIR}/deckcraft.AppImage"
echo "  • GridCraft (Excel alternative):      ${BIN_DIR}/gridcraft.AppImage"
echo ""
echo "To run headless document conversions:"
echo "  ${BIN_DIR}/wordcraft.AppImage --headless convert report.docx report.pdf"
echo "========================================================"
