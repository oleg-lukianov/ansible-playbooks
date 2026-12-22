#!/usr/bin/env python3

import os
import sys
import subprocess
import tinytuya
import time
from pathlib import Path
from datetime import datetime

# version 1 - d8499595fa7e6e490cd63ff98c9558f4b5ed4a75

# -----------------------------
# Настройки Tuya
# -----------------------------

if len(sys.argv) < 2:
    print(f"Example run: {sys.argv[0]} \"DEVICE_ID\" \"DEVICE_IP\" \"LOCAL_KEY\" \"-send-metrics\" \"-debug\"")
    print(f"Example run: {sys.argv[0]} \"DEVICE_ID\" \"DEVICE_IP\" \"LOCAL_KEY\" \"-discovery\" \"-debug\"")
    sys.exit()

DEVICE_ID = sys.argv[1]
DEVICE_IP = sys.argv[2]
LOCAL_KEY = sys.argv[3]

# Для вашей розетки по логу нужен именно 3.5
TUYA_PROTOCOL_VERSION = 3.5

# -----------------------------
# Настройки Zabbix
# -----------------------------

config_path = Path(__file__).resolve().parent / "tuya.conf"
config = {}

with config_path.open(encoding="utf-8") as file:
    for line_number, line in enumerate(file, start=1):
        line = line.strip()

        # Пропускаємо порожні рядки та коментарі
        if not line or line.startswith("#"):
            continue

        key, separator, value = line.partition("=")

        if not separator or not key.strip():
            raise ValueError(f"Некоректний рядок {line_number} у test.conf")

        config[key.strip()] = value.strip()

ZABBIX_SERVER = config["ZABBIX_SERVER"]
ZABBIX_PORT = os.getenv("ZABBIX_PORT", "10051")

# Это имя host в Zabbix.
# Оно должно совпадать с именем host, куда добавлены trapper items.

def get_tuya_status():
    """
    Получает текущие данные устройства Tuya.
    """

    device = tinytuya.OutletDevice(
        dev_id=DEVICE_ID,
        address=DEVICE_IP,
        local_key=LOCAL_KEY,
    )

    device.set_version(TUYA_PROTOCOL_VERSION)
    device.set_socketTimeout(10)
    device.set_socketRetryLimit(1)

    result = device.status()

    if not result:
        raise RuntimeError(f"DEVICE_ID={DEVICE_ID}: Устройство вернуло пустой ответ")

    if "Error" in result:
        raise RuntimeError(f"DEVICE_ID={DEVICE_ID}: Ошибка TinyTuya: {result}")

    if "dps" not in result:
        raise RuntimeError(f"DEVICE_ID={DEVICE_ID}: В ответе отсутствует поле dps: {result}")

    return result["dps"]


def convert_value(value):
    """
    Преобразует значение Tuya в формат, который понимает Zabbix.

    Boolean превращается в 0 или 1.
    Числа остаются числами.
    Строки отправляются как строки.
    """

    if isinstance(value, bool):
        return int(value)

    if isinstance(value, (int, float)):
        return value

    if isinstance(value, str):
        # В Zabbix Numeric можно передавать числовую строку,
        # поэтому пытаемся преобразовать её в число.
        try:
            if "." in value:
                return float(value)

            return int(value)

        except ValueError:
            return value

    return str(value)


def build_metrics(dps):
    """
    Формирует словарь метрик для Zabbix.

    В результате будут:
    - исходные DPS: tuya.dps[1], tuya.dps[9] и т.д.;
    - понятные имена: tuya.switch, tuya.voltage, tuya.power и т.д.
    """

    metrics = {}

    # ------------------------------------
    # 1. Передаём все исходные DPS
    # ------------------------------------

    for dps_id, value in dps.items():
        # if ("-debug" == sys.argv[5]):
        #     print(f"tuya.raw[{dps_id}] = {value}")

        try:
            if value != "":
                if ("-debug" == sys.argv[5]):
                    print(f"tuya.raw[{dps_id}] = {value}")
                metrics[f"tuya.raw[{dps_id}]"] = convert_value(value)
        except:
            pass

    # ------------------------------------
    # 2. Понятные имена для известных DPS
    # ------------------------------------

    # if "1" in dps:
    #     # Состояние розетки: 0 = выключена, 1 = включена
    #     metrics["tuya.raw[switch_1]"] = int(bool(dps["1"]))

    # if "9" in dps:
    #     # Таймер обратного отсчёта
    #     metrics["tuya.raw[countdown_1]"] = convert_value(dps["9"])

    # if "18" in dps:
    #     # Ток.
    #     # Обычно Tuya возвращает значение в миллиамперах.
    #     current_ma = convert_value(dps["18"])
    #     metrics["tuya.raw[cur_current]"] = current_ma

    #     # if isinstance(current_ma, (int, float)):
    #     #     metrics["tuya.current_a"] = current_ma / 1000

    # if "19" in dps:
    #     # Мощность.
    #     # Обычно Tuya возвращает значение в десятых долях ватта.
    #     power_raw = convert_value(dps["19"])
    #     metrics["tuya.raw[cur_power]"] = power_raw

    #     # if isinstance(power_raw, (int, float)):
    #     #     metrics["tuya.power_w"] = power_raw / 10

    # if "20" in dps:
    #     # Напряжение.
    #     # Обычно Tuya возвращает значение в десятых долях вольта.
    #     voltage_raw = convert_value(dps["20"])
    #     metrics["tuya.raw[cur_voltage]"] = voltage_raw

    #     # if isinstance(voltage_raw, (int, float)):
    #     #     metrics["tuya.voltage_v"] = voltage_raw / 10

    # if "21" in dps:
    #     metrics["tuya.raw[light_mode]"] = convert_value(dps["21"])

    # if "22" in dps:
    #     metrics["tuya.raw[energy_raw]"] = convert_value(dps["22"])

    # if "23" in dps:
    #     metrics["tuya.raw[energy_23]"] = convert_value(dps["23"])

    # if "24" in dps:
    #     metrics["tuya.raw[energy_24]"] = convert_value(dps["24"])

    # if "25" in dps:
    #     metrics["tuya.raw[energy_25]"] = convert_value(dps["25"])

    # if "26" in dps:
    #     metrics["tuya.raw[energy_26]"] = convert_value(dps["26"])

    # if "38" in dps:
    #     # Например: memory
    #     # Строковые значения нельзя отправлять в Numeric item.
    #     # Их можно отправлять только в Text item.
    #     metrics["tuya.raw[power_on_state]"] = dps["38"]

    # if "39" in dps:
    #     metrics["tuya.raw[relay_status]"] = dps["39"]

    # if "40" in dps:
    #     metrics["tuya.raw[child_lock]"] = int(bool(dps["40"]))

    # # if "43" in dps:
    # #     metrics["tuya[extra]"] = dps["43"]

    # if "51" in dps:
    #     metrics["tuya.raw[dps_51]"] = int(bool(dps["51"]))

    return metrics


def send_to_zabbix(metrics):
    """
    Отправляет метрики через zabbix_sender.
    """
    today = datetime.now()
    format_date = today.strftime("%d.%m.%Y %H:%M:%S")
    print(f"{format_date} - DEVICE_ID={DEVICE_ID} - ", end='', flush=True)

    lines = []

    # if ("-debug" == sys.argv[5]):
    #         print(f"\n")

    for key, value in metrics.items():
        # Для trapper item типа Text возможны строки.
        # Для Numeric используйте только числовые значения.
        # if ("-debug" == sys.argv[5]):
        #     print(f"{key} {value}")
        lines.append(
            f"{DEVICE_ID} {key} {value}"
        )

    # if ("-debug" == sys.argv[5]):
    #     print(f"\n")

    payload = "\n".join(lines) + "\n"

    command = [
        "zabbix_sender",
        "-z", ZABBIX_SERVER,
        "-p", ZABBIX_PORT,
        "-i", "-",
    ]

    process = subprocess.run(
        command,
        input=payload,
        text=True,
        capture_output=True,
        check=False,
    )

    print(process.stdout, end='', flush=True)

    if process.stderr:
        print(process.stderr, file=sys.stderr, end='', flush=True)

    if process.returncode != 0:
        raise RuntimeError(
            f"zabbix_sender завершился с кодом {process.returncode}"
        )


def main():
    # print("Получение данных Tuya...")

    dps = get_tuya_status()

    if ("-discovery" == sys.argv[4]):
        for key, value in dps.items():
            print(f"tuya.raw[{key}] {value}")
        sys.exit()

    metrics = build_metrics(dps)

    # print("Отправка метрик в Zabbix...")
    send_to_zabbix(metrics)

    # print(f"Отправлено метрик: {len(metrics)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        sys.exit(1)
