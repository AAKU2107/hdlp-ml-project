// =============================================================================
// Auto-Generated Synthesizable FIR Filter Module
// Design Name   : FIR_HPF_24T_12B_U1
// Filter Type   : HPF
// Taps          : 24
// Bit Width     : 12-bit signed
// Unroll Factor : 1
// Target Clock  : 10.0 ns (100 MHz)
// =============================================================================

`timescale 1ns / 1ps

module FIR_HPF_24T_12B_U1 (
    input  wire                      clk,
    input  wire                      rst_n,
    input  wire                      valid_in,
    input  wire signed [11:0]  data_in,
    output reg                       valid_out,
    output reg  signed [11:0]  data_out
);

    // Filter Coefficients (Dynamically Calculated)
    localparam signed [11:0] COEFF_0 = 12'sd453;
    localparam signed [11:0] COEFF_1 = -12'sd414;
    localparam signed [11:0] COEFF_2 = 12'sd374;
    localparam signed [11:0] COEFF_3 = -12'sd335;
    localparam signed [11:0] COEFF_4 = 12'sd295;
    localparam signed [11:0] COEFF_5 = -12'sd256;
    localparam signed [11:0] COEFF_6 = 12'sd217;
    localparam signed [11:0] COEFF_7 = -12'sd177;
    localparam signed [11:0] COEFF_8 = 12'sd138;
    localparam signed [11:0] COEFF_9 = -12'sd98;
    localparam signed [11:0] COEFF_10 = 12'sd59;
    localparam signed [11:0] COEFF_11 = -12'sd20;
    localparam signed [11:0] COEFF_12 = 12'sd20;
    localparam signed [11:0] COEFF_13 = -12'sd59;
    localparam signed [11:0] COEFF_14 = 12'sd98;
    localparam signed [11:0] COEFF_15 = -12'sd138;
    localparam signed [11:0] COEFF_16 = 12'sd177;
    localparam signed [11:0] COEFF_17 = -12'sd217;
    localparam signed [11:0] COEFF_18 = 12'sd256;
    localparam signed [11:0] COEFF_19 = -12'sd295;
    localparam signed [11:0] COEFF_20 = 12'sd335;
    localparam signed [11:0] COEFF_21 = -12'sd374;
    localparam signed [11:0] COEFF_22 = 12'sd414;
    localparam signed [11:0] COEFF_23 = -12'sd453;

    // Shift Register Pipeline for Delay Line
    reg signed [11:0] shift_reg [0:23];
    integer i;

    // Shift Register Management
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            for (i = 0; i < 24; i = i + 1) begin
                shift_reg[i] <= 12'd0;
            end
        end else if (valid_in) begin
            shift_reg[0] <= data_in;
            for (i = 1; i < 24; i = i + 1) begin
                shift_reg[i] <= shift_reg[i-1];
            end
        end
    end

    // Parallel Multiplier and Accumulator Array
    // Unroll Factor: 1 (Parallel Processing Engines)
    reg signed [28:0] acc_comb;
    reg valid_d1;

    always @(*) begin
        acc_comb = 29'd0;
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
        acc_comb = acc_comb + (shift_reg[16] * COEFF_16);
        acc_comb = acc_comb + (shift_reg[17] * COEFF_17);
        acc_comb = acc_comb + (shift_reg[18] * COEFF_18);
        acc_comb = acc_comb + (shift_reg[19] * COEFF_19);
        acc_comb = acc_comb + (shift_reg[20] * COEFF_20);
        acc_comb = acc_comb + (shift_reg[21] * COEFF_21);
        acc_comb = acc_comb + (shift_reg[22] * COEFF_22);
        acc_comb = acc_comb + (shift_reg[23] * COEFF_23);
    end

    // Output Pipeline Stage
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            data_out  <= 12'd0;
            valid_out <= 1'b0;
            valid_d1  <= 1'b0;
        end else begin
            valid_d1  <= valid_in;
            valid_out <= valid_d1;
            if (valid_d1) begin
                // Saturate / Scale Accumulator to Output Bit Width
                data_out <= acc_comb[27 : 16];
            end
        end
    end

endmodule
