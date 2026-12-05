"""Captura passiva de relatórios HID do dongle COUGAR OMNES ESSENTIAL."""

import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

import hid

VENDOR_ID = 0x223D
PRODUCT_ID = 0x8900
CAPTURE_SECONDS = 90


def main():
    devices = hid.enumerate(VENDOR_ID, PRODUCT_ID)
    if not devices:
        print("Dongle 223D:8900 não encontrado. Conecte-o e execute novamente.")
        input("Pressione Enter para sair...")
        return 1

    desktop = Path.home() / "Desktop"
    if not desktop.is_dir():
        desktop = Path(tempfile.gettempdir())
    log_path = desktop / "Captura_Cougar_HID.txt"
    log_lock = threading.Lock()
    log_path.write_text("", encoding="utf-8")

    def log(message):
        line = message.rstrip() + "\n"
        print(line, end="", flush=True)
        with log_lock, log_path.open("a", encoding="utf-8") as output:
            output.write(line)

    log("Diagnóstico passivo do dongle COUGAR OMNES ESSENTIAL (223D:8900)")
    log(f"Início: {datetime.now():%Y-%m-%d %H:%M:%S}")
    log("Nenhum comando será enviado ao dispositivo; apenas relatórios HID recebidos serão lidos.")
    log(f"Interfaces HID encontradas: {len(devices)}")
    for index, item in enumerate(devices):
        log(
            f"Interface {index + 1}: fabricante={item.get('manufacturer_string') or '?'}; "
            f"produto={item.get('product_string') or '?'}; "
            f"interface={item.get('interface_number')}; "
            f"coleção={item.get('usage_page', 0):04X}:{item.get('usage', 0):04X}"
        )

    log(f"Capturando por {CAPTURE_SECONDS} segundos. Durante a captura, deixe o fone ligado e conectado; pressione uma vez os botões de volume/microfone.")
    log("Aguarde o término e envie o arquivo Captura_Cougar_HID.txt.")
    end_time = time.monotonic() + CAPTURE_SECONDS
    reports_seen = set()
    report_lock = threading.Lock()

    def capture(index, item):
        device = hid.device()
        try:
            device.open_path(item["path"])
            device.set_nonblocking(True)
            while time.monotonic() < end_time:
                data = device.read(64)
                if data:
                    payload = bytes(data).hex(" ").upper()
                    with report_lock:
                        is_new = (index, payload) not in reports_seen
                        reports_seen.add((index, payload))
                    if is_new:
                        elapsed = CAPTURE_SECONDS - max(0, end_time - time.monotonic())
                        log(f"+{elapsed:05.1f}s interface {index + 1}: {payload}")
                else:
                    time.sleep(0.02)
        except Exception as exc:
            log(f"Interface {index + 1}: erro ao ler HID ({type(exc).__name__}: {exc})")
        finally:
            try:
                device.close()
            except Exception:
                pass

    threads = [threading.Thread(target=capture, args=(i, item), daemon=True)
               for i, item in enumerate(devices)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(CAPTURE_SECONDS + 2)

    log(f"Captura concluída. Relatórios distintos: {len(reports_seen)}")
    log(f"Arquivo salvo em: {log_path}")
    input("Pressione Enter para fechar...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
