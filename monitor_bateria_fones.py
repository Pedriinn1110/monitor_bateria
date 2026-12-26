"""Monitor de bateria para fones Bluetooth e Corsair HS80 RGB Wireless."""

import asyncio
import ctypes
import queue
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
import winreg
import winsound

import hid
import pystray
from PIL import Image, ImageDraw, ImageFont, ImageTk

VENDOR_ID = 0x1B1C
RECEIVER_PID = 0x0A6B
HEADSET_PID = 0x0A69
USAGE_PAGE = 0xFF42
POLL_SECONDS = 20
LOW_BATTERY_THRESHOLD = 30
RATED_HOURS = 20  # autonomia máxima anunciada pela Corsair para o HS80 RGB Wireless original

BG = "#0b1020"
CARD = "#141c2e"
CARD_HI = "#1b2740"
TEXT = "#eef3ff"
MUTED = "#8290aa"
ACCENT = "#67e8c2"
BLUE = "#69a7ff"
AMBER = "#ffca70"
STARTUP_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_NAME = "MonitorBateriaFones"
BATTERY_SERVICE_UUID = "0000180f-0000-1000-8000-00805f9b34fb"
BATTERY_LEVEL_UUID = "00002a19-0000-1000-8000-00805f9b34fb"
HEADPHONE_NAME_HINTS = (
    "headphone", "headset", "earbud", "earphone", "airpods", "buds", "sony",
    "jbl", "bose", "sennheiser", "beats", "soundcore", "anker", "nothing",
    "galaxy", "wf-", "wh-", "tws", "jabra", "poly", "plantronics", "hyperx",
    "shokz", "skullcandy", "edifier", "marshall", "huawei", "xiaomi", "oneplus",
    "oppo", "realme", "logitech", "audio-technica", "earfun", "technics",
)


class _Guid(ctypes.Structure):
    _fields_ = [
        ("data1", ctypes.c_ulong), ("data2", ctypes.c_ushort),
        ("data3", ctypes.c_ushort), ("data4", ctypes.c_ubyte * 8),
    ]


class _DevPropKey(ctypes.Structure):
    _fields_ = [("fmtid", _Guid), ("pid", ctypes.c_ulong)]


def _guid(data1, data2, data3, data4):
    return _Guid(data1, data2, data3, (ctypes.c_ubyte * 8)(*data4))


BLUETOOTH_BATTERY_KEY = _DevPropKey(
    _guid(0x104EA319, 0x6EE2, 0x4701, (0xBD, 0x47, 0x8D, 0xDB, 0xF4, 0x25, 0xBB, 0xE5)), 2)
DEVICE_FRIENDLY_NAME_KEY = _DevPropKey(
    _guid(0xA45C254E, 0xDF1C, 0x4EFD, (0x80, 0x20, 0x67, 0xD1, 0x46, 0xA8, 0x50, 0xE0)), 14)


def find_devices():
    devices = hid.enumerate(VENDOR_ID, 0)
    candidates = [
        item for item in devices
        if item.get("product_id") in (RECEIVER_PID, HEADSET_PID)
        and item.get("usage_page") == USAGE_PAGE
        and item.get("usage") == 1
        and item.get("interface_number", -1) == 3
    ]
    # Prefer direct USB; fall back to the wireless receiver.
    candidates.sort(key=lambda item: item["product_id"] != HEADSET_PID)
    return candidates


def read_battery(item):
    endpoint = 0x09 if item["product_id"] == RECEIVER_PID else 0x08
    device = hid.device()
    device.open_path(item["path"])
    try:
        device.set_nonblocking(0)
        packet = bytearray(64)
        packet[0:4] = bytes((0x02, endpoint, 0x02, 0x0F))
        if device.write(packet) != len(packet):
            return None
        deadline = time.monotonic() + 1.5
        while time.monotonic() < deadline:
            response = device.read(64, 200)
            if len(response) >= 6 and response[0] == 0x01:
                expected_channel = endpoint - 0x08
                if bytes(response[1:4]) == bytes((expected_channel, 0x02, 0x00)):
                    tenths = response[4] | (response[5] << 8)
                    if 0 <= tenths <= 1000:
                        return tenths / 10
        return None
    finally:
        device.close()


def read_windows_bluetooth_batteries():
    """Read battery percentages Windows already has for connected Bluetooth devices."""
    cfgmgr = ctypes.WinDLL("CfgMgr32.dll")
    enum_size = cfgmgr.CM_Get_Device_ID_List_SizeW
    enum_size.argtypes = [ctypes.POINTER(ctypes.c_ulong), ctypes.c_wchar_p, ctypes.c_ulong]
    enum_size.restype = ctypes.c_ulong
    enum_list = cfgmgr.CM_Get_Device_ID_ListW
    enum_list.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_wchar),
                          ctypes.c_ulong, ctypes.c_ulong]
    enum_list.restype = ctypes.c_ulong
    locate = cfgmgr.CM_Locate_DevNodeW
    locate.argtypes = [ctypes.POINTER(ctypes.c_ulong), ctypes.c_wchar_p, ctypes.c_ulong]
    locate.restype = ctypes.c_ulong
    get_property = cfgmgr.CM_Get_DevNode_PropertyW
    get_property.argtypes = [
        ctypes.c_ulong, ctypes.POINTER(_DevPropKey), ctypes.POINTER(ctypes.c_ulong),
        ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong), ctypes.c_ulong,
    ]
    get_property.restype = ctypes.c_ulong

    def property_bytes(devinst, key, capacity):
        data_type = ctypes.c_ulong()
        size = ctypes.c_ulong(capacity)
        buffer = (ctypes.c_ubyte * capacity)()
        result = get_property(devinst, ctypes.byref(key), ctypes.byref(data_type),
                              ctypes.cast(buffer, ctypes.c_void_p), ctypes.byref(size), 0)
        if result != 0:
            return None, None
        return data_type.value, bytes(buffer[:size.value])

    devices = []
    seen = set()
    # Windows publishes classic HFP and BLE battery readings on Bluetooth PnP nodes.
    for enumerator in ("BTHHFENUM", "BTHENUM", "BTHLE", "BTHLEDEVICE"):
        flags = 0x00000001 | 0x00000100  # enumerator filter + present devices only
        count = ctypes.c_ulong()
        if enum_size(ctypes.byref(count), enumerator, flags) != 0 or not count.value:
            continue
        ids = ctypes.create_unicode_buffer(count.value)
        if enum_list(enumerator, ids, count.value, flags) != 0:
            continue
        for instance_id in ids[:].split("\0"):
            if not instance_id:
                continue
            devinst = ctypes.c_ulong()
            if locate(ctypes.byref(devinst), instance_id, 0) != 0:
                continue
            value_type, raw = property_bytes(devinst.value, BLUETOOTH_BATTERY_KEY, 4)
            if value_type != 0x11 or not raw or raw[0] > 100:
                continue
            name_type, name_raw = property_bytes(devinst.value, DEVICE_FRIENDLY_NAME_KEY, 512)
            if name_type == 0x12 and name_raw:
                name = name_raw.decode("utf-16-le", errors="ignore").split("\0", 1)[0].strip()
            else:
                name = ""
            hfp_node = instance_id.upper().startswith("BTHHFENUM\\")
            if not hfp_node and not any(token in name.lower() for token in HEADPHONE_NAME_HINTS):
                continue
            identity = (name.lower(), raw[0])
            if identity not in seen:
                seen.add(identity)
                devices.append((float(raw[0]), name or "Bluetooth headset"))
    return devices


async def read_ble_battery():
    """Read the standard BLE Battery Service when a headset exposes it."""
    from bleak import BleakClient, BleakScanner

    discovered = await BleakScanner.discover(timeout=3.0, return_adv=True)
    candidates = []
    for device, advertisement in discovered.values():
        name = (device.name or advertisement.local_name or "").strip()
        services = {value.lower() for value in advertisement.service_uuids}
        advertises_battery = BATTERY_SERVICE_UUID in services
        likely_headset = any(token in name.lower() for token in HEADPHONE_NAME_HINTS)
        if advertises_battery or likely_headset:
            candidates.append((not advertises_battery, device, name))

    candidates.sort(key=lambda item: item[0])
    for _, device, name in candidates[:3]:
        try:
            async with BleakClient(device, timeout=4.0) as client:
                characteristic = client.services.get_characteristic(BATTERY_LEVEL_UUID)
                if characteristic is None:
                    continue
                value = await client.read_gatt_char(characteristic)
                if value and 0 <= value[0] <= 100:
                    return float(value[0]), name or device.address
        except Exception:
            continue
    return None


def tray_image(level):
    image = Image.new("RGBA", (64, 64), (11, 16, 32, 255))
    draw = ImageDraw.Draw(image)
    color = (255, 202, 112) if level is not None and level <= LOW_BATTERY_THRESHOLD else (103, 232, 194)
    draw.rounded_rectangle((2, 2, 62, 62), radius=16, fill=(20, 28, 46), outline=(44, 59, 82), width=2)
    draw.arc((9, 9, 55, 55), start=0, end=359, fill=(48, 62, 84), width=5)
    if level is not None:
        draw.arc((9, 9, 55, 55), start=-90, end=-90 + max(2, min(100, level)) * 3.6,
                 fill=color, width=5)
    font_path = r"C:\Windows\Fonts\segoeuib.ttf"
    try:
        font = ImageFont.truetype(font_path, 22 if level is None or level < 100 else 17)
    except OSError:
        font = ImageFont.load_default()
    label = "--" if level is None else str(int(level))
    draw.text((32, 33), label, fill=(238, 243, 255), font=font, anchor="mm")
    return image


def startup_command():
    executable = sys.executable
    if getattr(sys, "frozen", False):
        return subprocess.list2cmdline([executable, "--minimized"])
    if executable.lower().endswith("python.exe"):
        windowless = executable[:-10] + "pythonw.exe"
        if os.path.isfile(windowless):
            executable = windowless
    script = str(Path(__file__).resolve())
    return subprocess.list2cmdline([executable, script, "--minimized"])


def startup_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_KEY, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, STARTUP_NAME)
        return True
    except FileNotFoundError:
        return False


def set_startup(enabled):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, STARTUP_NAME, 0, winreg.REG_SZ, startup_command())
        else:
            try:
                winreg.DeleteValue(key, STARTUP_NAME)
            except FileNotFoundError:
                pass


class HeadphoneBatteryPanel:
    def __init__(self, root, start_minimized=False):
        self.root = root
        self.root.title("Monitor de bateria dos fones")
        self.root.geometry("500x780")
        self.root.minsize(460, 740)
        self.root.configure(bg=BG)
        bundle_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        icon_file = bundle_dir / "icone_fones.ico"
        self.window_icon = None
        if icon_file.exists():
            try:
                self.window_icon = ImageTk.PhotoImage(Image.open(icon_file).convert("RGBA"))
                self.root.iconphoto(True, self.window_icon)
            except Exception:
                try:
                    self.root.iconbitmap(str(icon_file))
                except tk.TclError:
                    pass
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        if start_minimized:
            self.root.withdraw()

        self.results = queue.Queue()
        self.read_lock = threading.Lock()
        self.auto = tk.BooleanVar(value=True)
        self.startup = tk.BooleanVar(value=startup_enabled())
        self.busy = False
        self.closed = False
        self.last_alert = None
        self.popup = None
        self.level = None
        self.device_name = None
        self.tray_icon = None

        self._build()
        self._setup_tray()
        self.root.after(500, self.refresh)
        self.root.after(POLL_SECONDS * 1000, self._auto_tick)
        self.root.after(100, self._drain_results)
        self._animate_ring()

    def _setup_tray(self):
        menu = pystray.Menu(
            pystray.MenuItem(lambda item: self._tray_status(), None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Abrir monitor", self._tray_open, default=True),
            pystray.MenuItem("Consultar agora", self._tray_refresh),
            pystray.MenuItem("Sair", self._tray_exit),
        )
        self.tray_icon = pystray.Icon(
            "Wireless Headphone Battery Monitor", tray_image(None),
            "Bateria dos fones: aguardando leitura", menu=menu,
        )
        try:
            self.tray_icon.run_detached()
        except Exception:
            self.tray_icon = None

    def _tray_status(self):
        if self.level is None:
            return "Fones: aguardando leitura"
        return f"{self.device_name or 'Fone'}: {self.level:g}%"

    def _update_tray(self):
        if self.tray_icon is None:
            return
        self.tray_icon.icon = tray_image(self.level)
        self.tray_icon.title = self._tray_status()
        self.tray_icon.update_menu()

    def _tray_open(self, icon, item):
        self.root.after(0, self.show_window)

    def _tray_refresh(self, icon, item):
        self.root.after(0, self.refresh)

    def _tray_exit(self, icon, item):
        self.root.after(0, self.exit_app)

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _build(self):
        outer = tk.Frame(self.root, bg=BG, padx=28, pady=24)
        outer.pack(fill="both", expand=True)

        head = tk.Frame(outer, bg=BG)
        head.pack(fill="x")
        mark = tk.Canvas(head, width=46, height=46, bg=BG, highlightthickness=0)
        mark.pack(side="left")
        mark.create_oval(3, 3, 43, 43, fill=CARD_HI, outline="")
        mark.create_text(23, 23, text="⌁", fill=ACCENT, font=("Segoe UI Symbol", 25, "bold"))
        titles = tk.Frame(head, bg=BG)
        titles.pack(side="left", padx=11)
        tk.Label(titles, text="FONES  /  BATERIA", bg=BG, fg=TEXT,
                 font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(titles, text="Monitor de fones sem fio", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 0))
        self.live_dot = tk.Label(head, text="●  AO VIVO", bg=BG, fg=ACCENT,
                                 font=("Segoe UI", 9, "bold"))
        self.live_dot.pack(side="right", anchor="n", pady=8)

        self.hero = tk.Frame(outer, bg=CARD, highlightthickness=1, highlightbackground="#202c43")
        self.hero.pack(fill="x", pady=(25, 14))
        self.gauge = tk.Canvas(self.hero, width=250, height=250, bg=CARD, highlightthickness=0)
        self.gauge.pack(pady=(18, 1))
        self.value_text = self.gauge.create_text(125, 111, text="--%", fill=TEXT,
                                                  font=("Segoe UI", 42, "bold"))
        self.sub_text = self.gauge.create_text(125, 154, text="AGUARDANDO LEITURA", fill=MUTED,
                                                font=("Segoe UI", 9, "bold"))
        self.status = tk.Label(self.hero, text="Procurando seu headset…", bg=CARD, fg=MUTED,
                               font=("Segoe UI", 11))
        self.status.pack(pady=(0, 5))
        self.updated = tk.Label(self.hero, text="", bg=CARD, fg=MUTED,
                                font=("Segoe UI", 9))
        self.updated.pack(pady=(0, 18))

        self.banner = tk.Frame(outer, bg=CARD_HI, padx=14, pady=12)
        self.banner_text = tk.Label(self.banner, bg=CARD_HI, wraplength=380,
                                    font=("Segoe UI", 10, "bold"))
        self.banner_text.pack(anchor="w")

        details = tk.Frame(outer, bg=BG)
        details.pack(fill="x", pady=(13, 12))
        self.connection_card = self._detail_card(details, "CONEXÃO", "Buscando dispositivo")
        self.connection_card.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.refresh_card = self._detail_card(details, "PRÓXIMA LEITURA", "Em até 20 segundos")
        self.refresh_card.pack(side="left", fill="x", expand=True, padx=(6, 0))

        runtime = tk.Frame(outer, bg=CARD, padx=15, pady=11)
        runtime.pack(fill="x", pady=(0, 12))
        runtime_left = tk.Frame(runtime, bg=CARD)
        runtime_left.pack(side="left", fill="x", expand=True)
        tk.Label(runtime_left, text="AUTONOMIA ESTIMADA", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.runtime_value = tk.Label(runtime_left, text="Aguardando nível da bateria",
                                      bg=CARD, fg=TEXT, font=("Segoe UI", 13, "bold"))
        self.runtime_value.pack(anchor="w", pady=(4, 0))
        tk.Label(runtime, text="≈", bg=CARD, fg=ACCENT,
                 font=("Segoe UI", 22, "bold")).pack(side="right", padx=(8, 2))
        self.runtime_note = tk.Label(outer, text="A autonomia nominal depende do modelo do fone.",
                                     bg=BG, fg="#697891", font=("Segoe UI", 8))
        self.runtime_note.pack(anchor="w", pady=(0, 3))

        controls = tk.Frame(outer, bg=BG)
        controls.pack(fill="x", pady=(3, 0))
        self.refresh_button = tk.Button(
            controls, text="↻   Consultar agora", command=self.refresh,
            bg=ACCENT, fg="#092019", activebackground="#8af2d2", activeforeground="#092019",
            relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 10, "bold"), pady=12,
        )
        self.refresh_button.pack(side="left", fill="x", expand=True, padx=(0, 7))
        self.auto_button = tk.Button(
            controls, text="Pausar automático", command=self.toggle_auto,
            bg=CARD_HI, fg=TEXT, activebackground="#263653", activeforeground=TEXT,
            relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 9), pady=12,
        )
        self.auto_button.pack(side="left", fill="x", expand=True, padx=(7, 0))

        footer = tk.Frame(outer, bg=BG)
        footer.pack(fill="x", pady=(14, 0))
        tk.Checkbutton(
            footer, text="Iniciar com o Windows", variable=self.startup,
            command=self.toggle_startup, bg=BG, fg=TEXT, selectcolor=CARD_HI,
            activebackground=BG, activeforeground=TEXT, highlightthickness=0,
            font=("Segoe UI", 9), cursor="hand2",
        ).pack(side="left")
        tk.Label(footer, text="Atualiza a cada 20 s", bg=BG, fg="#697891",
                 font=("Segoe UI", 8)).pack(side="right", padx=(4, 0))
        tk.Label(outer, text="Ao fechar, o monitor continua na área de notificação.",
                 bg=BG, fg="#697891", font=("Segoe UI", 8)).pack(anchor="w", pady=(7, 0))

    def _detail_card(self, parent, title, value):
        card = tk.Frame(parent, bg=CARD, padx=14, pady=12)
        tk.Label(card, text=title, bg=CARD, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        label = tk.Label(card, text=value, bg=CARD, fg=TEXT,
                         font=("Segoe UI", 10, "bold"))
        label.pack(anchor="w", pady=(5, 0))
        return card

    def _draw_gauge(self, value):
        c = self.gauge
        c.delete("ring")
        c.create_oval(26, 26, 224, 224, outline="#26334b", width=12, tags="ring")
        if value is not None:
            color = AMBER if value <= LOW_BATTERY_THRESHOLD else ACCENT
            c.create_arc(26, 26, 224, 224, start=90, extent=-max(1, min(value, 100)) * 3.6,
                         style="arc", outline=color, width=12, tags="ring")
            c.itemconfigure(self.value_text, text=f"{value:g}%")
            c.itemconfigure(self.sub_text, text="BATERIA ATUAL")
        else:
            c.itemconfigure(self.value_text, text="--%")
            c.itemconfigure(self.sub_text, text="AGUARDANDO LEITURA")

    def _format_runtime(self, level, device_name):
        if device_name != "Corsair HS80":
            return "Autonomia por modelo em breve"
        if level <= 0:
            return "Quase sem bateria"
        remaining_minutes = round(RATED_HOURS * 60 * level / 100)
        hours, minutes = divmod(remaining_minutes, 60)
        if hours and minutes:
            return f"Até {hours} h {minutes:02d} min"
        if hours:
            return f"Até {hours} h restantes"
        return f"Até {minutes} min restantes"

    def _animate_ring(self):
        # Tk redraws with each state change; keeping the gauge static is easier to read.
        self._draw_gauge(self.level)

    def _auto_tick(self):
        if self.closed:
            return
        if self.auto.get() and not self.busy:
            self.refresh()
        self.root.after(POLL_SECONDS * 1000, self._auto_tick)

    def refresh(self):
        if self.busy or self.closed:
            return
        self.busy = True
        self.refresh_button.configure(state="disabled", text="Consultando…")
        self.status.configure(text="Consultando bateria do headset…", fg=BLUE)
        threading.Thread(target=self._read_worker, daemon=True).start()

    def _read_worker(self):
        if not self.read_lock.acquire(blocking=False):
            self.results.put(("error", "Consulta já em andamento"))
            return
        try:
            items = find_devices()
            for item in items:
                try:
                    level = read_battery(item)
                except Exception:
                    level = None
                if level is not None:
                    name = "Corsair HS80"
                    connection = "USB direto" if item["product_id"] == HEADSET_PID else "Receptor sem fio"
                    self.results.put(("ok", level, name, connection))
                    return
            windows_batteries = read_windows_bluetooth_batteries()
            if windows_batteries:
                level, name = windows_batteries[0]
                self.results.put(("ok", level, name, "Bluetooth"))
                return
            ble_result = asyncio.run(read_ble_battery())
            if ble_result is not None:
                level, name = ble_result
                self.results.put(("ok", level, name, "Bluetooth LE"))
                return
            self.results.put(("unavailable" if items else "missing", None))
        except Exception as exc:
            self.results.put(("error", str(exc)))
        finally:
            self.read_lock.release()

    def _drain_results(self):
        if self.closed:
            return
        try:
            while True:
                self._handle_result(self.results.get_nowait())
        except queue.Empty:
            pass
        finally:
            if not self.closed:
                self.root.after(100, self._drain_results)

    def _dismiss_popup(self):
        if self.popup is not None:
            self.popup.destroy()
            self.popup = None

    def _show_popup(self, title, message, color):
        popup = tk.Toplevel(self.root, bg=CARD, padx=18, pady=14)
        self.popup = popup
        popup.title("Bateria dos fones")
        popup.protocol("WM_DELETE_WINDOW", self._dismiss_popup)
        popup.attributes("-topmost", True)
        popup.resizable(False, False)
        tk.Label(popup, text=title, bg=CARD, fg=color,
                 font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(popup, text=message, bg=CARD, fg=TEXT, wraplength=340,
                 justify="left", font=("Segoe UI", 10)).pack(anchor="w", pady=10)
        tk.Button(popup, text="Fechar", command=self._dismiss_popup,
                  relief="flat", bg=color, padx=16).pack(anchor="e")
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() - popup.winfo_reqwidth()) // 2
        y = (popup.winfo_screenheight() - popup.winfo_reqheight()) // 2
        popup.geometry(f"+{max(0, x)}+{max(0, y)}")
        popup.lift()

    def _update_alert(self, level, name):
        if level <= LOW_BATTERY_THRESHOLD:
            title = "Bateria baixa"
            message = f"{name} está com {level:g}% de bateria. Conecte o carregador."
            color = AMBER
        elif level >= 100:
            title = "Carga completa"
            message = f"{name} chegou a 100%. Pode desconectar o carregador."
            color = ACCENT
        else:
            self.last_alert = None
            self.banner.pack_forget()
            self._dismiss_popup()
            return

        self.banner_text.configure(text=message, fg=color)
        self.banner.pack(fill="x", pady=(0, 4), after=self.hero)
        if self.last_alert == (name, title):
            return
        self._dismiss_popup()
        try:
            self._show_popup(title, message, color)
            self.last_alert = (name, title)
        except tk.TclError:
            self._dismiss_popup()
        try:
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except RuntimeError:
            self.root.bell()
        if self.tray_icon is not None:
            try:
                self.tray_icon.notify(message, title)
            except Exception:
                pass

    def _handle_result(self, result):
        self.busy = False
        self.refresh_button.configure(state="normal", text="↻   Consultar agora")
        state = result[0]
        if state == "ok":
            _, level, device_name, connection = result
            self.level = level
            self.device_name = device_name
            self._draw_gauge(level)
            self._update_alert(level, device_name)
            self._update_tray()
            self.runtime_value.configure(text=self._format_runtime(level, device_name))
            status_name = device_name if len(device_name) <= 24 else device_name[:21] + "…"
            self.status.configure(text=f"Conectado: {status_name}", fg=ACCENT)
            self.updated.configure(text=f"Atualizado às {datetime.now():%H:%M:%S}")
            self.connection_card.winfo_children()[-1].configure(text=connection)
            self.refresh_card.winfo_children()[-1].configure(
                text="Monitoramento ativo" if self.auto.get() else "Automático pausado")
            self.live_dot.configure(text="●  AO VIVO", fg=ACCENT)
        elif state == "missing":
            self.banner.pack_forget()
            self._dismiss_popup()
            self.level = None
            self.device_name = None
            self._draw_gauge(None)
            self._update_tray()
            self.runtime_value.configure(text="Aguardando nível da bateria")
            self.status.configure(text="Nenhum fone compatível encontrado", fg=AMBER)
            self.connection_card.winfo_children()[-1].configure(text="Desconectado")
            self.live_dot.configure(text="●  OFFLINE", fg=AMBER)
        elif state == "unavailable":
            self._update_tray()
            self.runtime_value.configure(text="Sem estimativa")
            self.status.configure(text="Headset detectado, sem resposta de bateria", fg=AMBER)
            self.connection_card.winfo_children()[-1].configure(text="Sem resposta")
            self.live_dot.configure(text="●  AGUARDANDO", fg=AMBER)
        else:
            self.status.configure(text="Não foi possível consultar o headset", fg=AMBER)
            self.connection_card.winfo_children()[-1].configure(text="Erro de leitura")
            self.live_dot.configure(text="●  ATENÇÃO", fg=AMBER)

    def toggle_auto(self):
        self.auto.set(not self.auto.get())
        if self.auto.get():
            self.auto_button.configure(text="Pausar automático")
            self.refresh_card.winfo_children()[-1].configure(text="Monitoramento ativo")
            self.refresh()
        else:
            self.auto_button.configure(text="Retomar automático")
            self.refresh_card.winfo_children()[-1].configure(text="Automático pausado")

    def toggle_startup(self):
        try:
            set_startup(self.startup.get())
        except OSError as exc:
            self.startup.set(not self.startup.get())
            self.status.configure(text=f"Não foi possível alterar a inicialização: {exc}", fg=AMBER)

    def close(self):
        if self.tray_icon is not None:
            self.root.withdraw()
        else:
            self.exit_app()

    def exit_app(self):
        self.closed = True
        if self.tray_icon is not None:
            self.tray_icon.stop()
        self.root.destroy()


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--minimized", action="store_true", help="inicia oculto na área de notificação")
    args = parser.parse_args()
    root = tk.Tk()
    HeadphoneBatteryPanel(root, start_minimized=args.minimized)
    root.mainloop()


if __name__ == "__main__":
    main()
