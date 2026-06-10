# 🎨 AutoDrawer Bot

**Bot automatizado para dibujar imágenes píxel a píxel en juegos o aplicaciones de dibujo.**

AutoDrawer carga cualquier imagen (PNG, JPG, BMP), la cuantiza a la paleta de colores disponible en tu juego, y la dibuja automáticamente haciendo clics reales en la pantalla — píxel por píxel, color por color.

> ⚠️ **Importante:** Este bot ha sido desarrollado, probado y ajustado para usarse con el **emulador de Tomodachi Life** (el nuevo). La paleta incluida (`paleta.json`) corresponde a los colores de ese juego. Aunque podría funcionar en otros juegos o aplicaciones de dibujo (Gartic Phone, Skribbl.io, Pixel Canvas, etc.), **sería necesario ajustar la paleta de colores, las coordenadas y posiblemente los tiempos de espera** para adaptarlo a cada caso.

> ⏳ **Nota sobre el tiempo de dibujo:** El proceso de dibujo es **lento por naturaleza**, ya que el bot dibuja literalmente píxel a píxel haciendo clics reales. Una imagen de 240×240 puede tardar **entre 15 y 45 minutos** dependiendo de la complejidad y los ajustes de velocidad. Es normal — déjalo trabajar en segundo plano.

---

## ✨ Características

- 🖼️ **Carga de imágenes** — Soporta PNG (con transparencia), JPG, JPEG y BMP.
- 🎯 **Ajuste proporcional** — Redimensiona la imagen manteniendo su proporción original mediante padding transparente, sin deformarla.
- ✂️ **Recorte automático** — Elimina automáticamente las filas y columnas completamente transparentes de la imagen antes de dibujar.
- 🎨 **Paleta personalizable** — Captura los colores de la paleta del juego con un clic. Guarda y carga paletas en formato JSON para reutilizarlas.
- 📐 **Compensación de cuadrícula (Anti-Rayas)** — Modo opcional que compensa las líneas de separación gruesas de algunos juegos, evitando que el dibujo quede desalineado.
- ⚡ **Velocidad configurable** — Control total sobre los tiempos de espera: intervalo entre píxeles, pausa al abrir la paleta, pausa al seleccionar color, etc.
- 📊 **Barra de progreso en tiempo real** — Muestra el avance del dibujo con porcentaje y cuenta atrás visual antes de empezar.
- ⏱️ **Cuenta atrás 3...2...1** — Temporizador visual antes de que el bot empiece a mover el ratón, para que te dé tiempo a prepararte.
- 🛑 **Parada de emergencia** — Pulsa `ESC` en cualquier momento para detener el dibujo de forma segura.
- 🖱️ **Clics nativos de Windows** — Usa la API `SendInput` de Windows para clics a nivel de hardware, compatibles con la mayoría de juegos y aplicaciones.
- 📝 **Logging completo** — Registra toda la actividad en `autodrawer.log` para diagnóstico y depuración.

---

## 📸 Captura de Pantalla

![AutoDrawer UI](https://raw.githubusercontent.com/YOUR_USER/AutoDrawer/main/screenshot.png)

> *Interfaz de AutoDrawer con la previsualización de imagen, configuración de paleta y ajustes de velocidad.*

---

## 📦 Requisitos

- **Sistema Operativo:** Windows 10/11 (requiere API nativa de Windows)
- **Python:** 3.10 o superior
- **Permisos:** Administrador (necesario para que `SendInput` funcione en juegos)

### Dependencias

| Paquete | Uso |
|---|---|
| `customtkinter` | Interfaz gráfica moderna |
| `Pillow` | Carga, manipulación y cuantización de imágenes |
| `pynput` | Captura de clics del ratón para configurar coordenadas |
| `keyboard` | Detección de tecla ESC para parada de emergencia |
| `numpy` | Procesamiento de imágenes (recorte de transparencias) |

---

## 🚀 Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/YOUR_USER/AutoDrawer.git
cd AutoDrawer
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Ejecutar

**Opción A — Doble clic en el lanzador:**
> Haz doble clic en `Iniciar_AutoDrawer.bat`. Se solicitarán permisos de administrador automáticamente.

**Opción B — Desde terminal (como administrador):**
```bash
python main.py
```

> ⚠️ **Es necesario ejecutar como administrador** para que los clics simulados funcionen correctamente en juegos y navegadores.

---

## 🕹️ Guía de Uso

### Paso 1 — Preparar y cargar imagen

> 💡 **Recomendación:** Antes de cargar la imagen, **elimina el fondo** usando una herramienta online como [remove.bg](https://www.remove.bg/) o [removebg.one](https://removebg.one/). Así el bot solo dibujará el contenido real y no perderá tiempo pintando el fondo.

Haz clic en **"Cargar Imagen"** y selecciona tu archivo (preferiblemente un PNG sin fondo). La imagen se mostrará en la previsualización a la derecha. Se recortará automáticamente el espacio transparente sobrante.

### Paso 2 — Configurar la resolución
Define el número de píxeles que tendrá el dibujo final en los campos **Resolución X** e **Y** (ej: `240 x 240`). La imagen se ajustará proporcionalmente sin deformarse.

### Paso 3 — Configurar la paleta de colores
Tienes dos opciones:

- **Cargar una paleta guardada:** Haz clic en "Cargar Paleta" y selecciona un archivo `.json`.
- **Capturar colores manualmente:**
  1. Abre la paleta de tu juego en pantalla.
  2. Haz clic en **"Añadir Color (Clic)"** en AutoDrawer.
  3. Haz clic en el color de la paleta del juego. AutoDrawer capturará el color RGB y su posición.
  4. Repite para cada color disponible.
  5. Guarda la paleta con "Guardar Paleta" para no repetir el proceso.

### Paso 4 — Capturar las coordenadas del lienzo
1. **"Capturar Arriba-Izquierda"** → Haz clic en la esquina **superior izquierda** del área de dibujo del juego.
2. **"Capturar Abajo-Derecha"** → Haz clic en la esquina **inferior derecha** del área de dibujo del juego.
3. **"Botón de Abrir Paleta"** → Haz clic en el botón del juego que abre el selector de colores.

### Paso 5 — ¡Dibujar!
1. Haz clic en **"¡Empezar a Dibujar!"**.
2. Verás una cuenta atrás de 3 segundos — coloca la ventana del juego en primer plano.
3. El bot empezará a dibujar automáticamente.
4. Pulsa **ESC** en cualquier momento para detener.

---

## ⚙️ Configuración Avanzada

### Ajustes de Velocidad

| Parámetro | Descripción | Valor por defecto |
|---|---|---|
| Intervalo entre píxeles | Pausa entre cada clic de píxel (ms) | `15` |
| Pausa antes de clic píxel | Espera adicional antes de cada clic (ms) | `0` |
| Espera al abrir paleta | Tiempo para que se abra el menú de colores (ms) | `800` |
| Espera al elegir color | Tiempo para que se cierre la paleta tras elegir (ms) | `800` |
| Pausa tras cambiar color | Espera adicional después de cambiar de color (ms) | `400` |

> 💡 **Consejo:** Si el bot se "salta" colores o hace clics fantasma, aumenta las pausas de paleta. Si el juego tiene lag, aumenta el intervalo entre píxeles.

### Anti-Rayas (Compensación de Cuadrícula)

Algunos juegos tienen líneas de separación gruesas entre los bloques de píxeles. Si tu dibujo sale con "rayas" visibles:

1. Marca la casilla **"Evitar líneas gruesas (Anti-Rayas)"**.
2. **Píxeles x bloque:** Número de píxeles entre cada línea gruesa del juego (ej: `5`).
3. **Grosor raya:** Cuántos píxeles de ancho tiene la línea de separación (ej: `1`).

> ℹ️ Si tu juego no tiene líneas de separación visibles, deja esta opción **desmarcada**.

---

## 📁 Estructura del Proyecto

```
AutoDrawer/
├── main.py                  # Código fuente principal
├── Iniciar_AutoDrawer.bat   # Lanzador con permisos de admin
├── requirements.txt         # Dependencias de Python
├── paleta.json              # Paleta de colores guardada (ejemplo)
├── autodrawer.log           # Log de la última ejecución
└── README.md                # Este archivo
```

---

## 🔧 Solución de Problemas

| Problema | Solución |
|---|---|
| `ModuleNotFoundError` | Ejecuta `pip install -r requirements.txt` |
| El bot no hace clic donde debe | Comprueba que el **escalado de Windows** está al 100% (Configuración → Pantalla → Escala) |
| Los colores no coinciden | Recaptura la paleta con la pantalla del juego exactamente como estará durante el dibujo |
| El dibujo sale con rayas | Prueba a activar/desactivar la opción Anti-Rayas, o ajusta sus valores |
| El bot no hace nada al pulsar "Empezar" | Asegúrate de ejecutar como **administrador** |
| La barra de progreso no avanza | Si el intervalo es muy bajo (<10ms), la interfaz puede parecer congelada pero el bot está dibujando |

---

## 📄 Licencia

Este proyecto es de uso libre. Úsalo bajo tu propia responsabilidad.

---

## ⚠️ Aviso Legal

Este bot simula clics de ratón reales. Úsalo de forma responsable y respeta los términos de servicio de las plataformas donde lo utilices. El autor no se hace responsable del uso indebido de esta herramienta.
