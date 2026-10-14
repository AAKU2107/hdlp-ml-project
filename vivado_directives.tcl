# Auto-Generated Vivado HLS Script for stencil2d
open_project hdlp_stencil2d_prj
set_top stencil2d
open_solution "solution1"
set_part {xczu9eg-ffvb1156-2-e}
create_clock -period 3.33 -name default
set_directive_pipeline -II 1 "stencil2d/loop"
csynth_design
