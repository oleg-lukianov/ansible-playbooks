#!/usr/bin/env python3

import sys
import time
from pathlib import Path
from pysolarmanv5 import PySolarmanV5

config_path = Path(__file__).resolve().parent / "deye_send_metrics.conf"
config = {}

with config_path.open(encoding="utf-8") as file:
    for line_number, line in enumerate(file, start=1):
        line = line.strip()

        # Пропускаємо порожні рядки та коментарі
        if not line or line.startswith("#"):
            continue

        key, separator, value = line.partition("=")

        if not separator or not key.strip():
            raise ValueError(f"Некоректний рядок {line_number} у deye_send_metrics.conf")

        config[key.strip()] = value.strip()


# --- НАСТРОЙКИ ПОДКЛЮЧЕНИЯ ---
LOGGER_IP = config["LOGGER_IP"]
LOGGER_SN = int(config["LOGGER_SN"])
SLAVE_ID = 1                     # Modbus ID инвертора (по умолчанию 1)

# Регистр Grid Charge Current для однофазных Deye (SG01LP1 / SG06LP1)
REG_GRID_CHARGE_CURRENT = 230

def set_grid_charge_current(target_amps: int):
    # Проверка безопасного диапазона (0 - 185 А)
    if not (0 <= target_amps <= 185):
        raise ValueError("Ток должен быть в пределах от 0 до 185 А")

    modbus = None
    try:
        # Подключение к логгеру (стандартный порт 8899)
        modbus = PySolarmanV5(
            address=LOGGER_IP,
            serial=LOGGER_SN,
            port=8899,
            mb_slave_id=SLAVE_ID,
            verbose=False
        )

        # Читаем текущее значение
        current_val = modbus.read_holding_registers(register_addr=REG_GRID_CHARGE_CURRENT, quantity=1)[0]
        print(f"Текущий Grid Charge Current: {current_val} А")

        # Записываем новое значение (Deye требует функцию FC16 - write_multiple_holding_registers)
        modbus.write_multiple_holding_registers(
            register_addr=REG_GRID_CHARGE_CURRENT,
            values=[int(target_amps)]
        )
        print(f"Отправлена команда установить: {target_amps} А")

        # Небольшая пауза и проверка записи
        time.sleep(1)
        new_val = modbus.read_holding_registers(register_addr=REG_GRID_CHARGE_CURRENT, quantity=1)[0]
        print(f"Подтверждённое значение в инверторе: {new_val} А")

    except Exception as e:
        print(f"Ошибка обмена с инвертором: {e}")
    finally:
        if modbus:
            modbus.disconnect()

if __name__ == "__main__":
    # Пример: установить ток заряда от сети 30 А
    set_grid_charge_current(int(sys.argv[1]))
