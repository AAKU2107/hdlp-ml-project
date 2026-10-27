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
    reg       rst_n     = 1'b0;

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
    // 3. 16-bit Signed Square Wave Generator (+100 / -100)
    // -------------------------------------------------------------------------
    // Flips polarity every 64 samples (Period = 128 samples = 1.28 ms -> ~781.25 Hz)
    localparam signed [15:0] SQUARE_VAL_POS =  16'sd100;
    localparam signed [15:0] SQUARE_VAL_NEG = -16'sd100;

    reg [5:0] sample_phase_cnt = 6'd0;
    reg       wave_sign_state  = 1'b0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            sample_phase_cnt <= 6'd0;
            wave_sign_state  <= 1'b0;
        end else if (sample_strobe) begin
            if (sample_phase_cnt == 6'd63) begin
                sample_phase_cnt <= 6'd0;
                wave_sign_state  <= ~wave_sign_state;
            end else begin
                sample_phase_cnt <= sample_phase_cnt + 1'b1;
            end
        end
    end

    // -------------------------------------------------------------------------
    // 4. Probed Interconnect Wires (mark_debug removed for manual ILA)
    // -------------------------------------------------------------------------
    wire signed [15:0] square_wave;
    wire signed [15:0] filter_out;
    wire               filter_valid_out;
    wire               sample_valid;

    assign square_wave  = wave_sign_state ? SQUARE_VAL_POS : SQUARE_VAL_NEG;
    assign sample_valid = sample_strobe;

    // -------------------------------------------------------------------------
    // 5. Device Under Test (DUT): FIR LPF 16-Tap 16-Bit signed
    // -------------------------------------------------------------------------
    FIR_LPF_16T_16B_U2 dut_fir_lpf (
        .clk       (clk),
        .rst_n     (rst_n),
        .valid_in  (sample_valid),
        .data_in   (square_wave),
        .valid_out (filter_valid_out),
        .data_out  (filter_out)
    );

    // -------------------------------------------------------------------------
    // 6. Manual ILA IP Instantiation (Bypasses BASIC License Restriction)
    // -------------------------------------------------------------------------
    ila_0 manual_logic_analyzer (
        .clk(clk),             // Powered by the physical 50MHz EDGE clock
        .probe0(square_wave),  // 16-bit unfiltered square wave
        .probe1(filter_out)    // 16-bit filtered sine wave
    );

endmodule