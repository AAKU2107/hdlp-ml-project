// =============================================================================
// Auto-Generated Synthesizable FIR Filter Module
// Design Name   : FIR_LPF_16T_16B_U1
// Filter Type   : LPF
// Taps          : 16
// Bit Width     : 16-bit signed
// Unroll Factor : 1
// Target Clock  : 10.0 ns (100 MHz)
// =============================================================================

`timescale 1ns / 1ps

module FIR_LPF_16T_16B_U1 (
    input  wire                      clk,
    input  wire                      rst_n,
    input  wire                      valid_in,
    input  wire signed [15:0]  data_in,
    output reg                       valid_out,
    output reg  signed [15:0]  data_out
);

    // Filter Coefficients (Dynamically Calculated)
    localparam signed [15:0] COEFF_0 = 16'sd2731;
    localparam signed [15:0] COEFF_1 = 16'sd4551;
    localparam signed [15:0] COEFF_2 = 16'sd6372;
    localparam signed [15:0] COEFF_3 = 16'sd8192;
    localparam signed [15:0] COEFF_4 = 16'sd10012;
    localparam signed [15:0] COEFF_5 = 16'sd11833;
    localparam signed [15:0] COEFF_6 = 16'sd13653;
    localparam signed [15:0] COEFF_7 = 16'sd15474;
    localparam signed [15:0] COEFF_8 = 16'sd15474;
    localparam signed [15:0] COEFF_9 = 16'sd13653;
    localparam signed [15:0] COEFF_10 = 16'sd11833;
    localparam signed [15:0] COEFF_11 = 16'sd10012;
    localparam signed [15:0] COEFF_12 = 16'sd8192;
    localparam signed [15:0] COEFF_13 = 16'sd6372;
    localparam signed [15:0] COEFF_14 = 16'sd4551;
    localparam signed [15:0] COEFF_15 = 16'sd2731;

    // Shift Register Pipeline for Delay Line
    reg signed [15:0] shift_reg [0:15];
    integer i;

    // Shift Register Management
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            for (i = 0; i < 16; i = i + 1) begin
                shift_reg[i] <= 16'd0;
            end
        end else if (valid_in) begin
            shift_reg[0] <= data_in;
            for (i = 1; i < 16; i = i + 1) begin
                shift_reg[i] <= shift_reg[i-1];
            end
        end
    end

    // Parallel Multiplier and Accumulator Array
    // Unroll Factor: 1 (Parallel Processing Engines)
    reg signed [35:0] acc_comb;
    reg valid_d1;

    always @(*) begin
        acc_comb = 36'd0;
        acc_comb = acc_comb + (shift_reg[0] * COEFF_0);
        acc_comb = acc_comb + (shift_reg[1] * COEFF_1);
        acc_comb = acc_comb + (shift_reg[2] * COEFF_2);
        acc_comb = acc_comb + (shift_reg[3] * COEFF_3);
        acc_comb = acc_comb + (shift_reg[4] * COEFF_4);
        acc_comb = acc_comb + (shift_reg[5] * COEFF_5);
        acc_comb = acc_comb + (shift_reg[6] * COEFF_6);
        acc_comb = acc_comb + (shift_reg[7] * COEFF_7);
        acc_comb = acc_comb + (shift_reg[8] * COEFF_8);
        acc_comb = acc_comb + (shift_reg[9] * COEFF_9);
        acc_comb = acc_comb + (shift_reg[10] * COEFF_10);
        acc_comb = acc_comb + (shift_reg[11] * COEFF_11);
        acc_comb = acc_comb + (shift_reg[12] * COEFF_12);
        acc_comb = acc_comb + (shift_reg[13] * COEFF_13);
        acc_comb = acc_comb + (shift_reg[14] * COEFF_14);
        acc_comb = acc_comb + (shift_reg[15] * COEFF_15);
    end

    // Output Pipeline Stage
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            data_out  <= 16'd0;
            valid_out <= 1'b0;
            valid_d1  <= 1'b0;
        end else begin
            valid_d1  <= valid_in;
            valid_out <= valid_d1;
            if (valid_d1) begin
                // Saturate / Scale Accumulator to Output Bit Width
                data_out <= acc_comb[34 : 19];
            end
        end
    end

endmodule
