// =============================================================================
// Top-Level Silicon Validation Wrapper for FIR Low-Pass Filter
// Target Board  : EDGE Artix-7 FPGA Development Board
// Target Device : Xilinx Artix-7 XC7A35T-1FTG256C
// Clock Source  : 50 MHz Primary Onboard Crystal Oscillator
// Toolchain     : Vivado 2020.1+ (Synthesizable RTL with manual ILA)
// =============================================================================

`timescale 1ns / 1ps

module top_hardware_validation (
    input wire clk  // 50 MHz primary onboard crystal oscillator
);

    // -------------------------------------------------------------------------
    // 1. Internal Power-On Reset Generator (Active-Low)
    // -------------------------------------------------------------------------
    reg [7:0] por_shift = 8'd0;
    reg        rst_n      = 1'b0;

    always @(posedge clk) begin
        if (por_shift < 8'd64) begin
            por_shift <= por_shift + 1'b1;
            rst_n     <= 1'b0;
        end else begin
            rst_n     <= 1'b1;
        end
    end

    // -------------------------------------------------------------------------
    // 2. Synchronous DSP Sample Rate Prescaler (50 MHz -> 100 kHz)
    // -------------------------------------------------------------------------
    // Prescaler factor: 50,000,000 Hz / 500 = 100,000 Samples/sec (100 kSPS)
    localparam [15:0] CLK_PRESCALER_DIV = 16'd500;
    
    reg [15:0] prescaler_cnt = 16'd0;
    reg        sample_strobe = 1'b0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            prescaler_cnt <= 16'd0;
            sample_strobe <= 1'b0;
        end else begin
            if (prescaler_cnt >= (CLK_PRESCALER_DIV - 1'b1)) begin
                prescaler_cnt <= 16'd0;
                sample_strobe <= 1'b1; // 1-clock-cycle enable pulse
            end else begin
                prescaler_cnt <= prescaler_cnt + 1'b1;
                sample_strobe <= 1'b0;
            end
        end
    end

    // -------------------------------------------------------------------------
    // 3. 12-bit Noisy ADC Signal Generator
    // -------------------------------------------------------------------------
    wire [11:0] noisy_adc_data;

    // Advanced at the 100 kSPS sample strobe rate
    noisy_adc_generator u_noisy_adc (
        .clk        (sample_strobe),
        .noisy_data (noisy_adc_data)
    );

    // -------------------------------------------------------------------------
    // 4. Probed Interconnect Wires
    // -------------------------------------------------------------------------
    wire [11:0] noisy_data;
    wire signed [15:0] filter_input;
    wire signed [15:0] filter_out;
    wire               filter_valid_out;
    wire               sample_valid;

    assign noisy_data   = noisy_adc_data;
    // Format 12-bit unipolar ADC data into 16-bit signed input (zero-extended)
    assign filter_input = {4'b0000, noisy_data};
    assign sample_valid = sample_strobe;

    // -------------------------------------------------------------------------
    // 5. Device Under Test (DUT): FIR LPF 8-Tap 16-Bit signed (TIMING FIX)
    // -------------------------------------------------------------------------
    FIR_LPF_8T_16B_U1 dut_fir_lpf (
        .clk       (clk),
        .rst_n     (rst_n),
        .valid_in  (sample_valid),
        .data_in   (filter_input),
        .valid_out (filter_valid_out),
        .data_out  (filter_out)
    );

    // -------------------------------------------------------------------------
    // 6. Manual ILA IP Instantiation (Probing 12-bit noisy ADC data & filtered output)
    // -------------------------------------------------------------------------
    ila_0 manual_logic_analyzer (
        .clk    (clk),            // Powered by the physical 50MHz EDGE clock
        .probe0 (noisy_data),     // 12-bit noisy unipolar ADC input data
        .probe1 (filter_out)      // 16-bit filtered output
    );

endmodule