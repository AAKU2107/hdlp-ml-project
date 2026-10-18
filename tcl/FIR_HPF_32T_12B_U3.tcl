# ==============================================================================
# Auto-Generated Vivado Batch TCL Script for FIR_HPF_32T_12B_U3
# Flow: Synthesis -> Implementation -> Bitstream -> Report Generation
# ==============================================================================

set base_dir [pwd]
create_project -force FIR_HPF_32T_12B_U3_project [file join $base_dir "projects" "FIR_HPF_32T_12B_U3_project"] -part xc7vx690tffg1761-2
add_files [list [file join $base_dir "output_verilog" "FIR_HPF_32T_12B_U3.v"]]
add_files -fileset constrs_1 [list [file join $base_dir "xdc" "FIR_HPF_32T_12B_U3.xdc"]]
set_property top FIR_HPF_32T_12B_U3 [current_fileset]
update_compile_order -fileset sources_1

# Pre-bitstream DRC hook to allow unconstrained benchmark I/O pinouts
set_property STEPS.WRITE_BITSTREAM.TCL.PRE [file join $base_dir "tcl" "drc_pre_bitstream.tcl"] [get_runs impl_1]

# Synthesis Stage
launch_runs synth_1 -jobs 4
wait_on_run synth_1

# Implementation & Bitstream Stage
launch_runs impl_1 -to_step write_bitstream -jobs 4
wait_on_run impl_1

# Reporting Stage
open_run impl_1
report_utilization -file [file join $base_dir "reports" "FIR_HPF_32T_12B_U3_utilization.rpt"]
report_timing_summary -file [file join $base_dir "reports" "FIR_HPF_32T_12B_U3_timing.rpt"]
report_power -file [file join $base_dir "reports" "FIR_HPF_32T_12B_U3_power.rpt"]

close_project
exit
