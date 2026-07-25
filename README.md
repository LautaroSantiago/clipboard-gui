# clipboard-gui

Gestor de portapapeles para Linux Mint MATE, al estilo CopyQ: corre en
segundo plano, guarda automáticamente todo lo que copiás y lo clasifica
para poder filtrarlo después — separa **imágenes**, **código** (con
detección automática de lenguaje) y **enunciados** (texto plano).

Construido en Python 3 + GTK3, con la misma estética verde oscuro que el
resto de mis herramientas para Mint MATE ([redshift-gui](#), etc.).

![Licencia](https://img.shields.io/badge/licencia-MIT-3ea86b)
![Python](https://img.shields.io/badge/python-3.10+-3ea86b)
![Plataforma](https://img.shields.io/badge/plataforma-Linux%20Mint%20MATE-3ea86b)

## Capturas

<img width="1366" height="768" alt="2026-07-25_02-43" src="https://github.com/user-attachments/assets/ff2e1db7-0d34-4476-aa18-0aa34013a44a" />

## Características

- **Captura automática** de todo lo que copiás, corriendo en segundo plano
  (bandeja del sistema + autoarranque con la sesión).
- **Clasificación en 3 categorías**: Imagen, Código y Enunciado.
- **Detección de lenguaje sin lista cerrada**: reconoce Python, Shell
  (comandos de Linux), Java, JavaScript, HTML, SQL, JSON, CSS, C, C++ y
  TypeScript con reglas propias, y cualquier otro lenguaje no contemplado
  cae en "Otro" en vez de perderse como enunciado.
- **Búsqueda y filtros** por categoría y por lenguaje específico.
- **Fijar** ítems para que no se borren al limpiar el historial.
- **Copiar de nuevo** cualquier ítem viejo al portapapeles con un clic.
- **Atajo de teclado global** (`Ctrl+Alt+V` por defecto) para abrir/cerrar
  la ventana desde cualquier lado.
- Historial persistente en SQLite, con límite configurable.

## Requisitos

- Linux con GTK3 (probado en Linux Mint MATE / Ubuntu 24.04)
- Python 3.10+
- `python3-gi` y `gir1.2-gtk-3.0` (suelen venir instalados en Mint MATE)
- `pygments` y `python-xlib` (se instalan solos con `install.sh`)

## Instalación

```bash
git clone https://github.com/LautaroSantiago/clipboard-gui.git
cd clipboard-gui
chmod +x install.sh
./install.sh
```

El instalador copia la app a `~/.local/share/clipboard-gui/app/`, agrega
un lanzador al menú de aplicaciones ("Portapapeles") y la deja configurada
para arrancar sola en cada inicio de sesión.

Para arrancarla ahora mismo sin reiniciar sesión:

```bash
python3 "$HOME/.local/share/clipboard-gui/app/main.py" &
```

## Uso

| Acción | Cómo |
|---|---|
| Abrir/cerrar la ventana | `Ctrl+Alt+V`, o clic izquierdo en el ícono de la bandeja |
| Menú (pausar captura / salir) | Clic derecho en el ícono de la bandeja |
| Filtrar por categoría | Botones arriba de la lista |
| Filtrar por lenguaje | Elegí "Código" y usá el combo que aparece |
| Buscar | Buscador arriba a la izquierda |
| Fijar un ítem | ⭐ en la fila |
| Copiar un ítem viejo | 📋 en la fila |
| Borrar un ítem | ✕ en la fila |
| Salir de verdad | Clic derecho en la bandeja → Salir (la X de la ventana solo la oculta) |

## Configuración

Editable en `~/.config/clipboard-gui/config.json` (se aplica al reiniciar la app):

| Clave | Default | Descripción |
|---|---|---|
| `hotkey` | `<Ctrl><Alt>v` | Atajo global. Formato tipo `<Ctrl><Alt><Shift>k` |
| `max_items` | `500` | Historial máximo (los fijados no cuentan) |
| `capture_enabled` | `true` | Si arranca capturando o pausado |
| `start_minimized` | `true` | Si arranca con la ventana oculta |

## Cómo funciona la detección de código

`classifier.py` es un módulo sin dependencia de GTK (se puede probar
suelto con `python3 test_classifier.py`). Combina:

1. **Heurística de shell**: reconoce comandos de Linux por su primera
   palabra (`sudo`, `git`, `grep`, etc.), exigiendo una señal extra
   (flags, rutas, pipes) para los comandos que coinciden con palabras
   comunes del idioma (`find`, `cat`, `make`...) y así no confundir texto
   común con un comando.
2. **Patrones curados por lenguaje**, pesados a mano y calibrados contra
   casos límite reales (comentarios en español, notación de complejidad
   `O(n)` en una consigna, una etiqueta HTML nombrada al pasar en un
   enunciado) para minimizar falsos positivos.
3. **Fallback abierto vía `pygments`**, sólo si el texto ya tiene pinta
   de código estructuralmente (llaves, tags, operadores), para cubrir
   lenguajes no contemplados en la lista curada sin arriesgar clasificar
   mal un enunciado.

## Estructura

```
classifier.py    clasificación de texto (código+lenguaje / enunciado) — sin GTK
config.py        rutas XDG y config.json — sin GTK
storage.py       historial en SQLite — sin GTK
monitor.py       escucha el portapapeles (señal owner-change de GTK)
tray.py          ícono de bandeja (Gtk.StatusIcon)
hotkey.py        atajo global (python-xlib)
window.py        ventana del historial
controller.py    conecta monitor + tray + hotkey + ventana
app.py           Gtk.Application
main.py          entrada, instancia única (fcntl)
test_classifier.py  casos de prueba del clasificador
```

## Troubleshooting

- **No aparece el ícono en la bandeja**: el panel de MATE necesita el
  applet "Área de notificación" (clic derecho en el panel → Agregar al
  panel → "Área de notificación").
- **El atajo global no responde**: probablemente otra app ya lo tiene
  tomado. La app sigue funcionando igual; cambiá `hotkey` en el config y
  reiniciá.
- **Convive con CopyQ**: si tenés CopyQ corriendo, conviene desactivarle
  el monitoreo de portapapeles (o cerrarlo) para no duplicar el trabajo
  entre las dos apps.

## Desinstalar

```bash
rm -rf ~/.local/share/clipboard-gui ~/.config/clipboard-gui
rm -f ~/.local/share/applications/clipboard-gui.desktop
rm -f ~/.config/autostart/clipboard-gui.desktop
rm -f ~/.local/share/icons/hicolor/*/apps/clipboard-gui.*
```

## Licencia

[MIT](LICENSE)

