This folder contains DBC files that can be used with the CANedge MF4 decoders to extract DTC information via the OBD2 or WWH-OBD protocols.

- The use of multiple DBCs enables you to extract several 'repeated' DTCs (possibly transported via ISO TP)
- The DTCs will be split into separate folders by default through the naming used in the DTCs
- You can 'join' the DTCs into a single Parquet file (incl. the SA) by using the Grafana-Athena advanced 'custom signal' code
- See also our OBD2 or WWH-OBD Grafana-Athena dashboard playground for examples of using this in practice
- The actual DTC in OBD2 and WWH-OBD (format 4) can be mapped to a fault code via below:

https://www.csselectronics.com/pages/obd-trouble-code-dtc-lookup-converter-tool

See also our intro to OBD2 and UDS for details.