#!/usr/bin/env bash
# install.sh — instala clipboard-gui para el usuario actual.
# Correr desde la carpeta donde se descomprimió el proyecto:
#   chmod +x install.sh && ./install.sh
set -e

APP_NAME="clipboard-gui"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="$HOME/.local/share/$APP_NAME/app"
AUTOSTART_DIR="$HOME/.config/autostart"
APPS_DIR="$HOME/.local/share/applications"
ICON_BASE="$HOME/.local/share/icons/hicolor"

echo "== Instalando $APP_NAME =="

echo "-- Dependencias del sistema (GTK3; puede pedir tu contraseña) --"
if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get install -y python3-gi gir1.2-gtk-3.0 python3-pip
else
    echo "   apt-get no encontrado, se asume que python3-gi/GTK3 ya están instalados."
fi

echo "-- Dependencias Python (pygments, python-xlib) --"
pip3 install --user --break-system-packages pygments python-xlib 2>/dev/null \
    || pip3 install --user pygments python-xlib

echo "-- Copiando la aplicación a $INSTALL_DIR --"
mkdir -p "$INSTALL_DIR"
cp "$SRC_DIR"/*.py "$INSTALL_DIR/"
rm -rf "$INSTALL_DIR/icons"
cp -r "$SRC_DIR/icons" "$INSTALL_DIR/icons"
chmod +x "$INSTALL_DIR/main.py"

echo "-- Instalando íconos --"
for size in 32 48 64 128 256; do
    mkdir -p "$ICON_BASE/${size}x${size}/apps"
    cp "$SRC_DIR/packaging/icons/hicolor/${size}x${size}/apps/$APP_NAME.png" \
       "$ICON_BASE/${size}x${size}/apps/$APP_NAME.png"
done
mkdir -p "$ICON_BASE/scalable/apps"
cp "$SRC_DIR/packaging/icons/hicolor/scalable/apps/$APP_NAME.svg" \
   "$ICON_BASE/scalable/apps/$APP_NAME.svg"
command -v gtk-update-icon-cache >/dev/null 2>&1 && \
    gtk-update-icon-cache -f "$ICON_BASE" >/dev/null 2>&1 || true

echo "-- Creando lanzador y autoarranque --"
mkdir -p "$APPS_DIR" "$AUTOSTART_DIR"
DESKTOP_FILE="$APPS_DIR/$APP_NAME.desktop"
cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Type=Application
Name=Portapapeles
Comment=Historial de portapapeles con filtros por tipo, código y lenguaje
Exec=python3 "$INSTALL_DIR/main.py"
Icon=$APP_NAME
Terminal=false
Categories=Utility;
StartupNotify=false
EOF
cp "$DESKTOP_FILE" "$AUTOSTART_DIR/$APP_NAME.desktop"

echo ""
echo "== Listo =="
echo "Se instaló en: $INSTALL_DIR"
echo "Va a arrancar solo la próxima vez que inicies sesión (autoarranque)."
echo ""
echo "Para arrancarlo ahora sin reiniciar sesión:"
echo "  python3 \"$INSTALL_DIR/main.py\" &"
echo ""
echo "Atajo global por defecto para mostrar/ocultar la ventana: Ctrl+Alt+V"
echo "(se puede cambiar editando \"hotkey\" en ~/.config/$APP_NAME/config.json)"
