## =============================================================================
## Vivado Physical Constraints & Clock Definition (pins.xdc)
## Target Board  : EDGE Artix-7 FPGA Development Board
## Target Device : Xilinx Artix-7 XC7A35T-1FTG256C
## Clock Source  : 50 MHz Dedicated Oscillator
## =============================================================================

## -----------------------------------------------------------------------------
## 1. Primary Clock Definition (50 MHz, 50% Duty Cycle, 20.000 ns Period)
## -----------------------------------------------------------------------------
create_clock -period 20.000 -name sys_clk_pin -waveform {0.000 10.000} [get_ports clk]

## -----------------------------------------------------------------------------
## 2. Board Profile: EDGE Artix-7 (XC7A35T-1FTG256C)
## -----------------------------------------------------------------------------
set_property PACKAGE_PIN N11 [get_ports clk]
set_property IOSTANDARD LVCMOS33 [get_ports clk]

## -----------------------------------------------------------------------------
## 3. FPGA Configuration & Bitstream Voltage Guard Rules
## -----------------------------------------------------------------------------
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]