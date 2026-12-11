#!/usr/bin/env python3
import sys
import tinytuya

if len(sys.argv) < 2:
    print(f"Example run: {sys.argv[0]} \"DEVICE_ID\" \"DEVICE_IP\" \"LOCAL_KEY\" \"on\"")
    print(f"Example run: {sys.argv[0]} \"DEVICE_ID\" \"DEVICE_IP\" \"LOCAL_KEY\" \"off\"")
    print(f"Example run: {sys.argv[0]} \"DEVICE_ID\" \"DEVICE_IP\" \"LOCAL_KEY\" \"status\"")
    sys.exit()

DEVICE_ID = sys.argv[1]
DEVICE_IP = sys.argv[2]
LOCAL_KEY = sys.argv[3]

device = tinytuya.OutletDevice(
    dev_id=DEVICE_ID,
    address=DEVICE_IP,
    local_key=LOCAL_KEY,
)

# КРИТИЧЕСКИ ВАЖНО: устанавливаем версию 3.5
device.set_version(3.5)


def main():
    if len(sys.argv) != 5 or sys.argv[4] not in ("on", "off", "status"):
        print(f"Использование: {sys.argv[0]} on|off|status")
        sys.exit(2)

    command = sys.argv[4]

    if command == "on":
        result = device.set_status(True, switch=1)
        print("Включение розетки:", result)
    elif command == "off":
        result = device.set_status(False, switch=1)
        print("Выключение розетки:", result)
    else:
        result = device.status()
        print("Текущий статус:")
        print(result)


if __name__ == "__main__":
    main()
