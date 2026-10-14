# ==========================================
# Vivado 2019.1 Automated Pipelined Adder
# Target: Artix-7 XC7A35TFTG256-1L
# ==========================================

# Get directory containing this Tcl script
set base_dir [file dirname [file normalize [info script]]]

# Source files
set verilog_file [file join $base_dir "adder4.v"]
set xdc_file     [file join $base_dir "adder4.xdc"]

puts "========================================"
puts "Base directory:"
puts $base_dir
puts ""
puts "Verilog source:"
puts $verilog_file
puts ""
puts "XDC file:"
puts $xdc_file
puts "========================================"

# Create project
create_project -force adder4_project \
    [file join $base_dir "adder4_project"] \
    -part xc7a35tftg256-1L

# Add Verilog source
add_files $verilog_file

# Add constraints
add_files -fileset constrs_1 $xdc_file

# Set top module
set_property top adder4 [current_fileset]

# Update compile order
update_compile_order -fileset sources_1

puts "========================================"
puts "Starting synthesis..."
puts "========================================"

# Run synthesis
launch_runs synth_1 -jobs 4
wait_on_run synth_1

puts "========================================"
puts "Synthesis completed."
puts "Starting implementation..."
puts "========================================"

# Run implementation
launch_runs impl_1 -to_step write_bitstream -jobs 4
wait_on_run impl_1

puts "========================================"
puts "Implementation completed."
puts "Generating reports..."
puts "========================================"

# Open implemented design
open_run impl_1

# Utilization report
report_utilization \
    -file [file join $base_dir "utilization.rpt"]

# Timing report
report_timing_summary \
    -file [file join $base_dir "timing.rpt"]

# Power report
report_power \
    -file [file join $base_dir "power.rpt"]

puts "========================================"
puts "REPORTS GENERATED"
puts "========================================"

close_project
exit
