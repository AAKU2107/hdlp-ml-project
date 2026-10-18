// =============================================================================
// Auto-Generated Synthesizable FIR Filter Module
// Design Name   : FIR_HPF_32T_8B_U1
// Filter Type   : HPF
// Taps          : 32
// Bit Width     : 8-bit signed
// Unroll Factor : 1
// Target Clock  : 10.0 ns (100 MHz)
// =============================================================================

`timescale 1ns / 1ps

module FIR_HPF_32T_8B_U1 (
    input  wire                      clk,
    input  wire                      rst_n,
    input  wire                      valid_in,
    input  wire signed [7:0]  data_in,
    output reg                       valid_out,
    output reg  signed [7:0]  data_out
);

    // Filter Coefficients (Dynamically Calculated)
    localparam signed [7:0] COEFF_0 = 8'sd29;
    localparam signed [7:0] COEFF_1 = -8'sd27;
    localparam signed [7:0] COEFF_2 = 8'sd25;
    localparam signed [7:0] COEFF_3 = -8'sd24;
    localparam signed [7:0] COEFF_4 = 8'sd22;
    localparam signed [7:0] COEFF_5 = -8'sd20;
    localparam signed [7:0] COEFF_6 = 8'sd18;
    localparam signed [7:0] COEFF_7 = -8'sd16;
    localparam signed [7:0] COEFF_8 = 8'sd14;
    localparam signed [7:0] COEFF_9 = -8'sd12;
    localparam signed [7:0] COEFF_10 = 8'sd10;
    localparam signed [7:0] COEFF_11 = -8'sd8;
    localparam signed [7:0] COEFF_12 = 8'sd7;
    localparam signed [7:0] COEFF_13 = -8'sd5;
    localparam signed [7:0] COEFF_14 = 8'sd3;
    localparam signed [7:0] COEFF_15 = -8'sd1;
    localparam signed [7:0] COEFF_16 = 8'sd1;
    localparam signed [7:0] COEFF_17 = -8'sd3;
    localparam signed [7:0] COEFF_18 = 8'sd5;
    localparam signed [7:0] COEFF_19 = -8'sd7;
    localparam signed [7:0] COEFF_20 = 8'sd8;
    localparam signed [7:0] COEFF_21 = -8'sd10;
    localparam signed [7:0] COEFF_22 = 8'sd12;
    localparam signed [7:0] COEFF_23 = -8'sd14;
    localparam signed [7:0] COEFF_24 = 8'sd16;
    localparam signed [7:0] COEFF_25 = -8'sd18;
    localparam signed [7:0] COEFF_26 = 8'sd20;
    localparam signed [7:0] COEFF_27 = -8'sd22;
    localparam signed [7:0] COEFF_28 = 8'sd24;
    localparam signed [7:0] COEFF_29 = -8'sd25;
    localparam signed [7:0] COEFF_30 = 8'sd27;
    localparam signed [7:0] COEFF_31 = -8'sd29;

    // Shift Register Pipeline for Delay Line
    reg signed [7:0] shift_reg [0:31];
    integer i;

    // Shift Register Management
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            for (i = 0; i < 32; i = i + 1) begin
                shift_reg[i] <= 8'd0;
            end
        end else if (valid_in) begin
            shift_reg[0] <= data_in;
            for (i = 1; i < 32; i = i + 1) begin
                shift_reg[i] <= shift_reg[i-1];
            end
        end
    end

    // Parallel Multiplier and Accumulator Array
    // Unroll Factor: 1 (Parallel Processing Engines)
    reg signed [20:0] acc_comb;
    reg valid_d1;

    always @(*) begin
        acc_comb = 21'd0;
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
        acc_comb = acc_comb + (shift_reg[24] * COEFF_24);
        acc_comb = acc_comb + (shift_reg[25] * COEFF_25);
        acc_comb = acc_comb + (shift_reg[26] * COEFF_26);
        acc_comb = acc_comb + (shift_reg[27] * COEFF_27);
        acc_comb = acc_comb + (shift_reg[28] * COEFF_28);
        acc_comb = acc_comb + (shift_reg[29] * COEFF_29);
        acc_comb = acc_comb + (shift_reg[30] * COEFF_30);
        acc_comb = acc_comb + (shift_reg[31] * COEFF_31);
    end

    // Output Pipeline Stage
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            data_out  <= 8'd0;
            valid_out <= 1'b0;
            valid_d1  <= 1'b0;
        end else begin
            valid_d1  <= valid_in;
            valid_out <= valid_d1;
            if (valid_d1) begin
                // Saturate / Scale Accumulator to Output Bit Width
                data_out <= acc_comb[19 : 12];
            end
        end
    end

endmodule
