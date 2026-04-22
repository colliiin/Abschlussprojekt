### OBD DBC files ###

These OBD DBC files contain most of the standardized OBD PIDs from Mode 01.

The DBC files do not contain 'proprietary PIDs', though you can freely expand the DBC as you see fit.

-----------------------------------------------------------------------
### HOW TO USE ### 

Depending on your software tool, you should use either the regular or isotp version:

- regular-version: The DBC file in this folder can be used for single frame decoding in e.g. the asammdf GUI
- isotp-version: The DBC files in this folder are designed for use with our MF4 decoders (and thus e.g. for cloud automation)

-----------------------------------------------------------------------
### RELEVANT LINKS ### 

- CANedge series: https://www.csselectronics.com/
- OBD2 intro: https://www.csselectronics.com/pages/obd2-explained-simple-intro
- UDS intro: https://www.csselectronics.com/pages/uds-protocol-tutorial-unified-diagnostic-services
- Contact us: https://www.csselectronics.com/pages/contact-us

-----------------------------------------------------------------------
### CHANGE LOG ###

2025.12.22 v4.1
- Combined DBC file variants (11-bit OBD2, 29-bit ODB2, 29-bit WWH-OBD) into a single DBC (one for use in asammdf, one for use with MF4 decoders)

2024.10.01 v4.0
- Updated all OBD DBC files to match expected structure for MF4 decoders with ISO TP support (shifting bit start by 8 for all signals)
- Added VIN, DTCs and more

2023.10.23 v2.1
- Updated signal names
- Added WWH-OBD version of DBC
- Added meta data to hide irrelevant fields (relevant when using the CANedge MF4 decoders)

2020.03.27 v1.3
- changed the structure of the OBD2 DBC back to only support PIDs from CAN ID 7E8 to keep things simple as 7E8 typically contains the relevant data.
  If use cases require the other CAN IDs, please contact us.

2020.02.24 v1.2
- added CAN IDs 7E9-7EF as per the OBD2 standard

2020.10.22 v1.4
- fixed PID 5C to use degC as unit

2021.10.12 v1.4 Extended
- added separate OBD2 DBC for extended identifiers