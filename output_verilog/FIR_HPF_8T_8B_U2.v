// =============================================================================
// Auto-Generated Synthesizable FIR Filter Module
// Design Name   : FIR_HPF_8T_8B_U2
// Filter Type   : HPF
// Taps          : 8
// Bit Width     : 8-bit signed
// Unroll Factor : 2
// Target Clock  : 10.0 ns (100 MHz)
// =============================================================================

`timescale 1ns / 1ps

module FIR_HPF_8T_8B_U2 (
    input  wire                      clk,
    input  wire                      rst_n,
    input  wire                      valid_in,
    input  wire signed [7:0]  data_in,
    output reg                       valid_out,
    output reg  signed [7:0]  data_out
);

    // Filter Coefficients (Dynamically Calculated)
    localparam signed [7:0] COEFF_0 = 8'sd22;
    localparam signed [7:0] COEFF_1 = -8'sd16;
    localparam signed [7:0] COEFF_2 = 8'sd10;
    localparam signed [7:0] COEFF_3 = -8'sd3;
    localparam signed [7:0] COEFF_4 = 8'sd3;
    localparam signed [7:0] COEFF_5 = -8'sd10;
    localparam signed [7:0] COEFF_6 = 8'sd16;
    localparam signed [7:0] COEFF_7 = -8'sd22;

    // Shift Register Pipeline for Delay Line
    reg signed [7:0] shift_reg [0:7];
    integer i;

    // Shift Register Management
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            for (i = 0; i < 8; i = i + 1) begin
                shift_reg[i] <= 8'd0;
            end
        end else if (valid_in) begin
            shift_reg[0] <= data_in;
            for (i = 1; i < 8; i = i + 1) begin
                shift_reg[i] <= shift_reg[i-1];
            end
        end
    end

    // Parallel Multiplier and Accumulator Array
    // Unroll Factor: 2 (Parallel Processing Engines)
    reg signed [18:0] acc_comb;
    reg valid_d1;

    always @(*) begin
        acc_comb = 19'd0;
        acc_comb = acc_comb + (shift_reg[0] * COEFF_0);
        acc_comb = acc_comb + (shift_reg[1] * COEFF_1);
        acc_comb = acc_comb + (shift_reg[2] * COEFF_2);
        acc_comb = acc_comb + (shift_reg[3] * COEFF_3);
        acc_comb = acc_comb + (shift_reg[4] * COEFF_4);
        acc_comb = acc_comb + (shift_reg[5] * COEFF_5);
        acc_comb = acc_comb + (shift_reg[6] * COEFF_6);
        acc_comb = acc_comb + (shift_reg[7] * COEFF_7);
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
                data_out <= acc_comb[17 : 10];
            end
        end
    end

endmodule
