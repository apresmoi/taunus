# Optional road logger

Try the wideband with a passenger first. Build the logger if you want repeatable cruise and roll-on data for jet comparisons. Keep it removable. It records signals and leaves all engine controls independent.

## Parts and budget

| Part | Purpose | Approximate ARS |
| --- | --- | ---: |
| ESP32 DevKit | Time stamps and rpm pulse count. [Unoelectro ESP32](https://www.unoelectro.com.ar/productos/nodemcu-esp32-wroom-wifi-iot-bluetooth-domotica-unoelectro/) | 12,400 |
| ADS1115 | Four analog inputs. [Deirolab ADS1115](https://deirolab.com/producto/4543) | 6,000 |
| Normally aspirated MAP sensor, tee and vacuum hose | Measures absolute manifold pressure. Source a sensor with its connector, pinout and calibration curve. A Corsa-type sensor is one local option if its exact curve is available. [Macro Argentina MAP](https://tienda.macroargentina.com.ar/products/i-57197-sensor-map-fiat-chevrolet) | 45,000–75,000 allowance |
| Coolant sender or contact probe | A separate automotive coolant sender and adapter measure coolant directly. A clamped contact probe measures the housing as a first-pass comparison. | 10,000–25,000 allowance |
| Protected rpm pickup | Conditioned ignition tach output if documented, or an isolated inductive pickup around one plug lead. | 10,000–25,000 allowance |
| microSD and breakout with 3.3 V logic, enclosure, mount, fused automotive power and input protection | Captures a complete run and protects the car and board. | 35,000–80,000 allowance |

Budget **ARS 120,000–225,000** beyond the wideband, installation and any fabrication. Allowance items are planning estimates. Count the tools and parts already on hand before buying.

## Connections

- **Power.** Use a keyed source with an inline fuse near the take-off and a protected automotive 12-to-5 V supply. Specify protection for reversed polarity, cranking dips and charging spikes, including load dump. A plain hobby buck module by itself is inadequate. Power a first bench test from USB and begin car testing with isolated power. Avoid a laptop connection while tracing grounds.
- **Lambda.** Read the wideband controller’s documented analog output and signal earth. For a verified 0–5 V output, a buffered or appropriately loaded 10 kΩ over 15 kΩ divider scales 5 V to 3.0 V before the 3.3 V ADC. Add input current limiting, an RC filter and rated clamps. Check display versus logged values at two points and record controller fault and warm-up states. Apply the curve for the exact controller and configuration. Connect sensor and heater only to their own controller. Large heater return currents can offset an analog reading through shared wiring.
- **Vacuum.** Tee the short MAP hose into a confirmed manifold port, away from the brake servo’s essential supply. Use the sensor’s regulated feed, pinout and transfer curve. Scale and protect its output as above. Capture local barometric pressure as key-on engine-off MAP. Vacuum in inHg is approximately `(baro_kPa - MAP_kPa) / 3.386`. Check it against the mechanical gauge at idle. A loose tee adds an intake leak.
- **RPM.** Use a protected digital input from a documented tach signal, or an isolated inductive pickup with a proper pulse conditioner. One plug lead on this distributor should give one pulse per two crank turns, so rpm is pulse frequency × 120. A clean per-spark signal shared by all four cylinders would use × 30. Compare with the timing light at idle and raised rpm. Coil negative can produce spikes high enough to destroy the board or interfere with ignition. Use a purpose-built automotive interface if that terminal is the only signal available.
- **Coolant.** For a separate NTC sender, use its resistance curve and a known pull-up. Calibrate the reading against a thermometer before fitting. A probe clamped to the thermostat housing is easier to try and tracks surface temperature. Leave the factory gauge and sender circuit electrically independent. Shared-sender current can change both readings and a badly sealed adapter can lose coolant.
- **Battery.** Sense through a separate fused and transient-protected divider with a known ratio, for example 100 kΩ over 15 kΩ ahead of a suitable buffer and clamps. An ideal divider gives about 2.09 V at 16 V. Calibrate it against a multimeter at the battery posts. A divider alone does not protect an ADC from vehicle transients. Analog pins on the ESP32 and a 3.3 V ADS1115 need inputs inside their supply rails even when a board is still turning on or off.
- **Installation.** Use a secured enclosure in the cabin, a grommet and strain relief, with the wiring away from pedals, heat, belts and ignition leads. Keep fuel lines and loose test gear out of the cabin. Check for any effect on idle, dash reading, radio and ignition before road use.

## Data

Log about 10 samples per second with `elapsed_ms,rpm,lambda,map_kpa,baro_kpa,coolant_c,battery_v,status,marker`. Use an explicit status for warm-up, invalid data and input saturation. Include whether coolant temperature came from the housing or directly from coolant. Note fuel, gear, jet set, calibration, weather and any known sensor delay. Buffer writes and flush regularly so an interrupted trip can still be read.

The website can show a scatter plot or grid of rpm versus manifold vacuum coloured by median lambda. Use stable, warmed-up samples for steady-state cells and report their sample count. View tip-in and overrun on a separate time trace. Allow for exhaust transit and sensor delay before aligning a throttle event with lambda. Use passenger markers and repeat runs to help tell steady cruise from a quick pedal move. RPM and vacuum suggest the likely circuit, and overlapping circuits can produce the same reading. Mark those cases for a repeat test at the same rpm and different load.
