import os
import sys
import json
import threading
import time
import math
import logging
import ctypes
import ctypes.wintypes
from collections import defaultdict

import customtkinter as ctk
import tkinter.filedialog as filedialog
import tkinter.messagebox as messagebox
from PIL import Image, ImageTk, ImageGrab
import keyboard
from pynput import mouse

# ============================================================
# CLICK NATIVO con SendInput (nivel hardware).
# ============================================================

INPUT_MOUSE = 0
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_MOVE = 0x0001


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.wintypes.LONG),
        ("dy", ctypes.wintypes.LONG),
        ("mouseData", ctypes.wintypes.DWORD),
        ("dwFlags", ctypes.wintypes.DWORD),
        ("time", ctypes.wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class INPUT(ctypes.Structure):
    class _INPUT(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]
    _fields_ = [
        ("type", ctypes.wintypes.DWORD),
        ("_input", _INPUT),
    ]


user32 = ctypes.windll.user32


def native_click(x, y):
    """Mueve el cursor y hace clic usando la API nativa de Windows (SendInput)."""
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.03)

    inp_down = INPUT()
    inp_down.type = INPUT_MOUSE
    inp_down._input.mi.dwFlags = MOUSEEVENTF_LEFTDOWN
    inp_down._input.mi.dwExtraInfo = ctypes.pointer(ctypes.c_ulong(0))

    inp_up = INPUT()
    inp_up.type = INPUT_MOUSE
    inp_up._input.mi.dwFlags = MOUSEEVENTF_LEFTUP
    inp_up._input.mi.dwExtraInfo = ctypes.pointer(ctypes.c_ulong(0))

    user32.SendInput(1, ctypes.byref(inp_down), ctypes.sizeof(INPUT))
    time.sleep(0.02)
    user32.SendInput(1, ctypes.byref(inp_up), ctypes.sizeof(INPUT))


# ============================================================
# LOGGING
# ============================================================
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "autodrawer.log")
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, mode="w", encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)
logging.getLogger("numba").setLevel(logging.WARNING)
logging.getLogger("PIL").setLevel(logging.WARNING)
log = logging.getLogger("AutoDrawer")

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class AutoDrawerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("AutoDrawer Bot")
        self.geometry("900x780")

        self.image_path = None
        self.original_image = None

        self.top_left = None
        self.bottom_right = None
        self.palette_btn = None
        self.palette_colors = {}  # {(R,G,B): (X,Y)}

        self.listener = None
        self.is_drawing = False

        self.setup_ui()
        log.info("AutoDrawer iniciado correctamente.")

    def setup_ui(self):
        self.left_frame = ctk.CTkFrame(self, width=420)
        self.left_frame.pack(side="left", fill="y", padx=10, pady=10)

        self.right_frame = ctk.CTkFrame(self)
        self.right_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        # --- LEFT FRAME ---
        ctk.CTkLabel(self.left_frame, text="Configuración de Imagen", font=("Arial", 16, "bold")).pack(pady=10)

        self.btn_load_img = ctk.CTkButton(self.left_frame, text="Cargar Imagen", command=self.load_image)
        self.btn_load_img.pack(pady=5)

        # --- Resolución ---
        frame_res = ctk.CTkFrame(self.left_frame, fg_color="transparent")
        frame_res.pack(pady=5, padx=10, fill="x")
        ctk.CTkLabel(frame_res, text="Resolución X:").pack(side="left", padx=(5, 2))
        self.entry_res_x = ctk.CTkEntry(frame_res, width=60)
        self.entry_res_x.insert(0, "360")
        self.entry_res_x.pack(side="left", padx=2)
        ctk.CTkLabel(frame_res, text="Y:").pack(side="left", padx=2)
        self.entry_res_y = ctk.CTkEntry(frame_res, width=60)
        self.entry_res_y.insert(0, "360")
        self.entry_res_y.pack(side="left", padx=(2, 5))

        # --- Compensación de Cuadrícula (Anti-Rayas) ---
        frame_grid = ctk.CTkFrame(self.left_frame, fg_color="transparent")
        frame_grid.pack(pady=5, padx=10, fill="x")
        self.grid_var = ctk.BooleanVar(value=False)  # por defecto desactivado
        self.chk_grid = ctk.CTkCheckBox(frame_grid, text="Evitar líneas gruesas (Anti-Rayas)", variable=self.grid_var)
        self.chk_grid.pack(pady=5, padx=5, fill="x")

        subframe_grid = ctk.CTkFrame(frame_grid, fg_color="transparent")
        subframe_grid.pack(fill="x", padx=5, pady=2)
        ctk.CTkLabel(subframe_grid, text="Píxeles x bloque:", font=("Arial", 11)).pack(side="left")
        self.entry_grid_size = ctk.CTkEntry(subframe_grid, width=35)
        self.entry_grid_size.insert(0, "5")
        self.entry_grid_size.pack(side="left", padx=2)

        ctk.CTkLabel(subframe_grid, text="Grosor raya:", font=("Arial", 11)).pack(side="left", padx=(5, 0))
        self.entry_grid_gap = ctk.CTkEntry(subframe_grid, width=35)
        self.entry_grid_gap.insert(0, "1")
        self.entry_grid_gap.pack(side="left", padx=2)

        # Delays
        ctk.CTkLabel(self.left_frame, text="Ajustes de Velocidad (ms)", font=("Arial", 16, "bold")).pack(pady=(10, 5))
        delay_frame = ctk.CTkFrame(self.left_frame, fg_color="transparent")
        delay_frame.pack(pady=5)

        delay_labels = [
            ("Intervalo entre píxeles:", "entry_interval", "15"),
            ("Pausa antes de clic píxel:", "entry_pixel_pause", "0"),
            ("Espera al abrir paleta:", "entry_palette_open_delay", "800"),
            ("Espera al elegir color:", "entry_palette_select_delay", "800"),
            ("Pausa tras cambiar color:", "entry_after_color_delay", "400"),
        ]
        for i, (label_text, attr_name, default) in enumerate(delay_labels):
            ctk.CTkLabel(delay_frame, text=label_text).grid(row=i, column=0, padx=5, sticky="w", pady=2)
            entry = ctk.CTkEntry(delay_frame, width=60)
            entry.insert(0, default)
            entry.grid(row=i, column=1, padx=5, pady=2)
            setattr(self, attr_name, entry)

        # Coordenadas
        ctk.CTkLabel(self.left_frame, text="Coordenadas del Lienzo", font=("Arial", 16, "bold")).pack(pady=10)

        self.btn_tl = ctk.CTkButton(self.left_frame, text="Capturar Arriba-Izquierda",
                                    command=lambda: self.start_capture("tl"))
        self.btn_tl.pack(pady=5)
        self.lbl_tl = ctk.CTkLabel(self.left_frame, text="No definido")
        self.lbl_tl.pack(pady=(0, 5))

        self.btn_br = ctk.CTkButton(self.left_frame, text="Capturar Abajo-Derecha",
                                    command=lambda: self.start_capture("br"))
        self.btn_br.pack(pady=5)
        self.lbl_br = ctk.CTkLabel(self.left_frame, text="No definido")
        self.lbl_br.pack(pady=(0, 5))

        self.btn_pal = ctk.CTkButton(self.left_frame, text="Botón de Abrir Paleta",
                                     command=lambda: self.start_capture("pal"))
        self.btn_pal.pack(pady=5)
        self.lbl_pal = ctk.CTkLabel(self.left_frame, text="No definido")
        self.lbl_pal.pack(pady=(0, 5))

        # Empezar
        self.btn_start = ctk.CTkButton(self.left_frame, text="¡Empezar a Dibujar!", command=self.start_drawing,
                                       fg_color="green", hover_color="darkgreen")
        self.btn_start.pack(side="bottom", pady=20)

        # Barra de progreso
        progress_frame = ctk.CTkFrame(self.left_frame, fg_color="transparent")
        progress_frame.pack(side="bottom", fill="x", padx=10, pady=(5, 0))
        self.progress_bar = ctk.CTkProgressBar(progress_frame, width=300, height=18)
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", pady=(0, 2))
        self.lbl_progress = ctk.CTkLabel(progress_frame, text="0 / 0  —  0%", font=("Arial", 12))
        self.lbl_progress.pack(pady=(0, 2))

        self.lbl_status = ctk.CTkLabel(self.left_frame, text="Estado: Esperando", text_color="yellow")
        self.lbl_status.pack(side="bottom", pady=5)

        # --- RIGHT FRAME ---
        ctk.CTkLabel(self.right_frame, text="Previsualización", font=("Arial", 16, "bold")).pack(pady=10)
        self.lbl_preview = ctk.CTkLabel(self.right_frame, text="Sin imagen",
                                        width=250, height=250, fg_color="gray20")
        self.lbl_preview.pack(pady=10)

        ctk.CTkLabel(self.right_frame, text="Paleta de Colores", font=("Arial", 16, "bold")).pack(pady=10)
        palette_btns_frame = ctk.CTkFrame(self.right_frame, fg_color="transparent")
        palette_btns_frame.pack(pady=5)

        self.btn_add_color = ctk.CTkButton(palette_btns_frame, text="Añadir Color (Clic)",
                                           command=lambda: self.start_capture("color"), width=140)
        self.btn_add_color.grid(row=0, column=0, padx=5)
        self.btn_save_palette = ctk.CTkButton(palette_btns_frame, text="Guardar Paleta",
                                              command=self.save_palette, width=120,
                                              fg_color="#555555", hover_color="#666666")
        self.btn_save_palette.grid(row=0, column=1, padx=5)
        self.btn_load_palette = ctk.CTkButton(palette_btns_frame, text="Cargar Paleta",
                                              command=self.load_palette, width=120,
                                              fg_color="#555555", hover_color="#666666")
        self.btn_load_palette.grid(row=0, column=2, padx=5)
        self.btn_clear_palette = ctk.CTkButton(palette_btns_frame, text="Borrar Paleta",
                                               command=self.clear_palette, width=120,
                                               fg_color="#8B0000", hover_color="#A00000")
        self.btn_clear_palette.grid(row=1, column=0, columnspan=3, pady=5)

        self.lbl_color_count = ctk.CTkLabel(self.right_frame, text="Colores mapeados: 0")
        self.lbl_color_count.pack(pady=2)
        self.scroll_colors = ctk.CTkScrollableFrame(self.right_frame, width=350, height=150)
        self.scroll_colors.pack(pady=5, fill="both", expand=True)

    # ========================
    #  IMAGEN
    # ========================

    def load_image(self):
        filepath = filedialog.askopenfilename(
            filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.bmp")])
        if filepath:
            self.image_path = filepath
            img_rgba = Image.open(filepath).convert("RGBA")
            self.original_image = self.collapse_stripes(img_rgba)
            log.info(f"Imagen cargada: {filepath} | Tamaño final: {self.original_image.size}")
            self.update_preview()

    def collapse_stripes(self, img_rgba):
        """
        Recorta filas/columnas totalmente transparentes.
        """
        import numpy as np
        data = np.array(img_rgba)
        alpha = data[:, :, 3]
        rows = np.any(alpha > 10, axis=1)
        cols = np.any(alpha > 10, axis=0)
        if np.any(rows) and np.any(cols):
            r0 = int(np.argmax(rows))
            r1 = int(len(rows) - np.argmax(rows[::-1]))
            c0 = int(np.argmax(cols))
            c1 = int(len(cols) - np.argmax(cols[::-1]))
            log.info(f"Bounding box del contenido: ({c0},{r0}) -> ({c1},{r1})")
            return img_rgba.crop((c0, r0, c1, r1))
        return img_rgba

    def update_preview(self):
        if self.original_image:
            img = self.original_image.copy()
            img.thumbnail((250, 250))
            ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
            self.lbl_preview.configure(image=ctk_img, text="")

    # ========================
    #  CAPTURA
    # ========================

    def start_capture(self, target):
        if self.listener is not None:
            return
        self.lbl_status.configure(text="Haz clic en la pantalla...", text_color="orange")
        log.info(f"Esperando clic del usuario para capturar: {target}")

        def on_click(x, y, button, pressed):
            if pressed:
                self.after(0, self.handle_capture, target, int(x), int(y))
                return False

        self.listener = mouse.Listener(on_click=on_click)
        self.listener.start()

    def handle_capture(self, target, x, y):
        self.listener = None
        self.lbl_status.configure(text="Estado: Esperando", text_color="yellow")

        if target == "tl":
            self.top_left = (x, y)
            self.lbl_tl.configure(text=f"X: {x}, Y: {y}")
            log.info(f"Esquina Superior-Izquierda capturada: ({x}, {y})")

        elif target == "br":
            self.bottom_right = (x, y)
            self.lbl_br.configure(text=f"X: {x}, Y: {y}")
            log.info(f"Esquina Inferior-Derecha capturada: ({x}, {y})")

        elif target == "pal":
            self.palette_btn = (x, y)
            self.lbl_pal.configure(text=f"X: {x}, Y: {y}")
            log.info(f"Botón de Paleta capturado: ({x}, {y})")

        elif target == "color":
            try:
                img = ImageGrab.grab(bbox=(x, y, x + 1, y + 1))
                color = img.getpixel((0, 0))
                if len(color) == 4:
                    color = color[:3]
                self.palette_colors[color] = (x, y)
                log.info(f"Color capturado: RGB{color} en coordenada ({x}, {y})")
                self.update_color_list()
            except Exception as e:
                log.error(f"Error capturando color: {e}")
                messagebox.showerror("Error", f"No se pudo capturar el color: {e}")

    # ========================
    #  PALETA
    # ========================

    def update_color_list(self):
        for widget in self.scroll_colors.winfo_children():
            widget.destroy()
        for color, coord in self.palette_colors.items():
            hex_color = '#%02x%02x%02x' % color
            frame = ctk.CTkFrame(self.scroll_colors)
            frame.pack(fill="x", pady=2)
            color_box = ctk.CTkLabel(frame, text="", width=20, height=20,
                                     fg_color=hex_color, corner_radius=5)
            color_box.pack(side="left", padx=5, pady=5)
            lbl = ctk.CTkLabel(frame, text=f"RGB: {color} | X:{coord[0]} Y:{coord[1]}")
            lbl.pack(side="left", padx=5)
            btn_del = ctk.CTkButton(frame, text="X", width=28, height=28,
                                    fg_color="#8B0000", hover_color="#A00000",
                                    command=lambda c=color: self.remove_color(c))
            btn_del.pack(side="right", padx=5)
        self.lbl_color_count.configure(text=f"Colores mapeados: {len(self.palette_colors)}")

    def remove_color(self, color):
        if color in self.palette_colors:
            del self.palette_colors[color]
            self.update_color_list()

    def clear_palette(self):
        if self.palette_colors:
            if messagebox.askyesno("Confirmar", "¿Borrar todos los colores de la paleta?"):
                self.palette_colors.clear()
                self.update_color_list()

    def save_palette(self):
        if not self.palette_colors:
            messagebox.showwarning("Paleta Vacía", "No hay colores para guardar.")
            return
        filepath = filedialog.asksaveasfilename(
            defaultextension=".json", filetypes=[("JSON Files", "*.json")],
            initialfile="paleta.json", initialdir=os.path.dirname(os.path.abspath(__file__))
        )
        if not filepath:
            return
        data = {}
        for color, coord in self.palette_colors.items():
            key = f"{color[0]},{color[1]},{color[2]}"
            data[key] = list(coord)
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            log.info(f"Paleta guardada: {len(data)} colores en {filepath}")
            messagebox.showinfo("Guardado", f"Paleta guardada con {len(data)} colores.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar: {e}")

    def load_palette(self):
        filepath = filedialog.askopenfilename(
            filetypes=[("JSON Files", "*.json")],
            initialdir=os.path.dirname(os.path.abspath(__file__))
        )
        if not filepath:
            return
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            loaded = {}
            for key, coord in data.items():
                parts = key.split(",")
                color = (int(parts[0]), int(parts[1]), int(parts[2]))
                loaded[color] = tuple(coord)
            self.palette_colors = loaded
            self.update_color_list()
            log.info(f"Paleta cargada: {len(loaded)} colores desde {filepath}")
            messagebox.showinfo("Cargado", f"Se cargaron {len(loaded)} colores.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar la paleta: {e}")

    # ========================
    #  LÓGICA DE DIBUJO
    # ========================

    def do_click(self, x, y, description=""):
        log.debug(f"CLICK en ({x}, {y}) — {description}")
        native_click(x, y)

    def start_drawing(self):
        if not self.original_image:
            messagebox.showwarning("Falta Imagen", "Carga una imagen primero.")
            return
        if not self.top_left or not self.bottom_right:
            messagebox.showwarning("Faltan Coordenadas", "Configura las esquinas del lienzo.")
            return
        if not self.palette_btn:
            messagebox.showwarning("Falta Botón", "Configura el botón de la paleta.")
            return
        if not self.palette_colors:
            messagebox.showwarning("Falta Paleta", "Añade al menos un color a la paleta.")
            return

        try:
            res_x = int(self.entry_res_x.get())
            res_y = int(self.entry_res_y.get())
            delays = {
                'interval': int(self.entry_interval.get()) / 1000.0,
                'pixel_pause': int(self.entry_pixel_pause.get()) / 1000.0,
                'palette_open': int(self.entry_palette_open_delay.get()) / 1000.0,
                'palette_select': int(self.entry_palette_select_delay.get()) / 1000.0,
                'after_color': int(self.entry_after_color_delay.get()) / 1000.0,
            }
            grid_settings = {
                'use_grid': self.grid_var.get(),
                'size': int(self.entry_grid_size.get()) if self.grid_var.get() else 0,
                'gap': float(self.entry_grid_gap.get()) if self.grid_var.get() else 0,
            }
        except ValueError:
            messagebox.showerror("Error", "Resolución y delays deben ser números enteros.")
            return

        log.info("=" * 60)
        log.info("INICIO DE DIBUJO")
        log.info(f"  Resolución: {res_x}x{res_y}")
        log.info(f"  Delays: {delays}")
        log.info(f"  Esquina TL: {self.top_left}")
        log.info(f"  Esquina BR: {self.bottom_right}")
        log.info(f"  Botón Paleta: {self.palette_btn}")
        log.info(f"  Colores en paleta: {len(self.palette_colors)}")
        for c, coord in self.palette_colors.items():
            log.info(f"    RGB{c} -> clic en ({coord[0]}, {coord[1]})")
        log.info("=" * 60)

        self.is_drawing = True
        self.btn_start.configure(state="disabled")
        self.progress_bar.set(0)
        self.lbl_progress.configure(text="0 / 0  —  0%")

        threading.Thread(target=self.draw_process,
                         args=(res_x, res_y, delays, grid_settings),
                         daemon=True).start()

    def draw_process(self, res_x, res_y, delays, grid_settings):
        try:
            self._draw_process_inner(res_x, res_y, delays, grid_settings)
        except Exception as e:
            log.error(f"ERROR FATAL en draw_process: {e}", exc_info=True)
            self.is_drawing = False
            self.after(0, self.finish_drawing)

    def _draw_process_inner(self, res_x, res_y, delays, grid_settings=None):
        from PIL import ImageOps
        self.after(0, lambda: self.lbl_status.configure(
            text="Procesando imagen (Cuantización)...", text_color="cyan"))

        # 1. Redimensionar manteniendo proporción (padding)
        img = self.original_image.copy()
        img = ImageOps.pad(img, (res_x, res_y),
                           method=Image.Resampling.LANCZOS,
                           color=(0, 0, 0, 0))
        log.info(f"Imagen redimensionada y ajustada a {res_x}x{res_y} con LANCZOS")

        # 2. Cuantización
        colors_map = defaultdict(list)
        palette = list(self.palette_colors.keys())
        log.info(f"Paleta tiene {len(palette)} colores")

        for y in range(res_y):
            for x in range(res_x):
                pixel = img.getpixel((x, y))
                if len(pixel) == 4 and pixel[3] < 240:
                    continue
                rgb = pixel[:3]
                closest_color = min(palette, key=lambda p: math.dist(rgb, p))
                colors_map[closest_color].append((x, y))

        total_pixels = sum(len(coords) for coords in colors_map.values())
        color_order = list(colors_map.keys())
        log.info(f"Cuantización completada: {total_pixels} píxeles en {len(color_order)} colores")
        for c in color_order:
            log.info(f"  Color RGB{c}: {len(colors_map[c])} píxeles")

        if total_pixels == 0:
            log.warning("No hay píxeles para dibujar.")
            self.after(0, lambda: messagebox.showwarning(
                "Sin píxeles", "No hay píxeles para dibujar."))
            self.after(0, self.finish_drawing)
            return

        for i in range(3, 0, -1):
            self.after(0, lambda sec=i, tp=total_pixels, cl=len(color_order): self.lbl_status.configure(
                text=f"Empezando en {sec}s... ({tp} px, {cl} colores)", text_color="yellow"))
            log.info(f"Esperando {i} segundos antes de empezar a dibujar...")
            time.sleep(1)

        if keyboard.is_pressed('esc'):
            log.info("ESC detectado, abortando.")
            self.is_drawing = False
            self.after(0, self.finish_drawing)
            return

        drawn_pixels = 0
        self.after(0, lambda: self.progress_bar.set(0))
        self.after(0, lambda tp=total_pixels: self.lbl_progress.configure(
            text=f"0 / {tp}  —  0%"))

        # ============================================================
        # CÁLCULO DE POSICIÓN EN PANTALLA (LINEAL + Anti-Rayas opcional)
        # ============================================================
        dist_x = self.bottom_right[0] - self.top_left[0]
        dist_y = self.bottom_right[1] - self.top_left[1]

        steps_x = max(1, res_x - 1)
        steps_y = max(1, res_y - 1)

        raw_step_x = dist_x / steps_x
        raw_step_y = dist_y / steps_y

        use_grid = (
            grid_settings is not None
            and grid_settings.get('use_grid', False)
            and grid_settings.get('size', 0) > 0
        )

        if use_grid:
            grid_size = int(grid_settings['size'])
            grid_gap = float(grid_settings['gap'])
            num_gaps_x = (res_x - 1) // grid_size
            num_gaps_y = (res_y - 1) // grid_size
            total_units_x = steps_x + num_gaps_x * grid_gap
            total_units_y = steps_y + num_gaps_y * grid_gap
            cell_w = dist_x / total_units_x if total_units_x > 0 else raw_step_x
            cell_h = dist_y / total_units_y if total_units_y > 0 else raw_step_y

            def px_to_screen(px, py):
                offset_x = (px // grid_size) * grid_gap * cell_w
                offset_y = (py // grid_size) * grid_gap * cell_h
                sx = self.top_left[0] + px * cell_w + offset_x
                sy = self.top_left[1] + py * cell_h + offset_y
                return int(round(sx)), int(round(sy))

            log.info(
                f"Modo Anti-Rayas ACTIVO (grid_size={grid_size}, grid_gap={grid_gap}, "
                f"gapsX={num_gaps_x}, gapsY={num_gaps_y})"
            )
        else:
            cell_w = raw_step_x
            cell_h = raw_step_y

            def px_to_screen(px, py):
                sx = self.top_left[0] + px * cell_w
                sy = self.top_left[1] + py * cell_h
                return int(round(sx)), int(round(sy))

            log.info("Modo Anti-Rayas DESACTIVADO (mapeo lineal).")

        log.info(f"Distancia total lienzo: X={dist_x}, Y={dist_y}")
        log.info(f"Paso base por píxel: X={cell_w:.4f}, Y={cell_h:.4f}")

        # ============================================================
        # DIBUJO
        # ============================================================
        for i, (color_rgb, pixels) in enumerate(colors_map.items()):
            if not self.is_drawing or keyboard.is_pressed('esc'):
                log.info("ESC o is_drawing=False detectado, parando.")
                break

            rgb_tuple = tuple(color_rgb)
            pal_coord = self.palette_colors.get(rgb_tuple)

            log.info(f"--- Color {i+1}/{len(colors_map)}: RGB{rgb_tuple} ({len(pixels)} píxeles) ---")

            if pal_coord:
                log.info(f"=== CAMBIO DE COLOR: RGB{rgb_tuple} ===")
                log.info(f"  Paso 1: Clic en botón paleta {self.palette_btn}")
                native_click(*self.palette_btn)

                log.info(f"  Esperando {delays['palette_open']}s a que la paleta abra...")
                time.sleep(delays['palette_open'])

                log.info(f"  Paso 2: Clic en color RGB{rgb_tuple} en {pal_coord}")
                native_click(*pal_coord)

                log.info(f"  Esperando {delays['palette_select']}s a que se cierre la paleta...")
                time.sleep(delays['palette_select'])

                time.sleep(0.4)
                log.info("  Pausa extra de 0.4s tras cambiar color.")
                log.info(f"  Color RGB{rgb_tuple} seleccionado. Listo para dibujar.")
            else:
                log.warning(f"  [!] Color RGB{rgb_tuple} no está en palette_colors. Saltando cambio de color.")

            # Evitar repetir clics en la misma coord para este color
            used_coords = set()

            for j, (px_, py_) in enumerate(pixels):
                if keyboard.is_pressed('esc'):
                    log.info("ESC detectado durante dibujo de píxeles.")
                    self.is_drawing = False
                    break

                screen_x, screen_y = px_to_screen(px_, py_)
                coord = (screen_x, screen_y)
                if coord in used_coords:
                    continue
                used_coords.add(coord)

                if delays['pixel_pause'] > 0:
                    time.sleep(delays['pixel_pause'])

                native_click(screen_x, screen_y)

                if delays['interval'] > 0:
                    time.sleep(delays['interval'])

                drawn_pixels += 1

                if drawn_pixels % 20 == 0 or drawn_pixels == total_pixels:
                    pct = drawn_pixels / total_pixels
                    pct_int = int(pct * 100)
                    self.after(0, lambda p=pct: self.progress_bar.set(p))
                    self.after(0, lambda dp=drawn_pixels, tp=total_pixels, pi=pct_int: self.lbl_progress.configure(
                        text=f"{dp} / {tp}  —  {pi}%"))

                if drawn_pixels % 200 == 0:
                    pct_int = int(drawn_pixels / total_pixels * 100)
                    log.info(f"  Progreso: {drawn_pixels}/{total_pixels} ({pct_int}%)")
                    self.after(0, lambda dp=drawn_pixels, tp=total_pixels, pi=pct_int: self.lbl_status.configure(
                        text=f"Dibujando... {dp}/{tp} ({pi}%) — ESC para parar", text_color="orange"))

            log.info(f"  Terminados los {len(pixels)} píxeles de RGB{rgb_tuple}.")

        log.info(f"Dibujo finalizado. Total dibujados: {drawn_pixels}/{total_pixels}")
        self.is_drawing = False
        self.after(0, lambda: self.progress_bar.set(
            1.0 if drawn_pixels >= total_pixels else drawn_pixels / max(total_pixels, 1)))
        self.after(200, self.finish_drawing)

    def finish_drawing(self):
        self.btn_start.configure(state="normal")
        self.lbl_status.configure(text="Estado: Finalizado / Detenido", text_color="green")
        log.info("Proceso de dibujo terminado.")
        messagebox.showinfo("Información", "El proceso de dibujo ha finalizado o ha sido detenido (ESC).")


if __name__ == "__main__":
    app = AutoDrawerApp()
    app.mainloop()