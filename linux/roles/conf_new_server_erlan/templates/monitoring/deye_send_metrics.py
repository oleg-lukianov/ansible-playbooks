#!/usr/bin/env python3
import logging
import subprocess
import sys
import time
import os
from pathlib import Path
from datetime import datetime
from pysolarmanv5 import PySolarmanV5

# config_path = Path(__file__).resolve().parent / sys.argv[0][:-3].join(".conf")

config_file = sys.argv[0][:-3] + ".conf"
config_path = Path.joinpath(Path(__file__).resolve().parent, config_file)
config = {}

with config_path.open(encoding="utf-8") as file:
    for line_number, line in enumerate(file, start=1):
        line = line.strip()

        # Пропускаємо порожні рядки та коментарі
        if not line or line.startswith("#"):
            continue

        key, separator, value = line.partition("=")

        if not separator or not key.strip():
            raise ValueError(f"Некоректний рядок {line_number} у {config_file}")

        config[key.strip()] = value.strip()


LOGGER_IP = config["LOGGER_IP"]
LOGGER_SN = config["LOGGER_SN"]
ZABBIX_SERVER = config["ZABBIX_SERVER"]
ZABBIX_PORT = os.getenv("ZABBIX_PORT", "10051")
ZABBIX_HOST = config["ZABBIX_HOST"]
ZABBIX_SENDER = "/usr/bin/zabbix_sender"

REGISTERS = (59, 78, 79, 87, 120, 140, 149, 156, 157, 179, 183, 184, 316, 317, 318, 364)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("deye")


def main():
    logger = None
    try:
        logger = PySolarmanV5(
            LOGGER_IP,
            int(LOGGER_SN),
            port=8899,
            socket_timeout=10,
        )

        metrics = []
        for index, register in enumerate(REGISTERS):
            if index:
                time.sleep(0.3)

            values = logger.read_holding_registers(register, 1)
            if len(values) != 1:
                raise RuntimeError(
                    f"Register {register}: unexpected response {values!r}"
                )

            value = values[0]
            if not isinstance(value, int):
            # if not isinstance(value, int) or not 0 <= value >= 65535:
                raise ValueError(
                    f"Register {register}: invalid raw value {value!r}"
                )

            # log.info("Register %d = %d", register, value)
            metrics.append(f"- deye.reg[{register}] {value}\n")
            # print(f"- deye.reg[{register}] {value}")

        today = datetime.now()
        format_date = today.strftime("%d.%m.%Y %H:%M:%S")
        print(f"{format_date} - ZABBIX_HOST={ZABBIX_HOST} - ", end='', flush=True)

        result = subprocess.run(
            [
                ZABBIX_SENDER,
                "-z", ZABBIX_SERVER,
                "-p", str(ZABBIX_PORT),
                "-s", ZABBIX_HOST,
                "-i", "-",
            ],
            input="".join(metrics),
            text=True,
            capture_output=True,
            timeout=20,
            check=False,
        )

        if result.stdout.strip():
            log.info("%s", result.stdout.strip())
        if result.stderr.strip():
            log.warning("%s", result.stderr.strip())

        if result.returncode != 0:
            raise RuntimeError(
                f"zabbix_sender exit code: {result.returncode}"
            )

        return 0

    except Exception:
        log.exception("Reading or sending failed")
        return 1

    finally:
        if logger is not None:
            try:
                logger.disconnect()
            except Exception:
                log.warning("Disconnect failed", exc_info=True)


if __name__ == "__main__":
    sys.exit(main())
