# AirBeats wiring

![Wiring schematic](wiring_schematic.png)

Board: **Arduino Mega 2560**, connected to the PC over USB (115200 baud).
The pins match `Arduino/AirBeats_DAQ/AirBeats_DAQ.ino`.

## Analog sensors (voltage dividers)

Each sensor is wired the same way: **sensor between +5V and the analog pin, with a 10 kΩ resistor from that pin to GND.**

| Mega pin | Sensor | Plays (Für Elise notes) |
|---|---|---|
| A0 | Pressure (FSR) | loudness (note velocity) |
| A1 | Flex 1 | E5 |
| A2 | Flex 2 | D#5 |
| A3 | Flex 3 | B4 |
| A4 | Flex 4 | A4 |

```
+5V ──[ flex / FSR ]──┬── Ax
                      │
                    [10k]
                      │
                     GND
```

## IMU (MPU-6050 / GY-521, I2C address 0x68)

| MPU-6050 | Mega |
|---|---|
| VCC | 5V (the GY-521 board has its own 3.3 V regulator) |
| GND | GND |
| SDA | pin 20 (SDA) |
| SCL | pin 21 (SCL) |
| AD0 | GND or leave open (address 0x68) |
| INT | not connected |

On the Mega, I2C is on pins 20/21, **not** A4/A5, so A4 is free for Flex 4.

## Notes

- All +5V and GND symbols are the same net. Use one 5V rail and one GND rail on the breadboard.
- The 10 kΩ value is inferred from the saved calibration readings (~290 ADC straight, dropping when bent), which match a ~25 kΩ flex sensor on the 5V side. If you used a different resistor, the software still works: calibration (`c` in the app) handles any value and either wiring direction.
- Keep the glove still for the first second after power-up: the firmware calibrates the IMU then.
