# Real-World Case Studies ("Break & Fix")

Each case study below comes from a real ARM64 mainline Linux bring-up debugging session (strictly sanitized for open educational use). Reading how real bugs misled engineers—and which exact physical counter or log exposed the truth—builds strong debugging instincts.

## Case Study Index

| ID | Case Study | Core Systems Principle | Paired Lab |
| :--- | :--- | :--- | :--- |
| **CS-01** | [The Touchscreen That Fired Taps Without Moving](./cs-01-frozen-touch-coordinates.md) | Isolating IRQ/I2C health vs. register protocol bits (`BIT(27)`) | [Lab 03](../labs/lab-03-i2c-and-driver-bug-hunt/README.md) |
| **CS-02** | [The Silent Sleep Freeze Caught with `ramoops`](./cs-02-s2idle-null-pointer-crash.md) | Capturing headless panics via persistent RAM (`pstore`) & missing `clientdata` | [Lab 03](../labs/lab-03-i2c-and-driver-bug-hunt/README.md) |
| **CS-03** | [The `+1` Return Value That Caused `VFE sof timeout`](./cs-03-vfe-sof-timeout-plus-one-leak.md) | Pipeline bisection (`CSID TPG`) + `dyndbg` + C return-code contracts | [Lab 04](../labs/lab-04-raw10-and-camera-pipeline/README.md) |
| **CS-04** | [When Discharging Your Battery Looks Like an I/O Error](./cs-04-negative-current-as-errno.md) | Separating signed physical data from negative `-errno` return codes | [Lab 03](../labs/lab-03-i2c-and-driver-bug-hunt/README.md) |
| **CS-05** | [The Aftermarket Screen That Spoofed an OLED ID](./cs-05-aftermarket-tft-spoofing-amoled.md) | Verifying physical hardware identity before blaming driver code | [Lab 02](../labs/lab-02-memory-map-and-dsi-validator/README.md) |
